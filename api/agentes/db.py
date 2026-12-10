"""Base de datos: Turso (libSQL por HTTP) en producción, SQLite local en desarrollo y pruebas.

- TURSO_URL=libsql://mi-base-usuario.turso.io y TURSO_TOKEN=...  → Turso (gratis, persiste aunque Render se reinicie)
- Sin esas variables → archivo SQLite (DB_RUTA, por defecto api/datos.db)

Solo se usa un puñado de consultas sencillas, así que hablamos con Turso directo por su API HTTP
(/v2/pipeline) sin dependencias extra.
"""
import os
import sqlite3
import threading

import requests

TURSO_URL = os.getenv("TURSO_URL", "")
TURSO_TOKEN = os.getenv("TURSO_TOKEN", "")
DB_RUTA = os.getenv("DB_RUTA", os.path.join(os.path.dirname(__file__), "..", "datos.db"))

ESQUEMA = [
    """CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        nombre TEXT NOT NULL,
        hash TEXT NOT NULL,
        creado TEXT NOT NULL DEFAULT (datetime('now')))""",
    """CREATE TABLE IF NOT EXISTS recetas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER NOT NULL,
        url TEXT,
        nombre TEXT NOT NULL,
        resultado TEXT NOT NULL,
        costo_usd REAL NOT NULL DEFAULT 0,
        creado TEXT NOT NULL DEFAULT (datetime('now')))""",
    "CREATE INDEX IF NOT EXISTS recetas_usuario ON recetas (usuario_id, id)",
    "CREATE TABLE IF NOT EXISTS ajustes (clave TEXT PRIMARY KEY, valor TEXT NOT NULL)",
]

_local = threading.local()
_generacion = 0  # cambia en pruebas para que cada hilo abra la base nueva
_listo = False
_candado = threading.Lock()


def _valor_turso(v):
    if v is None:
        return {"type": "null"}
    if isinstance(v, bool):
        return {"type": "integer", "value": str(int(v))}
    if isinstance(v, int):
        return {"type": "integer", "value": str(v)}
    if isinstance(v, float):
        return {"type": "float", "value": v}
    return {"type": "text", "value": str(v)}


def _desde_turso(c):
    t, v = c.get("type"), c.get("value")
    if t == "null":
        return None
    if t == "integer":
        return int(v)
    if t == "float":
        return float(v)
    return v


def _turso(sql: str, args: tuple) -> tuple[list[dict], int | None]:
    base = TURSO_URL.replace("libsql://", "https://").rstrip("/")
    cuerpo = {"requests": [{"type": "execute", "stmt": {"sql": sql, "args": [_valor_turso(a) for a in args]}},
                           {"type": "close"}]}
    r = requests.post(f"{base}/v2/pipeline", json=cuerpo, timeout=15,
                      headers={"Authorization": f"Bearer {TURSO_TOKEN}"})
    r.raise_for_status()
    res = r.json()["results"][0]
    if res["type"] == "error":
        raise RuntimeError(res["error"].get("message", "Error de Turso"))
    out = res["response"]["result"]
    cols = [c["name"] for c in out["cols"]]
    filas = [dict(zip(cols, map(_desde_turso, fila))) for fila in out["rows"]]
    rid = out.get("last_insert_rowid")
    return filas, int(rid) if rid is not None else None


def _sqlite() -> sqlite3.Connection:
    if getattr(_local, "con", None) is None or getattr(_local, "gen", -1) != _generacion:
        os.makedirs(os.path.dirname(os.path.abspath(DB_RUTA)), exist_ok=True)
        _local.con = sqlite3.connect(DB_RUTA, check_same_thread=False)
        _local.con.row_factory = sqlite3.Row
        _local.gen = _generacion
    return _local.con


def _ejecutar(sql: str, args: tuple = ()) -> tuple[list[dict], int | None]:
    if TURSO_URL:
        return _turso(sql, args)
    con = _sqlite()
    cur = con.execute(sql, args)
    con.commit()
    return [dict(f) for f in cur.fetchall()], cur.lastrowid


def preparar() -> None:
    global _listo
    with _candado:
        if not _listo:
            for sql in ESQUEMA:
                _ejecutar(sql)
            _listo = True


def consultar(sql: str, *args) -> list[dict]:
    preparar()
    return _ejecutar(sql, args)[0]


def uno(sql: str, *args) -> dict | None:
    filas = consultar(sql, *args)
    return filas[0] if filas else None


def insertar(sql: str, *args) -> int:
    preparar()
    return _ejecutar(sql, args)[1] or 0


def reiniciar_para_pruebas(ruta: str) -> None:
    """Las pruebas usan un SQLite temporal."""
    global DB_RUTA, _listo, TURSO_URL, _generacion
    DB_RUTA, _listo, TURSO_URL = ruta, False, ""
    _generacion += 1
