"""Guarda cada resultado completo en disco: no se paga dos veces el mismo video
y sirve de respaldo para la demo si falla la red o la descarga."""
import hashlib
import json
import os
import re

CARPETA = os.getenv("CACHE_DIR", os.path.join(os.path.dirname(__file__), "..", "guardadas"))


def clave(url: str) -> str:
    # Normaliza links de YouTube para que youtu.be/X y watch?v=X sean el mismo video.
    m = re.search(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})", url)
    base = m.group(1) if m else url.strip().split("?")[0]
    return hashlib.sha1(base.encode()).hexdigest()[:16]


def leer(url: str) -> dict | None:
    ruta = os.path.join(CARPETA, clave(url) + ".json")
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    return None


def guardar(url: str, resultado: dict) -> None:
    os.makedirs(CARPETA, exist_ok=True)
    with open(os.path.join(CARPETA, clave(url) + ".json"), "w", encoding="utf-8") as f:
        json.dump({"url": url, **resultado}, f, ensure_ascii=False, indent=1)


def listar() -> list[dict]:
    if not os.path.isdir(CARPETA):
        return []
    salida = []
    for nombre in sorted(os.listdir(CARPETA)):
        if nombre.endswith(".json"):
            with open(os.path.join(CARPETA, nombre), encoding="utf-8") as f:
                d = json.load(f)
            if not d.get("lista"):  # receta a medias: no se ofrece como guardada
                continue
            salida.append({"url": d.get("url"), "nombre": d.get("receta", {}).get("nombre", "")})
    return salida
