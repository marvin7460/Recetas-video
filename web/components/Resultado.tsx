"use client";
import { useState } from "react";
import { Clock, Minus, Plus, Users, Send, Lightbulb, Check } from "lucide-react";
import { compartirLista, Lista, Menu, Receta } from "../lib/api";

const FRACCION: Record<number, string> = { 0.25: "¼", 0.5: "½", 0.75: "¾" };
const ABREV = new Set(["g", "kg", "ml", "l", "cda", "cdita", "gr"]);

export function Resultado({ receta, lista, menu }: { receta: Receta | null; lista: Lista | null; menu: Menu | null }) {
  const [porciones, setPorciones] = useState(receta?.porciones ?? 0);
  const [comprados, setComprados] = useState<Set<number>>(new Set());
  const [pestana, setPestana] = useState<"receta" | "lista" | "menu">("receta");

  const p = porciones || receta?.porciones || 0;
  const factor = receta && receta.porciones > 0 && p > 0 ? p / receta.porciones : 1;
  const cantidad = (n: number) => {
    const v = n * factor < 10 ? Math.round(n * factor * 4) / 4 : Math.round(n * factor);
    const entero = Math.floor(v), fr = FRACCION[v - entero];
    return fr ? `${entero || ""}${fr}` : String(v);
  };
  const unidad = (u: string, n: number) =>
    n * factor > 1 && !ABREV.has(u.toLowerCase()) && !u.endsWith("s") ? (/[aeiou]$/i.test(u) ? u + "s" : u + "es") : u;
  const pendiente = lista ? lista.articulos.reduce((s, a, i) => s + (comprados.has(i) ? 0 : a.precio_mxn), 0) : 0;
  const alternar = (i: number) => setComprados((prev) => { const s = new Set(prev); s.has(i) ? s.delete(i) : s.add(i); return s; });

  if (!receta) return null;
  return (
    <>
      <section className="tarjeta receta-cabeza">
        <h2>{receta.nombre}</h2>
        <div className="meta">
          <span><Clock size={16} /> {receta.tiempo_minutos} min</span>
          <span className="porciones">
            <Users size={16} />
            <button type="button" className="icono" aria-label="Menos porciones" onClick={() => setPorciones(Math.max(1, p - 1))}><Minus size={16} /></button>
            <b>{p}</b> porciones
            <button type="button" className="icono" aria-label="Más porciones" onClick={() => setPorciones(p + 1)}><Plus size={16} /></button>
          </span>
        </div>
      </section>

      <div className="segmento pestanas-resultado" role="tablist">
        <button type="button" className={pestana === "receta" ? "activo" : ""} onClick={() => setPestana("receta")}>Receta</button>
        <button type="button" className={pestana === "lista" ? "activo" : ""} onClick={() => setPestana("lista")} disabled={!lista}>Súper{lista ? ` · $${lista.total_mxn.toFixed(0)}` : ""}</button>
        <button type="button" className={pestana === "menu" ? "activo" : ""} onClick={() => setPestana("menu")} disabled={!menu}>Semana</button>
      </div>

      {pestana === "receta" && (
        <section className="tarjeta">
          <h3>Ingredientes</h3>
          <ul className="ingredientes">
            {receta.ingredientes.map((i, k) => (
              <li key={k}>
                <span className="cant">{cantidad(i.cantidad)} {unidad(i.unidad, i.cantidad)}</span>
                <span>{i.nombre}{!i.inferido && <span className="etiqueta">en el video</span>}</span>
              </li>
            ))}
          </ul>
          <h3>Preparación</h3>
          <ol className="pasos">{receta.pasos.map((s, k) => <li key={k}>{s}</li>)}</ol>
          {receta.notas && <p className="nota">{receta.notas}</p>}
        </section>
      )}

      {pestana === "lista" && lista && (
        <section className="tarjeta">
          <p className="ayuda">Toca un producto cuando ya esté en tu carrito.</p>
          <ul className="lista-super">
            {lista.articulos.map((a, i) => (
              <li key={i} className={comprados.has(i) ? "hecho" : ""} onClick={() => alternar(i)}>
                <span className="casilla">{comprados.has(i) && <Check size={14} />}</span>
                <span className="producto">
                  {a.producto}
                  <small>{a.presentacion} · {a.tienda}</small>
                </span>
                <span className="precio">${a.precio_mxn.toFixed(0)}</span>
              </li>
            ))}
          </ul>
          <div className="total"><span>Total estimado</span><b>${lista.total_mxn.toFixed(0)} MXN</b></div>
          {lista.consejo_ahorro && <p className="nota"><Lightbulb size={16} /> {lista.consejo_ahorro}</p>}
        </section>
      )}

      {pestana === "menu" && menu && (
        <section className="tarjeta">
          <ul className="menu-semana">
            {menu.dias.map((d, i) => (
              <li key={i}>
                <span className="dia">{d.dia.slice(0, 3)}</span>
                <span>{d.comida}{d.reusa.length > 0 && <small>Aprovecha: {d.reusa.join(", ")}</small>}</span>
              </li>
            ))}
          </ul>
          {menu.ingredientes_extra.length > 0 && <p className="nota">Para la semana compra además: {menu.ingredientes_extra.join(", ")}.</p>}
        </section>
      )}

      {lista && (
        <div className="barra-inferior">
          <span><small>Te falta</small><b>${pendiente.toFixed(0)}</b></span>
          <button type="button" className="primario" onClick={() => compartirLista(receta.nombre, lista)}><Send size={16} /> Mandar lista</button>
        </div>
      )}
    </>
  );
}
