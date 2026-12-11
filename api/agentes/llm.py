"""Cliente único de Claude y helper para pedir JSON con esquema."""
import json
import os
import threading

import anthropic

cliente = anthropic.Anthropic()  # lee ANTHROPIC_API_KEY
MODELO = os.getenv("MODELO", "claude-opus-5-5")  # valor inicial; el admin lo cambia en vivo


def modelo() -> str:
    """Modelo vigente: lo decide el panel de admin (se relee cada 10 s, sin reiniciar)."""
    try:
        from .cuentas import ajuste
        return ajuste("modelo") or MODELO
    except Exception:
        return MODELO


def _esfuerzo(propio: str) -> str:
    try:
        from .cuentas import ajuste
        e = ajuste("esfuerzo")
    except Exception:
        e = "auto"
    return propio if e in ("", "auto") else e

# Contador simple de costo para mostrar en la demo (USD por millón de tokens).
PRECIOS = {"claude-opus-5-5": (4.0, 20.0), "claude-sonnet-5-5": (2.0, 10.0), "claude-haiku-5-5": (0.10, 0.50)}
_hilo = threading.local()  # cada receta corre en su hilo: el costo de una no se mezcla con otra


def _uso() -> dict:
    if not hasattr(_hilo, "uso"):
        _hilo.uso = {"costo": 0.0, "busquedas": 0}
    return _hilo.uso


def _registrar(resp, modelo_usado: str):
    pin, pout = PRECIOS.get(getattr(resp, "model", None) or modelo_usado, PRECIOS.get(modelo_usado, (4.0, 20.0)))
    u = _uso()
    u["costo"] += resp.usage.input_tokens / 1e6 * pin + resp.usage.output_tokens / 1e6 * pout
    stu = getattr(resp.usage, "server_tool_use", None)
    if stu and getattr(stu, "web_search_requests", None):
        u["busquedas"] += stu.web_search_requests


def reiniciar_uso():
    _hilo.uso = {"costo": 0.0, "busquedas": 0}


def costo_usd() -> float:
    u = _uso()
    return round(u["costo"] + u["busquedas"] * 0.01, 4)


def _respaldo(m: str) -> dict:
    """Si el modelo rechaza la solicitud, Anthropic reintenta con otro (Haiku no tiene esta opción)."""
    if m.startswith("claude-haiku"):
        return {}
    return {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}


def pedir_json(system: str, contenido, esquema: dict, esfuerzo="medium") -> dict:
    """Llama a Claude y devuelve un dict validado contra `esquema`."""
    m = modelo()
    resp = cliente.beta.messages.create(
        model=m,
        max_tokens=16000,
        system=system,
        messages=[{"role": "user", "content": contenido}],
        output_config={"effort": _esfuerzo(esfuerzo), "format": {"type": "json_schema", "schema": esquema}},
        **_respaldo(m),
    )
    _registrar(resp, m)
    if resp.stop_reason == "refusal":
        raise RuntimeError("Claude rechazó la solicitud")
    texto = [b.text for b in resp.content if b.type == "text"][-1]
    return json.loads(texto)


def agente(system: str, contenido, herramientas: dict, servidor: list | None = None, al_usar=lambda nombre, entrada: None,
           esfuerzo="medium", max_vueltas: int = 12) -> str:
    """Bucle agéntico: Claude decide qué herramientas usar hasta terminar.

    herramientas: {nombre: (definicion_tool, funcion_python)} que se ejecutan aquí.
    servidor: herramientas que corren en Anthropic (p. ej. web_search).
    al_usar: callback para mostrar en pantalla cada herramienta que el agente usa.
    """
    tools = [d for d, _ in herramientas.values()] + (servidor or [])
    mensajes = [{"role": "user", "content": contenido}]
    contenedor = None
    m = modelo()  # fijo durante todo el bucle de este agente
    for _ in range(max_vueltas):
        extra = {"container": contenedor} if contenedor else {}
        resp = cliente.beta.messages.create(
            model=m, max_tokens=16000, system=system, messages=mensajes, tools=tools,
            output_config={"effort": _esfuerzo(esfuerzo)}, **_respaldo(m), **extra,
        )
        _registrar(resp, m)
        if getattr(resp, "container", None):
            contenedor = resp.container.id
        for b in resp.content:  # avisar también de las búsquedas web
            if b.type == "server_tool_use":
                al_usar(b.name, b.input)
        mensajes.append({"role": "assistant", "content": resp.content})
        if resp.stop_reason == "pause_turn":
            continue
        if resp.stop_reason == "refusal":
            raise RuntimeError("Claude rechazó la solicitud")
        if resp.stop_reason != "tool_use":
            return "\n".join(b.text for b in resp.content if b.type == "text")
        resultados = []
        for b in resp.content:
            if b.type != "tool_use":
                continue
            al_usar(b.name, b.input)
            try:
                salida = herramientas[b.name][1](**b.input)
                resultados.append({"type": "tool_result", "tool_use_id": b.id, "content": json.dumps(salida, ensure_ascii=False)})
            except Exception as e:
                resultados.append({"type": "tool_result", "tool_use_id": b.id, "content": str(e), "is_error": True})
        mensajes.append({"role": "user", "content": resultados})
    raise RuntimeError("El agente no terminó a tiempo")
