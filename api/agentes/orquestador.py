"""Orquestador: corre los agentes en orden y emite eventos de progreso."""
from typing import Callable

from . import chef, comprador, extractor, planificador
from .llm import costo_usd


def correr(url: str, con_menu: bool = True, despensa=None, avisar: Callable[[str, dict], None] = lambda *_: None) -> dict:
    avisar("extractor", {"estado": "Descargando y escuchando el video…"})
    ext = extractor.extraer(url)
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
    return {"titulo_video": ext["titulo"], "receta": receta, "lista": lista, "menu": menu, "costo_usd": costo_usd()}
