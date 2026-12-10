"""Agente Planificador: menú de la semana alrededor de la receta, reusando ingredientes."""
import json

from .llm import pedir_json

ESQUEMA = {
    "type": "object",
    "properties": {
        "dias": {"type": "array", "items": {
            "type": "object",
            "properties": {"dia": {"type": "string"}, "comida": {"type": "string"},
                           "reusa": {"type": "array", "items": {"type": "string"}}},
            "required": ["dia", "comida", "reusa"], "additionalProperties": False}},
        "ingredientes_extra": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["dias", "ingredientes_extra"],
    "additionalProperties": False,
}

SYSTEM = ("Planeas comidas caseras mexicanas económicas. Arma un menú de lunes a domingo (comida principal) que "
          "incluya la receta dada y reaproveche sus ingredientes sobrantes para no desperdiciar.")


def planear(receta: dict) -> dict:
    return pedir_json(SYSTEM, json.dumps(receta, ensure_ascii=False), ESQUEMA, esfuerzo="low")
