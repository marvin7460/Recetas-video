"""API de Recetas-video. Ejecuta: uvicorn main:app --reload"""
import json
import os
import queue
import shutil
import tempfile
import threading
import time

from dotenv import load_dotenv

load_dotenv()

from fastapi import APIRouter, Depends, FastAPI, File, Form, Header, HTTPException, UploadFile  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import StreamingResponse  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from agentes import cache, cuentas, orquestador, trabajos  # noqa: E402

app = FastAPI(title="Recetas-video")
# "*" sin cookies: el panel de Deska corre con origen opaco (Origin: null) y solo acepta
# respuestas con Access-Control-Allow-Origin: *. La API no usa sesiones, así que es seguro.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
rutas = APIRouter()

MAX_MB = 80


class Pedido(BaseModel):
    url: str
    con_menu: bool = True
    despensa: list[str] = []
    usar_cache: bool = True


LATIDO_SEG = float(os.getenv("LATIDO_SEG", "8"))
LIMITE_SEG = float(os.getenv("LIMITE_SEG", "480"))


def _transmitir(trabajo_kwargs: dict, al_final=lambda: None) -> StreamingResponse:
    """Corre el orquestador en un hilo y manda una línea JSON por evento."""
    q: queue.Queue = queue.Queue()

    def trabajo():
        try:
            final = orquestador.correr(avisar=lambda a, d: q.put({"agente": a, **d}), **trabajo_kwargs)
            q.put({"agente": "fin", "resultado": final})
        except Exception as e:  # mostrar el error en la UI en lugar de colgarse
            q.put({"agente": "error", "mensaje": f"{type(e).__name__}: {e}"})
        finally:
            al_final()
            q.put(None)

    threading.Thread(target=trabajo, daemon=True).start()

    def flujo():
        inicio = time.monotonic()
        while True:
            try:
                ev = q.get(timeout=LATIDO_SEG)
            except queue.Empty:
                segundos = int(time.monotonic() - inicio)
                if segundos > LIMITE_SEG:
                    ev = {"agente": "error", "mensaje": "Esto tardó demasiado. Prueba con un video más corto o vuelve a intentar"}
                    yield json.dumps(ev, ensure_ascii=False) + "\n"
                    return
                # Latido: mantiene viva la conexión y le dice a la pantalla que seguimos trabajando.
                ev = {"agente": "latido", "segundos": segundos}
            if ev is None:
                return
            yield json.dumps(ev, ensure_ascii=False) + "\n"

    return StreamingResponse(flujo(), media_type="application/x-ndjson")


@rutas.get("/salud")
def salud():
    return {"ok": True}


@rutas.get("/guardadas")
def guardadas():
    """Recetas ya procesadas (respaldo para la demo)."""
    return cache.listar()


def _guardar_subida(video: UploadFile) -> tuple[str, str]:
    carpeta = tempfile.mkdtemp(prefix="subido_")
    ruta = os.path.join(carpeta, "video" + os.path.splitext(video.filename or ".mp4")[1])
    with open(ruta, "wb") as f:
        shutil.copyfileobj(video.file, f, length=1024 * 1024)
    if os.path.getsize(ruta) > MAX_MB * 1024 * 1024:
        shutil.rmtree(carpeta, ignore_errors=True)
        raise HTTPException(413, f"El video pesa más de {MAX_MB} MB")
    return carpeta, ruta


# --- Cuentas ------------------------------------------------------------------
class Registro(BaseModel):
    email: str
    nombre: str
    password: str


class Entrada(BaseModel):
    email: str
    password: str


def usuario_actual(authorization: str = Header("")) -> dict:
    uid = cuentas.leer_token(authorization.removeprefix("Bearer ").strip())
    u = cuentas.usuario(uid) if uid else None
    if not u:
        raise HTTPException(401, "Inicia sesión para continuar")
    return u


def admin_actual(u: dict = Depends(usuario_actual)) -> dict:
    if not u["admin"]:
        raise HTTPException(403, "Solo el administrador puede ver esto")
    return u


@rutas.post("/auth/registro")
def registro(p: Registro):
    try:
        return cuentas.registrar(p.email, p.nombre, p.password)
    except cuentas.ErrorCuenta as e:
        raise HTTPException(400, str(e))


@rutas.post("/auth/entrar")
def entrar(p: Entrada):
    try:
        return cuentas.entrar(p.email, p.password)
    except cuentas.ErrorCuenta as e:
        raise HTTPException(400, str(e))


@rutas.get("/auth/yo")
def yo(u: dict = Depends(usuario_actual)):
    return u


@rutas.get("/mis-recetas")
def mis_recetas(u: dict = Depends(usuario_actual)):
    return cuentas.mis_recetas(u["id"])


@rutas.get("/mis-recetas/{rid}")
def una_receta(rid: int, u: dict = Depends(usuario_actual)):
    r = cuentas.una_receta(u["id"], rid)
    if not r:
        raise HTTPException(404, "No encontramos esa receta")
    return r


@rutas.delete("/mis-recetas/{rid}")
def borrar_receta(rid: int, u: dict = Depends(usuario_actual)):
    cuentas.borrar_receta(u["id"], rid)
    return {"ok": True}


# --- Panel de administrador -------------------------------------------------
class Ajustes(BaseModel):
    modelo: str | None = None
    esfuerzo: str | None = None
    limite_diario: int | None = None
    registro_abierto: bool | None = None


@rutas.get("/admin/resumen")
def admin_resumen(_: dict = Depends(admin_actual)):
    return cuentas.resumen_admin()


@rutas.put("/admin/ajustes")
def admin_ajustes(p: Ajustes, _: dict = Depends(admin_actual)):
    nuevos = p.model_dump(exclude_none=True)
    if "registro_abierto" in nuevos:
        nuevos["registro_abierto"] = "1" if nuevos["registro_abierto"] else "0"
    try:
        return cuentas.cambiar_ajustes(nuevos)
    except cuentas.ErrorCuenta as e:
        raise HTTPException(400, str(e))


# --- Trabajos (lo usa la web): pedir → id al instante → preguntar cómo va --------
def _revisar_limite(u: dict) -> None:
    limite = int(cuentas.ajuste("limite_diario") or 0)
    if not u["admin"] and limite and cuentas.recetas_hoy(u["id"]) >= limite:
        raise HTTPException(429, f"Llegaste al límite de {limite} recetas nuevas por día. Vuelve mañana")


@rutas.post("/trabajos")
def crear_trabajo(p: Pedido, u: dict = Depends(usuario_actual)):
    if not cache.leer(p.url):
        _revisar_limite(u)
    t, repetido = trabajos.iniciar(url=p.url, usuario_id=u["id"], con_menu=p.con_menu, despensa=p.despensa,
                                   usar_cache=p.usar_cache)
    return {"id": t.id, "repetido": repetido}


@rutas.post("/trabajos/archivo")
def crear_trabajo_archivo(video: UploadFile = File(...), con_menu: bool = Form(True), u: dict = Depends(usuario_actual)):
    _revisar_limite(u)
    carpeta, ruta = _guardar_subida(video)
    t, _ = trabajos.iniciar(archivo=ruta, usuario_id=u["id"], con_menu=con_menu,
                            al_final=lambda: shutil.rmtree(carpeta, ignore_errors=True))
    return {"id": t.id, "repetido": False}


@rutas.get("/trabajos/{tid}")
def ver_trabajo(tid: str, desde: int = 0):
    t = trabajos.obtener(tid)
    if not t:
        raise HTTPException(404, "No encontramos ese trabajo: el servidor se reinició. Vuelve a intentar")
    return t.vista(desde)


# --- Flujo en vivo (panel Deska viejo) --------------------------------------
@rutas.post("/receta")
def receta(p: Pedido, u: dict = Depends(usuario_actual)):
    """Flujo en vivo (versión anterior del panel). Pide sesión para que nadie gaste el saldo de la API."""
    if not cache.leer(p.url):
        _revisar_limite(u)
    return _transmitir({"url": p.url, "con_menu": p.con_menu, "despensa": p.despensa, "usar_cache": p.usar_cache})


@rutas.post("/receta/archivo")
def receta_archivo(video: UploadFile = File(...), con_menu: bool = Form(True), u: dict = Depends(usuario_actual)):
    """Plan B cuando TikTok/Instagram bloquean la descarga: el usuario sube el video."""
    _revisar_limite(u)
    carpeta = tempfile.mkdtemp(prefix="subido_")
    ruta = os.path.join(carpeta, "video" + os.path.splitext(video.filename or ".mp4")[1])
    with open(ruta, "wb") as f:
        shutil.copyfileobj(video.file, f, length=1024 * 1024)
    if os.path.getsize(ruta) > MAX_MB * 1024 * 1024:
        shutil.rmtree(carpeta, ignore_errors=True)
        return StreamingResponse(iter([json.dumps({"agente": "error", "mensaje": f"El video pesa más de {MAX_MB} MB"}) + "\n"]),
                                 media_type="application/x-ndjson")
    return _transmitir({"archivo": ruta, "con_menu": con_menu}, al_final=lambda: shutil.rmtree(carpeta, ignore_errors=True))


# Las mismas rutas en la raíz (Render, local) y bajo /api (Vercel Services no quita el prefijo de la URL).
app.include_router(rutas)
app.include_router(rutas, prefix="/api")
