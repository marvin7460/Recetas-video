from fastapi.testclient import TestClient

from agentes import cuentas, llm
from tests.conftest import cabeceras


def test_registro_entrar_y_errores():
    import main
    with TestClient(main.app) as c:
        h = cabeceras(c)
        assert c.get("/auth/yo", headers=h).json()["email"] == "ana@prueba.mx"
        assert c.post("/auth/registro", json={"email": "ana@prueba.mx", "nombre": "A", "password": "secreta1"}).status_code == 400
        assert c.post("/auth/entrar", json={"email": "ana@prueba.mx", "password": "mala"}).status_code == 400
        assert c.get("/auth/yo").status_code == 401
        assert c.get("/auth/yo", headers={"Authorization": "Bearer basura.firma"}).status_code == 401
        assert c.post("/trabajos", json={"url": "https://x.com/v"}).status_code == 401


def test_cada_quien_ve_solo_sus_recetas():
    import main
    with TestClient(main.app) as c:
        ana, beto = cabeceras(c), cabeceras(c, "beto@prueba.mx")
        uid = c.get("/auth/yo", headers=ana).json()["id"]
        rid = cuentas.guardar_receta(uid, "https://x.com/v", {"receta": {"nombre": "Sopa"}, "lista": {"total_mxn": 50}, "costo_usd": 0.4})
        assert c.get("/mis-recetas", headers=ana).json()[0]["nombre"] == "Sopa"
        assert c.get("/mis-recetas", headers=beto).json() == []
        assert c.get(f"/mis-recetas/{rid}", headers=beto).status_code == 404
        assert c.get(f"/mis-recetas/{rid}", headers=ana).json()["receta"]["nombre"] == "Sopa"
        c.delete(f"/mis-recetas/{rid}", headers=ana)
        assert c.get("/mis-recetas", headers=ana).json() == []


def test_admin_cambia_modelo_sin_reiniciar():
    import main
    with TestClient(main.app) as c:
        assert c.get("/admin/resumen", headers=cabeceras(c)).status_code == 403
        admin = cabeceras(c, "admin@prueba.mx")
        assert c.get("/auth/yo", headers=admin).json()["admin"] is True
        r = c.put("/admin/ajustes", json={"modelo": "claude-sonnet-5-5", "esfuerzo": "low", "limite_diario": 2}, headers=admin)
        assert r.json()["modelo"] == "claude-sonnet-5-5"
        assert llm.modelo() == "claude-sonnet-5-5" and llm._esfuerzo("high") == "low"
        assert c.put("/admin/ajustes", json={"modelo": "gpt"}, headers=admin).status_code == 400
        resumen = c.get("/admin/resumen", headers=admin).json()
        assert resumen["usuarios"] == 2 and "claude-haiku-5-5" in resumen["modelos"]


def test_limite_diario():
    import main
    with TestClient(main.app) as c:
        cuentas.cambiar_ajustes({"limite_diario": "1"})
        h = cabeceras(c)
        uid = c.get("/auth/yo", headers=h).json()["id"]
        cuentas.guardar_receta(uid, "https://x.com/1", {"receta": {"nombre": "A"}, "costo_usd": 0.5})
        r = c.post("/trabajos", json={"url": "https://x.com/2"}, headers=h)
        assert r.status_code == 429 and "límite" in r.json()["detail"]


def test_turso_traduce_valores():
    from agentes import db
    assert db._valor_turso(3) == {"type": "integer", "value": "3"}
    assert db._valor_turso(None) == {"type": "null"}
    assert db._desde_turso({"type": "integer", "value": "7"}) == 7
    assert db._desde_turso({"type": "text", "value": "hola"}) == "hola"
