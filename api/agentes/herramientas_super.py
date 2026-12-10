"""Herramientas locales del Comprador (sin IA, deterministas)."""
import math

# Presentaciones comunes en súpers de México (gramos o mililitros por paquete, o piezas).
PRESENTACIONES = {
    "arroz": [900, 1000], "frijol": [900, 1000], "azucar": [1000, 2000], "harina": [1000],
    "aceite": [946, 1000], "leche": [1000, 1890], "crema": [200, 450], "queso": [200, 400],
    "tortilla": [1000], "pasta": [200], "consome": [100, 225], "pure de tomate": [210, 1000],
    "mantequilla": [90, 225], "huevo": [12, 18, 30], "pollo": [1000], "carne": [500, 1000],
    "chile seco": [50, 100], "especias": [30, 50],
}
POR_PIEZA = {"huevo"}  # en estos, la cantidad son piezas, no gramos
GRAMOS_POR = {"kg": 1000, "g": 1, "gr": 1, "l": 1000, "litro": 1000, "ml": 1, "taza": 240, "cda": 15,
              "cucharada": 15, "cdita": 5, "cucharadita": 5, "pizca": 0.5}
# Peso típico de una pieza para frutas y verduras que se venden por kilo.
PESO_PIEZA = {"jitomate": 150, "tomate": 150, "cebolla": 200, "papa": 200, "zanahoria": 100, "chile": 30,
              "aguacate": 200, "limon": 40, "ajo": 5, "diente de ajo": 5, "pepino": 300, "calabaza": 200}


def convertir_a_gramos(cantidad: float, unidad: str, producto: str) -> dict:
    """Convierte una cantidad de receta a gramos/ml aproximados."""
    u = unidad.lower().strip().rstrip("s")
    if u in GRAMOS_POR:
        return {"gramos": round(cantidad * GRAMOS_POR[u], 1)}
    if u in ("pieza", "pza", "unidad", "", "diente"):
        for clave, peso in PESO_PIEZA.items():
            if clave in producto.lower():
                return {"gramos": cantidad * peso, "nota": f"~{peso} g por pieza"}
        return {"piezas": cantidad}
    return {"desconocido": f"{cantidad} {unidad}", "nota": "usa tu criterio"}


def paquetes_necesarios(producto: str, gramos_necesarios: float) -> dict:
    """Cuántos paquetes comprar según las presentaciones comunes del súper."""
    for clave, tamanos in PRESENTACIONES.items():
        if clave in producto.lower():
            mejor = min(tamanos, key=lambda t: (math.ceil(gramos_necesarios / t) * t - gramos_necesarios, t))
            n = max(1, math.ceil(gramos_necesarios / mejor))
            unidad = "piezas" if clave in POR_PIEZA else "g/ml"
            return {"presentacion": f"{mejor} {unidad}", "paquetes": n, "sobra": n * mejor - gramos_necesarios}
    if gramos_necesarios > 0:  # verdura/carne por kilo: se redondea a 250 g
        kg = max(0.25, math.ceil(gramos_necesarios / 250) * 0.25)
        return {"presentacion": f"{kg:g} kg a granel", "paquetes": 1, "sobra": kg * 1000 - gramos_necesarios}
    return {"presentacion": "1 pieza", "paquetes": 1, "sobra": 0}


def sumar_total(precios: list[float]) -> dict:
    return {"total_mxn": round(sum(precios), 2)}


def _tool(nombre, desc, props, req):
    return {"name": nombre, "description": desc, "strict": True,
            "input_schema": {"type": "object", "properties": props, "required": req, "additionalProperties": False}}


HERRAMIENTAS = {
    "convertir_a_gramos": (_tool("convertir_a_gramos", "Convierte cantidad+unidad de receta a gramos o ml aproximados.",
                                 {"cantidad": {"type": "number"}, "unidad": {"type": "string"}, "producto": {"type": "string"}},
                                 ["cantidad", "unidad", "producto"]), convertir_a_gramos),
    "paquetes_necesarios": (_tool("paquetes_necesarios", "Dice qué presentación y cuántos paquetes comprar en el súper. Para huevo manda piezas en gramos_necesarios.",
                                  {"producto": {"type": "string"}, "gramos_necesarios": {"type": "number"}},
                                  ["producto", "gramos_necesarios"]), paquetes_necesarios),
    "sumar_total": (_tool("sumar_total", "Suma los precios en MXN para obtener el total exacto.",
                          {"precios": {"type": "array", "items": {"type": "number"}}}, ["precios"]), sumar_total),
}
