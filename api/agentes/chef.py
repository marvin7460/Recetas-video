"""Agente Chef: convierte transcripción + frames en una receta estructurada."""
from .llm import pedir_json

ESQUEMA = {
    "type": "object",
    "properties": {
        "nombre": {"type": "string"},
        "porciones": {"type": "integer"},
        "tiempo_minutos": {"type": "integer"},
        "ingredientes": {"type": "array", "items": {
            "type": "object",
            "properties": {"nombre": {"type": "string"}, "cantidad": {"type": "number"}, "unidad": {"type": "string"},
                           "inferido": {"type": "boolean"}},
            "required": ["nombre", "cantidad", "unidad", "inferido"], "additionalProperties": False}},
        "pasos": {"type": "array", "items": {"type": "string"}},
        "notas": {"type": "string"},
    },
    "required": ["nombre", "porciones", "tiempo_minutos", "ingredientes", "pasos", "notas"],
    "additionalProperties": False,
}

SYSTEM = ("Eres un chef mexicano. Con la transcripción, la descripción y los fotogramas de un video de cocina, "
          "escribe la receta completa en español. Usa cantidades métricas. Si un ingrediente solo se ve en "
          "las imágenes o lo deduces, márcalo con inferido=true. No inventes pasos que no ocurran en el video.")


def cocinar(extraccion: dict) -> dict:
    contenido = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": f}}
                 for f in extraccion["frames"]]
    contenido.append({"type": "text", "text": (
        f"Título: {extraccion['titulo']}\n\nDescripción:\n{extraccion['descripcion']}\n\n"
        f"Transcripción:\n{extraccion['transcripcion']}")})
    return pedir_json(SYSTEM, contenido, ESQUEMA)
