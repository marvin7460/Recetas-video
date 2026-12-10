"""Usuarios, sesiones, recetas por usuario y ajustes del administrador."""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time

from . import db

# En Render se genera solo (render.yaml). Si falta, las sesiones duran hasta que el servidor se reinicie.
SECRETO = os.getenv("SECRETO_SESION") or secrets.token_hex(32)
ADMINS = {e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()}
DURACION_SESION = 30 * 24 * 3600

MODELOS = {
    "claude-opus-5-5": "Opus 5.5 · el más inteligente",
    "claude-sonnet-5-5": "Sonnet 5.5 · rápido y a mitad de precio",
    "claude-haiku-5-5": "Haiku 5.5 · el más barato",
}
ESFUERZOS = ["auto", "low", "medium", "high"]
AJUSTES_INICIALES = {
    "modelo": os.getenv("MODELO", "claude-opus-5-5"),
    "esfuerzo": "auto",          # auto = cada agente usa el suyo
    "limite_diario": "5",        # recetas nuevas por usuario por día (cuida el presupuesto)
    "registro_abierto": "1",
}


class ErrorCuenta(Exception):
    pass


# --- contraseñas y sesiones -------------------------------------------------

def _hash(password: str, sal: bytes | None = None) -> str:
    sal = sal or secrets.token_bytes(16)
    h = hashlib.scrypt(password.encode(), salt=sal, n=2 ** 14, r=8, p=1)
    return f"{sal.hex()}${h.hex()}"


def _verificar(password: str, guardado: str) -> bool:
    sal, _ = guardado.split("$", 1)
    return hmac.compare_digest(_hash(password, bytes.fromhex(sal)), guardado)


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def crear_token(uid: int) -> str:
    datos = _b64(json.dumps({"u": uid, "e": int(time.time()) + DURACION_SESION}).encode())
    firma = _b64(hmac.new(SECRETO.encode(), datos.encode(), hashlib.sha256).digest())
    return f"{datos}.{firma}"


def leer_token(token: str) -> int | None:
    try:
        datos, firma = token.split(".")
        esperada = _b64(hmac.new(SECRETO.encode(), datos.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(firma, esperada):
            return None
        d = json.loads(base64.urlsafe_b64decode(datos + "=" * (-len(datos) % 4)))
        return d["u"] if d["e"] > time.time() else None
    except Exception:
        return None


def _publico(u: dict) -> dict:
    return {"id": u["id"], "email": u["email"], "nombre": u["nombre"], "admin": u["email"].lower() in ADMINS}


def registrar(email: str, nombre: str, password: str) -> dict:
    email = email.strip().lower()
    if ajuste("registro_abierto") != "1":
        raise ErrorCuenta("Por ahora no se aceptan cuentas nuevas")
    if "@" not in email or len(password) < 6 or not nombre.strip():
        raise ErrorCuenta("Revisa tu correo, tu nombre y que la contraseña tenga al menos 6 caracteres")
    if db.uno("SELECT id FROM usuarios WHERE email = ?", email):
        raise ErrorCuenta("Ya existe una cuenta con ese correo")
    uid = db.insertar("INSERT INTO usuarios (email, nombre, hash) VALUES (?, ?, ?)", email, nombre.strip(), _hash(password))
    return {"token": crear_token(uid), "usuario": usuario(uid)}


def entrar(email: str, password: str) -> dict:
    u = db.uno("SELECT * FROM usuarios WHERE email = ?", email.strip().lower())
    if not u or not _verificar(password, u["hash"]):
        raise ErrorCuenta("Correo o contraseña incorrectos")
    return {"token": crear_token(u["id"]), "usuario": _publico(u)}


def usuario(uid: int) -> dict | None:
    u = db.uno("SELECT * FROM usuarios WHERE id = ?", uid)
    return _publico(u) if u else None


# --- recetas de cada usuario -----------------------------------------------

def guardar_receta(uid: int, url: str | None, resultado: dict) -> int:
    nombre = (resultado.get("receta") or {}).get("nombre", "Receta")
    return db.insertar("INSERT INTO recetas (usuario_id, url, nombre, resultado, costo_usd) VALUES (?, ?, ?, ?, ?)",
                       uid, url, nombre, json.dumps(resultado, ensure_ascii=False), float(resultado.get("costo_usd") or 0))


def mis_recetas(uid: int) -> list[dict]:
    filas = db.consultar("SELECT id, url, nombre, resultado, creado FROM recetas WHERE usuario_id = ? ORDER BY id DESC LIMIT 50", uid)
    salida = []
    for f in filas:
        r = json.loads(f["resultado"])
        salida.append({"id": f["id"], "url": f["url"], "nombre": f["nombre"], "creado": f["creado"],
                       "total_mxn": (r.get("lista") or {}).get("total_mxn"),
                       "tiempo_minutos": (r.get("receta") or {}).get("tiempo_minutos")})
    return salida


def una_receta(uid: int, rid: int) -> dict | None:
    f = db.uno("SELECT * FROM recetas WHERE id = ? AND usuario_id = ?", rid, uid)
    return {"id": f["id"], "url": f["url"], "creado": f["creado"], **json.loads(f["resultado"])} if f else None


def borrar_receta(uid: int, rid: int) -> None:
    db.consultar("DELETE FROM recetas WHERE id = ? AND usuario_id = ?", rid, uid)


def recetas_hoy(uid: int) -> int:
    f = db.uno("SELECT COUNT(*) AS n FROM recetas WHERE usuario_id = ? AND creado >= datetime('now', '-1 day') AND costo_usd > 0", uid)
    return int(f["n"]) if f else 0


# --- ajustes del administrador ----------------------------------------------
_cache_ajustes: tuple[float, dict] = (0.0, {})


def ajustes() -> dict:
    """Se leen de la base cada 10 s: el admin cambia el modelo sin reiniciar el servidor."""
    global _cache_ajustes
    if time.time() - _cache_ajustes[0] < 10:
        return _cache_ajustes[1]
    valores = dict(AJUSTES_INICIALES)
    for f in db.consultar("SELECT clave, valor FROM ajustes"):
        valores[f["clave"]] = f["valor"]
    _cache_ajustes = (time.time(), valores)
    return valores


def ajuste(clave: str) -> str:
    return ajustes().get(clave, AJUSTES_INICIALES.get(clave, ""))


def cambiar_ajustes(nuevos: dict) -> dict:
    global _cache_ajustes
    if "modelo" in nuevos and nuevos["modelo"] not in MODELOS:
        raise ErrorCuenta("Modelo no válido")
    if "esfuerzo" in nuevos and nuevos["esfuerzo"] not in ESFUERZOS:
        raise ErrorCuenta("Esfuerzo no válido")
    for k, v in nuevos.items():
        if k in AJUSTES_INICIALES and v is not None:
            db.consultar("INSERT INTO ajustes (clave, valor) VALUES (?, ?) ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor",
                         k, str(v))
    _cache_ajustes = (0.0, {})
    return ajustes()


def resumen_admin() -> dict:
    tot = db.uno("SELECT COUNT(*) AS recetas, COALESCE(SUM(costo_usd), 0) AS costo FROM recetas") or {}
    hoy = db.uno("SELECT COUNT(*) AS n, COALESCE(SUM(costo_usd), 0) AS costo FROM recetas WHERE creado >= datetime('now', '-1 day')") or {}
    usuarios = db.uno("SELECT COUNT(*) AS n FROM usuarios") or {}
    recientes = db.consultar("""SELECT r.id, r.nombre, r.costo_usd, r.creado, u.email FROM recetas r
                                JOIN usuarios u ON u.id = r.usuario_id ORDER BY r.id DESC LIMIT 15""")
    return {"usuarios": usuarios.get("n", 0), "recetas": tot.get("recetas", 0), "costo_total_usd": round(tot.get("costo", 0), 2),
            "recetas_hoy": hoy.get("n", 0), "costo_hoy_usd": round(hoy.get("costo", 0), 2), "recientes": recientes,
            "ajustes": ajustes(), "modelos": MODELOS, "esfuerzos": ESFUERZOS}
