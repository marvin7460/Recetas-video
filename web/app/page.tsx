"use client";
import { useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const NOMBRES: Record<string, string> = { extractor: "🎬 Extractor", chef: "👩‍🍳 Chef", comprador: "🛒 Comprador", planificador: "📅 Planificador" };

type Evento = { agente: string; estado?: string; receta?: any; lista?: any; menu?: any; resultado?: any; mensaje?: string };

export default function Inicio() {
  const [url, setUrl] = useState("");
  const [conMenu, setConMenu] = useState(true);
  const [pasos, setPasos] = useState<string[]>([]);
  const [receta, setReceta] = useState<any>(null);
  const [lista, setLista] = useState<any>(null);
  const [menu, setMenu] = useState<any>(null);
  const [costo, setCosto] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [cargando, setCargando] = useState(false);

  async function enviar(e: React.FormEvent) {
    e.preventDefault();
    setPasos([]); setReceta(null); setLista(null); setMenu(null); setCosto(null); setError(""); setCargando(true);
    try {
      const r = await fetch(`${API}/receta`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url, con_menu: conMenu }) });
      const lector = r.body!.getReader();
      const dec = new TextDecoder();
      let buf = "";
      while (true) {
        const { value, done } = await lector.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const lineas = buf.split("\n");
        buf = lineas.pop() ?? "";
        for (const l of lineas.filter(Boolean)) {
          const ev: Evento = JSON.parse(l);
          if (ev.estado) setPasos((p) => [...p, `${NOMBRES[ev.agente] ?? ev.agente}: ${ev.estado}`]);
          if (ev.receta) setReceta(ev.receta);
          if (ev.lista) setLista(ev.lista);
          if (ev.menu) setMenu(ev.menu);
          if (ev.resultado) setCosto(ev.resultado.costo_usd);
          if (ev.mensaje) setError(ev.mensaje);
        }
      }
    } catch (err: any) {
      setError(String(err));
    } finally {
      setCargando(false);
    }
  }

  return (
    <main>
      <h1>🍲 Recetas-video</h1>
      <p>Pega el link de un video de cocina (YouTube o TikTok) y te damos la receta, la lista del súper con precios y tu menú de la semana.</p>
      <form onSubmit={enviar} style={{ display: "flex", flexDirection: "column", gap: 8 }}>
        <input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://www.youtube.com/watch?v=…" required style={{ padding: 12, fontSize: 16 }} />
        <label><input type="checkbox" checked={conMenu} onChange={(e) => setConMenu(e.target.checked)} /> Armar también el menú de la semana</label>
        <button disabled={cargando} style={{ padding: 12, fontSize: 16 }}>{cargando ? "Cocinando…" : "Sacar receta"}</button>
      </form>

      {pasos.length > 0 && <ul>{pasos.map((p, i) => <li key={i}>{p}</li>)}</ul>}
      {error && <p style={{ color: "crimson" }}>Algo falló: {error}</p>}

      {receta && (
        <section>
          <h2>{receta.nombre}</h2>
          <p>{receta.porciones} porciones · {receta.tiempo_minutos} min</p>
          <h3>Ingredientes</h3>
          <ul>{receta.ingredientes.map((g: any, i: number) => <li key={i}>{g.cantidad} {g.unidad} {g.nombre}{g.inferido ? " (visto en el video)" : ""}</li>)}</ul>
          <h3>Pasos</h3>
          <ol>{receta.pasos.map((p: string, i: number) => <li key={i}>{p}</li>)}</ol>
          {receta.notas && <p><em>{receta.notas}</em></p>}
        </section>
      )}

      {lista && (
        <section>
          <h2>🛒 Lista del súper · ${lista.total_mxn.toFixed(2)} MXN</h2>
          <table style={{ width: "100%" }}>
            <tbody>{lista.articulos.map((a: any, i: number) => (
              <tr key={i}><td>{a.producto}</td><td>{a.presentacion}</td><td>${a.precio_mxn}</td><td>{a.tienda}</td></tr>
            ))}</tbody>
          </table>
          <p>💡 {lista.consejo_ahorro}</p>
        </section>
      )}

      {menu && (
        <section>
          <h2>📅 Menú de la semana</h2>
          <ul>{menu.dias.map((d: any, i: number) => <li key={i}><b>{d.dia}:</b> {d.comida}</li>)}</ul>
        </section>
      )}

      {costo !== null && <p style={{ opacity: 0.6 }}>Costo de IA de esta receta: ${costo} USD</p>}
    </main>
  );
}
