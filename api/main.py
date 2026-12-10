"""API de Recetas-video. Ejecuta: uvicorn main:app --reload"""
import json
import os
import queue
import threading

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import StreamingResponse  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from agentes import orquestador  # noqa: E402

app = FastAPI(title="Recetas-video")
app.add_middleware(CORSMiddleware, allow_origins=[os.getenv("CORS_ORIGEN", "*")], allow_methods=["*"], allow_headers=["*"])


class Pedido(BaseModel):
    url: str
    con_menu: bool = True
    despensa: list[str] = []


@app.get("/salud")
def salud():
    return {"ok": True}


@app.post("/receta")
def receta(p: Pedido):
    """Respuesta en streaming (una línea JSON por evento) para mostrar a cada agente trabajando."""
    q: queue.Queue = queue.Queue()

    def trabajo():
        try:
            final = orquestador.correr(p.url, p.con_menu, p.despensa, avisar=lambda a, d: q.put({"agente": a, **d}))
            q.put({"agente": "fin", "resultado": final})
        except Exception as e:  # mostrar el error en la UI en lugar de colgarse
            q.put({"agente": "error", "mensaje": str(e)})
        q.put(None)

    threading.Thread(target=trabajo, daemon=True).start()

    def flujo():
        while (ev := q.get()) is not None:
            yield json.dumps(ev, ensure_ascii=False) + "\n"

    return StreamingResponse(flujo(), media_type="application/x-ndjson")
