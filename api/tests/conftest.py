import os
import sys

os.environ.setdefault("ANTHROPIC_API_KEY", "prueba")
os.environ["ADMIN_EMAILS"] = "admin@prueba.mx"
os.environ.pop("TURSO_URL", None)
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def base_temporal(tmp_path):
    from agentes import cuentas, db
    db.reiniciar_para_pruebas(str(tmp_path / "datos.db"))
    cuentas._cache_ajustes = (0.0, {})
    cuentas.ADMINS = {"admin@prueba.mx"}


def cabeceras(c, email="ana@prueba.mx"):
    r = c.post("/auth/registro", json={"email": email, "nombre": "Ana", "password": "secreta1"})
    if r.status_code != 200:
        r = c.post("/auth/entrar", json={"email": email, "password": "secreta1"})
    return {"Authorization": f"Bearer {r.json()['token']}"}
