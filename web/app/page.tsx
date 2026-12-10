"use client";
import { useEffect, useRef, useState } from "react";

// En Vercel la API vive en el mismo dominio bajo /api. En local o con Render, define NEXT_PUBLIC_API_URL.
const API = process.env.NEXT_PUBLIC_API_URL ?? "/api";
const MAX_SUBIDA_MB = 4; // límite de cuerpo de las funciones de Vercel (4.5 MB)
const AGENTES = [
  { id: "extractor", ico: "🎬", nombre: "Extractor" },
  { id: "chef", ico: "👩‍🍳", nombre: "Chef" },
  { id: "comprador", ico: "🛒", nombre: "Comprador" },
  { id: "planificador", ico: "📅", nombre: "Planificador" },
];

type Ingrediente = { nombre: string; cantidad: number; unidad: string; inferido: boolean };
type Receta = { nombre: string; porciones: number; tiempo_minutos: number; ingredientes: Ingrediente[]; pasos: string[]; notas: string };
type Articulo = { producto: string; presentacion: string; precio_mxn: number; tienda: string; fuente: string };
type Lista = { articulos: Articulo[]; total_mxn: number; consejo_ahorro: string };
type Menu = { dias: { dia: string; comida: string; reusa: string[] }[]; ingredientes_extra: string[] };
type Evento = { agente: string; estado?: string; receta?: Receta; lista?: Lista; menu?: Menu; resultado?: any; mensaje?: string; segundos?: number };
// Si el servidor no manda nada en este tiempo, asumimos que se cayó (manda un latido cada 8 s).
const SIN_RESPUESTA_MS = 45_000;
type Estado = "espera" | "trabajando" | "listo";

export default function Inicio() {
  const [modo, setModo] = useState<"link" | "archivo">("link");
  const [url, setUrl] = useState("");
  const [archivo, setArchivo] = useState<File | null>(null);
  const [despensa, setDespensa] = useState("");
  const [conMenu, setConMenu] = useState(true);
  const [estados, setEstados] = useState<Record<string, Estado>>({});
  const [mensaje, setMensaje] = useState("");
  const [segundos, setSegundos] = useState(0);
  const [receta, setReceta] = useState<Receta | null>(null);
  const [lista, setLista] = useState<Lista | null>(null);
  const [menu, setMenu] = useState<Menu | null>(null);
  const [costo, setCosto] = useState<number | null>(null);
  const [comprados, setComprados] = useState<Set<number>>(new Set());
  const [error, setError] = useState("");
  const [cargando, setCargando] = useState(false);
  const [porciones, setPorciones] = useState(0);
  const [incrustado, setIncrustado] = useState(false);
  const [formAbierto, setFormAbierto] = useState(true);
  const refAgentes = useRef<HTMLElement>(null);
  const [guardadas, setGuardadas] = useState<{ url: string; nombre: string }[]>([]);

  useEffect(() => {
    // ?embed=1 muestra una versión compacta para meterla en un panel o iframe.
    setIncrustado(new URLSearchParams(window.location.search).get("embed") === "1");
    fetch(`${API}/guardadas`).then((r) => r.json()).then(setGuardadas).catch(() => {});
  }, []);

  function marcar(agente: string, e: Estado) {
    setEstados((prev) => {
      const nuevo = { ...prev, [agente]: e };
      // Al empezar un agente, los anteriores quedan listos.
      if (e === "trabajando") for (const a of AGENTES) { if (a.id === agente) break; nuevo[a.id] = "listo"; }
      return nuevo;
    });
  }

  function procesar(ev: Evento) {
    if (ev.agente === "latido") { setSegundos(ev.segundos ?? 0); return; }
    if (ev.estado) { marcar(ev.agente, "trabajando"); setMensaje(ev.estado); }
    if (ev.receta) { setReceta(ev.receta); setPorciones(ev.receta.porciones); marcar("chef", "listo"); }
    if (ev.lista) { setLista(ev.lista); marcar("comprador", "listo"); }
    if (ev.menu) { setMenu(ev.menu); marcar("planificador", "listo"); }
    if (ev.resultado) {
      setCosto(ev.resultado.costo_usd);
      setMensaje(ev.resultado.desde_cache ? "Receta guardada, sin costo extra." : "¡Listo!");
      setEstados(Object.fromEntries(AGENTES.map((a) => [a.id, "listo"])) as Record<string, Estado>);
    }
    if (ev.mensaje) setError(ev.mensaje);
  }

  async function enviar(e?: React.FormEvent, urlForzada?: string) {
    e?.preventDefault();
    setEstados({}); setReceta(null); setLista(null); setMenu(null); setCosto(null);
    setComprados(new Set()); setError(""); setMensaje(""); setSegundos(0); setCargando(true);
    setFormAbierto(false);
    // En celular el progreso queda abajo del teclado/formulario: lo traemos a la vista.
    setTimeout(() => refAgentes.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
    const items = despensa.split(",").map((s) => s.trim()).filter(Boolean);
    const corte = new AbortController();
    let vigia: ReturnType<typeof setTimeout> | undefined;
    const vigilar = () => {
      clearTimeout(vigia);
      vigia = setTimeout(() => corte.abort(), SIN_RESPUESTA_MS);
    };
    let terminado = false;
    try {
      vigilar();
      let r: Response;
      if (modo === "archivo" && !urlForzada) {
        if (!archivo) throw new Error("Elige un video");
        if (API.startsWith("/") && archivo.size > MAX_SUBIDA_MB * 1024 * 1024)
          throw new Error(`El video pesa más de ${MAX_SUBIDA_MB} MB. Recórtalo o mejor pega el link`);
        const fd = new FormData();
        fd.append("video", archivo);
        fd.append("con_menu", String(conMenu));
        r = await fetch(`${API}/receta/archivo`, { method: "POST", body: fd, signal: corte.signal });
      } else {
        r = await fetch(`${API}/receta`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ url: urlForzada ?? url, con_menu: conMenu, despensa: items }),
          signal: corte.signal,
        });
      }
      if (r.status === 404)
        throw new Error("No encontramos el servidor de recetas. Revisa que NEXT_PUBLIC_API_URL apunte a la API");
      if (!r.ok || !r.body) throw new Error(`El servidor respondió ${r.status}`);
      const lector = r.body.getReader();
      const dec = new TextDecoder();
      let buf = "";
      while (true) {
        const { value, done } = await lector.read();
        if (done) break;
        vigilar();
        buf += dec.decode(value, { stream: true });
        const lineas = buf.split("\n");
        buf = lineas.pop() ?? "";
        for (const l of lineas.filter(Boolean)) {
          const ev: Evento = JSON.parse(l);
          if (ev.agente === "fin" || ev.agente === "error") terminado = true;
          procesar(ev);
        }
      }
      if (!terminado)
        throw new Error("El servidor se cortó a medio camino (a veces pasa en el plan gratis con videos largos). Vuelve a intentar");
    } catch (err: any) {
      const msg = err?.name === "AbortError"
        ? "El servidor dejó de responder. Vuelve a intentar; si se repite, prueba con un video más corto"
        : err?.message ?? String(err);
      setError(/failed to fetch|load failed|networkerror/i.test(msg)
        ? "No pudimos conectar con el servidor. Si es la primera receta del día, espera un minuto a que despierte y vuelve a intentar"
        : msg);
    } finally {
      clearTimeout(vigia);
      setCargando(false);
    }
  }

  function alternar(i: number) {
    setComprados((prev) => { const s = new Set(prev); s.has(i) ? s.delete(i) : s.add(i); return s; });
  }

  function compartir() {
    if (!lista || !receta) return;
    const texto = `🛒 Lista para ${receta.nombre}\n` +
      lista.articulos.map((a) => `• ${a.producto} (${a.presentacion}) $${a.precio_mxn}`).join("\n") +
      `\nTotal aprox: $${lista.total_mxn.toFixed(0)} MXN`;
    window.open(`https://wa.me/?text=${encodeURIComponent(texto)}`, "_blank");
  }

  const factor = receta && receta.porciones > 0 && porciones > 0 ? porciones / receta.porciones : 1;
  const FRACCION: Record<number, string> = { 0.25: "¼", 0.5: "½", 0.75: "¾" };
  const cantidad = (n: number) => {
    const v = n * factor < 10 ? Math.round(n * factor * 4) / 4 : Math.round(n * factor);
    const entero = Math.floor(v), fr = FRACCION[v - entero];
    return fr ? `${entero || ""}${fr}` : String(v);
  };
  const ABREV = new Set(["g", "kg", "ml", "l", "cda", "cdita", "gr"]);
  const unidad = (u: string, n: number) => (n * factor > 1 && !ABREV.has(u.toLowerCase()) && !u.endsWith("s") ? (/[aeiou]$/i.test(u) ? u + "s" : u + "es") : u);

  const pendiente = lista ? lista.articulos.reduce((s, a, i) => s + (comprados.has(i) ? 0 : a.precio_mxn), 0) : 0;

  return (
    <main>
      {!incrustado && <h1>🍲 Recetas-video</h1>}
      {!incrustado && <p className="sub">Pega el link de un video de cocina y te damos la receta, la lista del súper con precios y tu menú de la semana.</p>}

      {!formAbierto && (
        <div className="tarjeta compacto">
          <span className="recorte">{modo === "link" ? url : archivo?.name}</span>
          <button type="button" className="sec" disabled={cargando} onClick={() => setFormAbierto(true)}>Otra receta</button>
        </div>
      )}
      {formAbierto && <form onSubmit={enviar} className="tarjeta" style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        <div className="pestanas">
          <button type="button" className={modo === "link" ? "activa" : ""} onClick={() => setModo("link")}>Pegar link</button>
          <button type="button" className={modo === "archivo" ? "activa" : ""} onClick={() => setModo("archivo")}>Subir video</button>
        </div>
        {modo === "link" ? (
          <input type="url" value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://www.youtube.com/watch?v=…" required />
        ) : (
          <input type="file" accept="video/*" onChange={(e) => setArchivo(e.target.files?.[0] ?? null)} required />
        )}
        <input type="text" value={despensa} onChange={(e) => setDespensa(e.target.value)} placeholder="¿Qué ya tienes en casa? (ej. sal, aceite, cebolla)" />
        <label><input type="checkbox" checked={conMenu} onChange={(e) => setConMenu(e.target.checked)} /> Armar también el menú de la semana</label>
        <button disabled={cargando}>{cargando ? "Cocinando…" : "Sacar receta"}</button>
      </form>}

      {(cargando || Object.keys(estados).length > 0) && (
        <section className="tarjeta" ref={refAgentes}>
          <div className="agentes">
            {AGENTES.map((a) => (
              <div key={a.id} className={`agente ${estados[a.id] ?? ""}`}>
                <div className="ico">{a.ico}</div>{a.nombre}
              </div>
            ))}
          </div>
          <div className="estado">{mensaje}{cargando && segundos >= 15 && ` (${segundos} s)`}</div>
        </section>
      )}

      {error && <p className="error tarjeta">Algo falló: {error}.{modo === "link" && " Si el link no funciona, prueba subiendo el video."}</p>}

      {receta && (
        <section className="tarjeta">
          <h2 style={{ marginTop: 0 }}>{receta.nombre}</h2>
          <p className="fila" style={{ alignItems: "center" }}>
            🍽️
            <button type="button" className="sec" style={{ padding: "4px 12px" }} onClick={() => setPorciones(Math.max(1, porciones - 1))}>−</button>
            <b>{porciones} porciones</b>
            <button type="button" className="sec" style={{ padding: "4px 12px" }} onClick={() => setPorciones(porciones + 1)}>+</button>
            · ⏱️ {receta.tiempo_minutos} min
          </p>
          <h3>Ingredientes</h3>
          <ul>{receta.ingredientes.map((g, i) => (
            <li key={i}>{cantidad(g.cantidad)} {unidad(g.unidad, g.cantidad)} {g.nombre}{g.inferido && <span className="etq">visto en el video</span>}</li>
          ))}</ul>
          <h3>Pasos</h3>
          <ol>{receta.pasos.map((p, i) => <li key={i} style={{ marginBottom: 6 }}>{p}</li>)}</ol>
          {receta.notas && <p><em>{receta.notas}</em></p>}
        </section>
      )}

      {lista && (
        <section className="tarjeta lista">
          <h2 style={{ marginTop: 0 }}>🛒 Lista del súper</h2>
          {factor !== 1 && <p className="tienda">La lista es para {receta?.porciones} porciones; ajusta cantidades si cocinas para {porciones}.</p>}
          {lista.articulos.map((a, i) => (
            <label key={i} className={comprados.has(i) ? "tachado" : ""}>
              <input type="checkbox" checked={comprados.has(i)} onChange={() => alternar(i)} />
              <span>{a.producto} <small>({a.presentacion})</small><br />
                <span className="tienda">{a.tienda}{a.fuente === "estimado" && <span className="etq">estimado</span>}</span></span>
              <span className="precio">${a.precio_mxn.toFixed(0)}</span>
            </label>
          ))}
          <p><b>Total: ${lista.total_mxn.toFixed(0)} MXN</b></p>
          <p>💡 {lista.consejo_ahorro}</p>
          <p className="tienda">Toca un producto cuando ya lo tengas en el carrito.</p>
        </section>
      )}

      {menu && (
        <section className="tarjeta">
          <h2 style={{ marginTop: 0 }}>📅 Menú de la semana</h2>
          <ul>{menu.dias.map((d, i) => (
            <li key={i} style={{ marginBottom: 6 }}><b>{d.dia}:</b> {d.comida}{d.reusa.length > 0 && <small> (reusa {d.reusa.join(", ")})</small>}</li>
          ))}</ul>
          {menu.ingredientes_extra.length > 0 && <p>Para la semana compra además: {menu.ingredientes_extra.join(", ")}.</p>}
        </section>
      )}

      {lista && (
        <div className="barra">
          <span><b>Te falta ${pendiente.toFixed(0)}</b><br /><small>de ${lista.total_mxn.toFixed(0)} MXN</small></span>
          <button type="button" onClick={compartir}>Mandar por WhatsApp</button>
        </div>
      )}

      {costo !== null && !incrustado && <p className="pie">Costo de IA de esta receta: ${costo.toFixed(2)} USD</p>}

      {guardadas.length > 0 && !cargando && (
        <section className="tarjeta">
          <h3 style={{ marginTop: 0 }}>Recetas ya cocinadas</h3>
          <div className="fila">{guardadas.map((g) => (
            <button key={g.url} type="button" className="sec" onClick={() => { setModo("link"); setUrl(g.url); enviar(undefined, g.url); }}>{g.nombre || g.url}</button>
          ))}</div>
        </section>
      )}
    </main>
  );
}
