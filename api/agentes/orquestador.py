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


def correr(url: str | None = None, archivo: str | None = None, con_menu: bool = True, despensa=None,
           avisar: Aviso = lambda *_: None, usar_cache: bool = True) -> dict:
    if url and usar_cache and (guardado := cache.leer(url)) and (guardado.get("menu") or not con_menu):
        return _repetir_guardado(guardado, avisar)

    reiniciar_uso()
    avisar("extractor", {"estado": "Descargando y escuchando el video…" if url else "Escuchando tu video…"})
    ext = extractor.extraer(url=url, archivo=archivo)
    avisar("extractor", {"estado": f"Listo: {len(ext['transcripcion'])} caracteres de audio y {len(ext['frames'])} imágenes."})

    avisar("chef", {"estado": "Escribiendo la receta…"})
    receta = chef.cocinar(ext)
    avisar("chef", {"receta": receta})

    avisar("comprador", {"estado": "Buscando precios en el súper…"})
    lista = comprador.comprar(receta, despensa)
    avisar("comprador", {"lista": lista})

    menu = None
    if con_menu:
        avisar("planificador", {"estado": "Armando el menú de la semana…"})
        menu = planificador.planear(receta)
        avisar("planificador", {"menu": menu})

    resultado = {"titulo_video": ext["titulo"], "receta": receta, "lista": lista, "menu": menu, "costo_usd": costo_usd()}
    if url:
        cache.guardar(url, resultado)
    return resultado
