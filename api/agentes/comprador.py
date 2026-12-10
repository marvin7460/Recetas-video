"""Agente Comprador: arma la lista del súper con precios buscando en la web."""
import json

from .herramientas_super import HERRAMIENTAS as LOCALES
from .llm import agente, pedir_json

ESQUEMA = {
    "type": "object",
    "properties": {
        "articulos": {"type": "array", "items": {
            "type": "object",
            "properties": {"producto": {"type": "string"}, "presentacion": {"type": "string"},
                           "precio_mxn": {"type": "number"}, "tienda": {"type": "string"},
                           "fuente": {"type": "string"}},
            "required": ["producto", "presentacion", "precio_mxn", "tienda", "fuente"], "additionalProperties": False}},
        "total_mxn": {"type": "number"},
        "consejo_ahorro": {"type": "string"},
    },
    "required": ["articulos", "total_mxn", "consejo_ahorro"],
    "additionalProperties": False,
}

SYSTEM = ("Eres un comprador para una familia en Guadalajara, México. Agrupa los ingredientes en productos que se "
          "compran en el súper (presentaciones reales, p. ej. 1 kg de jitomate). Usa web_search para encontrar "
          "precios actuales en Walmart, Soriana o Chedraui. Si no encuentras uno, estima y pon fuente='estimado'. "
          "Omite básicos que casi todos tienen (sal, agua) salvo que se usen en cantidad. "
          "Primero usa convertir_a_gramos y paquetes_necesarios para decidir cuánto comprar; luego busca precios; "
          "al final usa sumar_total. Termina con una lista en texto: producto, presentación, precio, tienda y URL o 'estimado'.")

HERRAMIENTAS = [{"type": "web_search_20260318", "name": "web_search", "max_uses": 6,
                 "user_location": {"type": "approximate", "city": "Guadalajara", "country": "MX"}}]


def comprar(receta: dict, despensa: list[str] | None = None, al_usar=lambda n, e: None) -> dict:
    texto = f"Ingredientes:\n{json.dumps(receta['ingredientes'], ensure_ascii=False)}"
    if despensa:
        texto += f"\n\nYa tengo en casa (no los compres): {', '.join(despensa)}"
    hallazgos = agente(SYSTEM, texto, LOCALES, servidor=HERRAMIENTAS, al_usar=al_usar)
    return pedir_json("Convierte estas notas de compras en la lista estructurada. No inventes precios nuevos.",
                      f"{texto}\n\nNotas del comprador:\n{hallazgos}", ESQUEMA, esfuerzo="low")
