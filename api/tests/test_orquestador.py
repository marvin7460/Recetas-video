import json

from fastapi.testclient import TestClient

from agentes import cache, chef, comprador, extractor, orquestador, planificador
from tests.conftest import cabeceras

RECETA = {"nombre": "Prueba", "porciones": 2, "tiempo_minutos": 10, "ingredientes": [], "pasos": [], "notas": ""}


def _parchar(monkeypatch, tmp_path, llamadas):
    monkeypatch.setattr(cache, "CARPETA", str(tmp_path))
    monkeypatch.setattr(extractor, "extraer", lambda **k: llamadas.append("ext") or
                        {"titulo": "t", "descripcion": "", "transcripcion": "x", "frames": []})
    monkeypatch.setattr(chef, "cocinar", lambda e: llamadas.append("chef") or RECETA)
    monkeypatch.setattr(comprador, "comprar", lambda r, d=None, al_usar=None: {"articulos": [], "total_mxn": 0, "consejo_ahorro": ""})
    monkeypatch.setattr(planificador, "planear", lambda r: {"dias": [], "ingredientes_extra": []})


def test_flujo_completo_y_cache(monkeypatch, tmp_path):
    llamadas, eventos = [], []
    _parchar(monkeypatch, tmp_path, llamadas)
    monkeypatch.setattr(orquestador.time, "sleep", lambda s: None)
    url = "https://www.youtube.com/watch?v=abcdefghijk"
    r = orquestador.correr(url=url, avisar=lambda a, d: eventos.append(a))
    assert r["receta"]["nombre"] == "Prueba" and r["menu"] is not None
    assert eventos[0] == "extractor" and "planificador" in eventos
    # Mismo video con otro formato de link: sale del caché sin llamar a los agentes.
    r2 = orquestador.correr(url="https://youtu.be/abcdefghijk")
    assert r2["desde_cache"] and llamadas.count("chef") == 1
    assert cache.listar()[0]["nombre"] == "Prueba"


def test_endpoint_transmite_eventos(monkeypatch, tmp_path):
    _parchar(monkeypatch, tmp_path, [])
    import main

    with TestClient(main.app) as c:
        r = c.post("/receta", headers=cabeceras(c), json={"url": "https://youtu.be/zzzzzzzzzzz", "con_menu": False})
        lineas = [json.loads(l) for l in r.text.splitlines()]
    assert lineas[-1]["agente"] == "fin"
    assert lineas[-1]["resultado"]["menu"] is None


def test_error_llega_a_la_pantalla(monkeypatch, tmp_path):
    _parchar(monkeypatch, tmp_path, [])
    def falla(**k):
        raise RuntimeError("TikTok bloqueó la descarga")
    monkeypatch.setattr(extractor, "extraer", falla)
    import main

    with TestClient(main.app) as c:
        r = c.post("/receta", headers=cabeceras(c), json={"url": "https://tiktok.com/x"})
    assert "TikTok bloqueó" in r.text.splitlines()[-1]


def test_cors_acepta_panel_deska(monkeypatch, tmp_path):
    _parchar(monkeypatch, tmp_path, [])
    import main
    with TestClient(main.app) as c:
        r = c.options("/receta", headers={"Origin": "null", "Access-Control-Request-Method": "POST",
                                           "Access-Control-Request-Headers": "content-type"})
    assert r.headers["access-control-allow-origin"] == "*"


def test_rutas_con_prefijo_api_para_vercel(monkeypatch, tmp_path):
    _parchar(monkeypatch, tmp_path, [])
    import main

    with TestClient(main.app) as c:
        assert c.get("/salud").json() == {"ok": True}
        assert c.get("/api/salud").json() == {"ok": True}
        r = c.post("/api/receta", headers=cabeceras(c), json={"url": "https://youtu.be/yyyyyyyyyyy", "con_menu": False})
    assert r.text.splitlines()[-1].startswith('{"agente": "fin"')


def test_latido_y_limite_de_tiempo(monkeypatch, tmp_path):
    """Si un agente se tarda, la pantalla recibe latidos y al final un error, nunca se queda colgada."""
    import threading
    _parchar(monkeypatch, tmp_path, [])
    suelta = threading.Event()
    monkeypatch.setattr(extractor, "extraer", lambda **k: suelta.wait(5) or {})
    import main
    monkeypatch.setattr(main, "LATIDO_SEG", 0.05)
    monkeypatch.setattr(main, "LIMITE_SEG", 0.3)
    with TestClient(main.app) as c:
        r = c.post("/receta", headers=cabeceras(c), json={"url": "https://tiktok.com/lento"})
    suelta.set()
    lineas = [json.loads(l) for l in r.text.splitlines()]
    assert any(l["agente"] == "latido" for l in lineas)
    assert lineas[-1]["agente"] == "error" and "tardó demasiado" in lineas[-1]["mensaje"]


def test_receta_pide_sesion(monkeypatch, tmp_path):
    """El flujo en vivo ya no está abierto: sin sesión no se gasta saldo de la API."""
    _parchar(monkeypatch, tmp_path, [])
    import main
    with TestClient(main.app) as c:
        assert c.post("/receta", json={"url": "https://youtu.be/wwwwwwwwwww"}).status_code == 401
