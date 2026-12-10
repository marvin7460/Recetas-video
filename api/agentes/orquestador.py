"""Orquestador: corre los agentes en orden y emite eventos de progreso."""
import time
from typing import Callable

from . import cache, chef, comprador, extractor, planificador
from .llm import costo_usd, reiniciar_uso

Aviso = Callable[[str, dict], None]


def _repetir_guardado(r: dict, avisar: Aviso) -> dict:
    """Muestra un resultado guardado con el mismo flujo de eventos (pausas cortas para la demo)."""
    avisar("extractor", {"estado": "Este video ya lo habíamos cocinado, usando lo guardado…"})
    for agente, campo in (("chef", "receta"), ("comprador", "lista"), ("planificador", "menu")):
        if r.get(campo):
            time.sleep(0.6)
            avisar(agente, {campo: r[campo]})
    return {**r, "costo_usd": 0.0, "desde_cache": True}


def _describir(nombre: str, entrada: dict) -> str:
    if nombre == "web_search":
        return f"Buscando: {entrada.get('query', '')}"
    if nombre == "paquetes_necesarios":
        return f"Calculando cuánto comprar de {entrada.get('producto', '')}"
    if nombre == "convertir_a_gramos":
        return f"Convirtiendo {entrada.get('cantidad')} {entrada.get('unidad')} de {entrada.get('producto')}"
    if nombre == "sumar_total":
        return "Sumando el total"
    return f"Usando {nombre}"


def correr(url: str | None = None, archivo: str | None = None, con_menu: bool = True, despensa=None,
           avisar: Aviso = lambda *_: None, usar_cache: bool = True) -> dict:
    guardado = cache.leer(url) if url and usar_cache else None
    if guardado and guardado.get("lista") and (guardado.get("menu") or not con_menu):
        return _repetir_guardado(guardado, avisar)

    reiniciar_uso()
    if guardado and guardado.get("receta"):
        # Una vez anterior la receta salió pero algo falló después: no volvemos a pagar Extractor ni Chef.
        avisar("extractor", {"estado": "Ya teníamos la receta de este video, seguimos desde ahí…"})
        titulo, receta = guardado.get("titulo_video", ""), guardado["receta"]
    else:
        avisar("extractor", {"estado": "Descargando el video…" if url else "Abriendo tu video…"})
        ext = extractor.extraer(url=url, archivo=archivo, estado=lambda t: avisar("extractor", {"estado": t}))
        avisar("extractor", {"estado": f"Listo: {len(ext['transcripcion'])} caracteres de audio y {len(ext['frames'])} imágenes."})

        avisar("chef", {"estado": "Escribiendo la receta…"})
        titulo, receta = ext["titulo"], chef.cocinar(ext)
        if url:
            cache.guardar(url, {"titulo_video": titulo, "receta": receta})  # avance parcial
    avisar("chef", {"receta": receta})

    avisar("comprador", {"estado": "Buscando precios en el súper…"})
    lista = comprador.comprar(receta, despensa, al_usar=lambda n, e: avisar("comprador", {"estado": _describir(n, e)}))
    avisar("comprador", {"lista": lista})

    menu = None
    if con_menu:
        avisar("planificador", {"estado": "Armando el menú de la semana…"})
        menu = planificador.planear(receta)
        avisar("planificador", {"menu": menu})

    resultado = {"titulo_video": titulo, "receta": receta, "lista": lista, "menu": menu, "costo_usd": costo_usd()}
    if url:
        cache.guardar(url, resultado)
    return resultado
