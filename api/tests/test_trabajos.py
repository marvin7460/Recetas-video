import threading
import time

from fastapi.testclient import TestClient

from agentes import comprador, extractor, orquestador, trabajos
from tests.conftest import cabeceras
from tests.test_orquestador import _parchar


def _esperar(c, tid, limite=5):
    fin = time.time() + limite
    while time.time() < fin:
        v = c.get(f"/trabajos/{tid}").json()
        if v["estado"] != "trabajando":
            return v
        time.sleep(0.02)
    raise AssertionError("el trabajo no terminó")


def test_trabajo_responde_al_instante_y_luego_entrega(monkeypatch, tmp_path):
    _parchar(monkeypatch, tmp_path, [])
    monkeypatch.setattr(orquestador.time, "sleep", lambda s: None)
    import main
    with TestClient(main.app) as c:
        r = c.post("/trabajos", json={"url": "https://vt.tiktok.com/AAA/"}, headers=cabeceras(c)).json()
        v = _esperar(c, r["id"])
        assert v["estado"] == "listo" and v["resultado"]["receta"]["nombre"] == "Prueba"
        assert [e["agente"] for e in v["eventos"]][:1] == ["extractor"]
        # 'desde' devuelve solo lo nuevo
        assert c.get(f"/trabajos/{r['id']}?desde={v['total_eventos']}").json()["eventos"] == []
        # También bajo /api
        assert c.get(f"/api/trabajos/{r['id']}").status_code == 200


def test_mismo_video_no_se_cobra_dos_veces(monkeypatch, tmp_path):
    llamadas = []
    _parchar(monkeypatch, tmp_path, llamadas)
    suelta = threading.Event()
    lento = extractor.extraer
    monkeypatch.setattr(extractor, "extraer", lambda **k: suelta.wait(5) and lento(**k))
    import main
    with TestClient(main.app) as c:
        a = c.post("/trabajos", json={"url": "https://vt.tiktok.com/BBB/"}, headers=cabeceras(c)).json()
        b = c.post("/trabajos", json={"url": "https://vt.tiktok.com/BBB/"}, headers=cabeceras(c, "beto@prueba.mx")).json()
        assert b["id"] == a["id"] and b["repetido"]
        suelta.set()
        _esperar(c, a["id"])
        # A los dos usuarios les queda la receta en "Mis recetas"
        assert len(c.get("/mis-recetas", headers=cabeceras(c)).json()) == 1
        assert len(c.get("/mis-recetas", headers=cabeceras(c, "beto@prueba.mx")).json()) == 1
    assert llamadas.count("chef") == 1


def test_si_falla_el_comprador_no_se_repite_el_chef(monkeypatch, tmp_path):
    llamadas = []
    _parchar(monkeypatch, tmp_path, llamadas)
    bueno = comprador.comprar
    monkeypatch.setattr(comprador, "comprar", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("sin red")))
    import main
    with TestClient(main.app) as c:
        v = _esperar(c, c.post("/trabajos", json={"url": "https://vt.tiktok.com/CCC/"}, headers=cabeceras(c)).json()["id"])
        assert v["estado"] == "error" and "sin red" in v["mensaje"]
        monkeypatch.setattr(comprador, "comprar", bueno)
        v = _esperar(c, c.post("/trabajos", json={"url": "https://vt.tiktok.com/CCC/"}, headers=cabeceras(c)).json()["id"])
        assert v["estado"] == "listo"
    assert llamadas.count("ext") == 1 and llamadas.count("chef") == 1


def test_trabajo_desconocido_y_limite(monkeypatch, tmp_path):
    _parchar(monkeypatch, tmp_path, [])
    suelta = threading.Event()
    monkeypatch.setattr(extractor, "extraer", lambda **k: suelta.wait(5) or {})
    monkeypatch.setattr(trabajos, "LIMITE_SEG", -1)
    import main
    with TestClient(main.app) as c:
        assert c.get("/trabajos/noexiste").status_code == 404
        v = c.get(f"/trabajos/{c.post('/trabajos', json={'url': 'https://x.com/lento'}, headers=cabeceras(c)).json()['id']}").json()
    suelta.set()
    assert v["estado"] == "error" and "tardó demasiado" in v["mensaje"]
