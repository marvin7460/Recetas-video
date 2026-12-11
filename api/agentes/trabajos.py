"""Trabajos en segundo plano: la web pide una receta, recibe un id al instante y
pregunta cada par de segundos cómo va. Así nada depende de una conexión abierta
por minutos, y si el usuario vuelve a pedir el mismo video mientras se cocina,
se une al trabajo que ya corre en lugar de pagar otra vez."""
import os
import threading
import time
import uuid

from . import cache, cuentas, orquestador

LIMITE_SEG = float(os.getenv("LIMITE_SEG", "480"))
OLVIDAR_SEG = 3600  # los trabajos terminados se borran de memoria después de 1 h

_candado = threading.Lock()
_trabajos: dict[str, "Trabajo"] = {}
_por_video: dict[str, str] = {}


class Trabajo:
    def __init__(self, clave: str | None):
        self.id = uuid.uuid4().hex[:12]
        self.clave = clave
        self.estado = "trabajando"  # trabajando | listo | error
        self.eventos: list[dict] = []
        self.resultado: dict | None = None
        self.mensaje = ""
        self.inicio = time.monotonic()
        self.fin: float | None = None
        self.usuarios: list[int] = []  # a quién se le guarda la receta al terminar
        self.receta_ids: dict[int, int] = {}

    def avisar(self, agente: str, datos: dict) -> None:
        self.eventos.append({"agente": agente, **datos})

    def terminar(self, estado: str, resultado: dict | None = None, mensaje: str = "") -> None:
        if self.estado != "trabajando":
            return
        self.estado, self.resultado, self.mensaje, self.fin = estado, resultado, mensaje, time.monotonic()

    def vista(self, desde: int = 0) -> dict:
        segundos = int((self.fin or time.monotonic()) - self.inicio)
        if self.estado == "trabajando" and segundos > LIMITE_SEG:
            self.terminar("error", mensaje="Esto tardó demasiado. Prueba con un video más corto o vuelve a intentar")
        v = {"id": self.id, "estado": self.estado, "segundos": segundos,
             "eventos": self.eventos[desde:], "total_eventos": len(self.eventos)}
        if self.estado == "listo":
            v["resultado"] = self.resultado
        if self.estado == "error":
            v["mensaje"] = self.mensaje
        return v


def _limpiar() -> None:
    ahora = time.monotonic()
    for tid, t in list(_trabajos.items()):
        if t.fin and ahora - t.fin > OLVIDAR_SEG:
            _trabajos.pop(tid, None)
            if t.clave and _por_video.get(t.clave) == tid:
                _por_video.pop(t.clave, None)


def iniciar(url: str | None = None, archivo: str | None = None, al_final=lambda: None, usuario_id: int | None = None,
            **opciones) -> tuple["Trabajo", bool]:
    """Arranca un trabajo, o devuelve el que ya está cocinando ese mismo video (repetido=True)."""
    clave = cache.clave(url) if url else None
    with _candado:
        _limpiar()
        if clave and (tid := _por_video.get(clave)) and (previo := _trabajos.get(tid)) and previo.estado == "trabajando":
            if usuario_id and usuario_id not in previo.usuarios:
                previo.usuarios.append(usuario_id)
            return previo, True
        t = Trabajo(clave)
        if usuario_id:
            t.usuarios.append(usuario_id)
        _trabajos[t.id] = t
        if clave:
            _por_video[clave] = t.id

    def correr():
        try:
            resultado = orquestador.correr(url=url, archivo=archivo, avisar=t.avisar, **opciones)
            primero = True
            for uid in list(t.usuarios):  # el costo se le cuenta solo a quien lo pidió primero
                t.receta_ids[uid] = cuentas.guardar_receta(uid, url, resultado if primero else {**resultado, "costo_usd": 0})
                primero = False
            t.terminar("listo", resultado)
        except Exception as e:  # el error se muestra en la pantalla
            t.terminar("error", mensaje=f"{type(e).__name__}: {e}")
        finally:
            al_final()

    threading.Thread(target=correr, daemon=True).start()
    return t, False


def obtener(tid: str) -> "Trabajo | None":
    return _trabajos.get(tid)
