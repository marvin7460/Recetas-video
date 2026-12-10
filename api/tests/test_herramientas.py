from agentes import herramientas_super as h


def test_convertir_unidades():
    assert h.convertir_a_gramos(2, "tazas", "arroz")["gramos"] == 480
    assert h.convertir_a_gramos(3, "pieza", "jitomate saladet")["gramos"] == 450
    assert "piezas" in h.convertir_a_gramos(2, "pieza", "bolillo")


def test_paquetes_elige_presentacion_con_menos_sobra():
    r = h.paquetes_necesarios("arroz blanco", 480)
    assert r["paquetes"] == 1 and r["presentacion"] == "900 g/ml"
    r = h.paquetes_necesarios("huevo", 20)
    assert r["presentacion"] == "12 piezas" and r["paquetes"] == 2


def test_granel_redondea_a_cuarto_de_kilo():
    assert h.paquetes_necesarios("jitomate", 450)["presentacion"] == "0.5 kg a granel"


def test_definiciones_validas():
    for d, f in h.HERRAMIENTAS.values():
        assert d["input_schema"]["additionalProperties"] is False and callable(f)


def test_bucle_agente_ejecuta_herramientas(monkeypatch):
    """Simula dos respuestas de Claude: una pide herramienta, la otra termina."""
    from types import SimpleNamespace as N
    from agentes import llm
    respuestas = [
        N(stop_reason="tool_use", container=None, usage=N(input_tokens=10, output_tokens=5, server_tool_use=None),
          content=[N(type="tool_use", id="t1", name="sumar_total", input={"precios": [10, 20.5]})]),
        N(stop_reason="end_turn", container=None, usage=N(input_tokens=10, output_tokens=5, server_tool_use=None),
          content=[N(type="text", text="Total 30.5")]),
    ]
    enviados = []
    monkeypatch.setattr(llm.cliente.beta.messages, "create", lambda **k: enviados.append(k) or respuestas.pop(0))
    usadas = []
    texto = llm.agente("s", "x", h.HERRAMIENTAS, al_usar=lambda n, e: usadas.append(n))
    assert texto == "Total 30.5" and usadas == ["sumar_total"]
    assert '"total_mxn": 30.5' in enviados[1]["messages"][2]["content"][0]["content"]
