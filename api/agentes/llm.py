"""Cliente único de Claude y helper para pedir JSON con esquema."""
import json
import os

import anthropic

cliente = anthropic.Anthropic()  # lee ANTHROPIC_API_KEY
MODELO = os.getenv("MODELO", "claude-opus-5-5")

# Contador simple de costo para mostrar en la demo (USD por millón de tokens).
PRECIOS = {"claude-opus-5-5": (4.0, 20.0), "claude-sonnet-5-5": (2.0, 10.0), "claude-haiku-5-5": (0.10, 0.50)}
uso_total = {"entrada": 0, "salida": 0, "busquedas": 0}


def _registrar(resp):
    uso_total["entrada"] += resp.usage.input_tokens
    uso_total["salida"] += resp.usage.output_tokens
    stu = getattr(resp.usage, "server_tool_use", None)
    if stu and getattr(stu, "web_search_requests", None):
        uso_total["busquedas"] += stu.web_search_requests


def reiniciar_uso():
    for k in uso_total:
        uso_total[k] = 0


def costo_usd() -> float:
    pin, pout = PRECIOS.get(MODELO, (4.0, 20.0))
    return round(uso_total["entrada"] / 1e6 * pin + uso_total["salida"] / 1e6 * pout + uso_total["busquedas"] * 0.01, 4)


def pedir_json(system: str, contenido, esquema: dict, esfuerzo="medium") -> dict:
    """Llama a Claude y devuelve un dict validado contra `esquema`."""
    resp = cliente.beta.messages.create(
        model=MODELO,
        max_tokens=16000,
        system=system,
        messages=[{"role": "user", "content": contenido}],
        output_config={"effort": esfuerzo, "format": {"type": "json_schema", "schema": esquema}},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    _registrar(resp)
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
    for _ in range(max_vueltas):
        extra = {"container": contenedor} if contenedor else {}
        resp = cliente.beta.messages.create(
            model=MODELO, max_tokens=16000, system=system, messages=mensajes, tools=tools,
            output_config={"effort": esfuerzo},
            betas=["server-side-fallback-2026-07-01"], fallbacks="default", **extra,
        )
        _registrar(resp)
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
