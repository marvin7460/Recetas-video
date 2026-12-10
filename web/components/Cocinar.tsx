"use client";
import { useRef, useState } from "react";
import { Link2, Upload, Clapperboard, ChefHat, ShoppingCart, CalendarDays, Check, Loader2, RotateCcw } from "lucide-react";
import { API, api, ErrorApi, Evento, Lista, MAX_SUBIDA_MB, Menu, Receta } from "../lib/api";
import { Resultado } from "./Resultado";

type Estado = "espera" | "trabajando" | "listo";
const AGENTES = [
  { id: "extractor", nombre: "Extractor", hace: "Ve y escucha el video", Icono: Clapperboard },
  { id: "chef", nombre: "Chef", hace: "Escribe la receta", Icono: ChefHat },
  { id: "comprador", nombre: "Comprador", hace: "Cotiza en el súper", Icono: ShoppingCart },
  { id: "planificador", nombre: "Planificador", hace: "Arma tu semana", Icono: CalendarDays },
];

export function Cocinar({ alTerminar }: { alTerminar: () => void }) {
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
  const [error, setError] = useState("");
  const [cargando, setCargando] = useState(false);
  const [terminado, setTerminado] = useState(false);
  const refProgreso = useRef<HTMLElement>(null);

  function marcar(agente: string, e: Estado) {
    setEstados((prev) => {
      const nuevo = { ...prev, [agente]: e };
      if (e === "trabajando") for (const a of AGENTES) { if (a.id === agente) break; nuevo[a.id] = "listo"; }
      return nuevo;
    });
  }

  function procesar(ev: Evento) {
    if (ev.estado) { marcar(ev.agente, "trabajando"); setMensaje(ev.estado); }
    if (ev.receta) { setReceta(ev.receta); marcar("chef", "listo"); }
    if (ev.lista) { setLista(ev.lista); marcar("comprador", "listo"); }
    if (ev.menu) { setMenu(ev.menu); marcar("planificador", "listo"); }
  }

  function reiniciar() {
    setEstados({}); setReceta(null); setLista(null); setMenu(null); setError(""); setMensaje("");
    setSegundos(0); setTerminado(false);
  }

  async function enviar(e: React.FormEvent) {
    e.preventDefault();
    if (cargando) return; // nunca dos pedidos a la vez: cada uno cuesta
    reiniciar();
    setCargando(true);
    setTimeout(() => refProgreso.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
    const items = despensa.split(",").map((s) => s.trim()).filter(Boolean);
    try {
      let pedido: { id: string; repetido: boolean };
      if (modo === "archivo") {
        if (!archivo) throw new Error("Elige un video");
        if (API.startsWith("/") && archivo.size > MAX_SUBIDA_MB * 1024 * 1024)
          throw new Error(`El video pesa más de ${MAX_SUBIDA_MB} MB. Recórtalo o pega el link`);
        const fd = new FormData();
        fd.append("video", archivo);
        fd.append("con_menu", String(conMenu));
        pedido = await api("/trabajos/archivo", { method: "POST", body: fd });
      } else {
        pedido = await api("/trabajos", { method: "POST", body: JSON.stringify({ url, con_menu: conMenu, despensa: items }) });
      }
      if (pedido.repetido) setMensaje("Ese video ya se está cocinando. Te mostramos cómo va.");

      // La API trabaja en segundo plano; preguntamos cada 2 s. Un fallo de red no vuelve a cobrar.
      let desde = 0, fallos = 0;
      while (true) {
        await new Promise((ok) => setTimeout(ok, 2000));
        let v: any;
        try {
          v = await api(`/trabajos/${pedido.id}?desde=${desde}`);
          fallos = 0;
        } catch (err) {
          if ((err instanceof ErrorApi && err.estado === 404) || ++fallos > 10) throw err;
          continue;
        }
        for (const ev of v.eventos as Evento[]) procesar(ev);
        desde = v.total_eventos;
        setSegundos(v.segundos);
        if (v.estado === "listo") {
          const r = v.resultado;
          setReceta(r.receta); setLista(r.lista); setMenu(r.menu);
          setEstados(Object.fromEntries(AGENTES.map((a) => [a.id, "listo"])) as Record<string, Estado>);
          setMensaje(r.desde_cache ? "Ya teníamos este video: sin costo extra." : "Listo. Quedó guardada en Mis recetas.");
          setTerminado(true);
          alTerminar();
          break;
        }
        if (v.estado === "error") throw new Error(v.mensaje);
      }
    } catch (err: any) {
      setError(err?.message ?? String(err));
    } finally {
      setCargando(false);
    }
  }

  const pasos = AGENTES.filter((a) => a.id !== "planificador" || conMenu);
  const listos = pasos.filter((a) => estados[a.id] === "listo").length;
  const actual = pasos.find((a) => estados[a.id] === "trabajando");
  const pct = terminado ? 100 : Math.max(4, Math.round(((listos + (actual ? 0.5 : 0)) / pasos.length) * 100));
  const mostrarProgreso = cargando || terminado || Object.keys(estados).length > 0 || !!error;
  const formularioVisible = !cargando && !terminado;

  return (
    <>
      {formularioVisible && (
        <form onSubmit={enviar} className="tarjeta formulario">
          <h2 className="titulo-seccion">Nueva receta</h2>
          <div className="segmento">
            <button type="button" className={modo === "link" ? "activo" : ""} onClick={() => setModo("link")}><Link2 size={16} /> Pegar link</button>
            <button type="button" className={modo === "archivo" ? "activo" : ""} onClick={() => setModo("archivo")}><Upload size={16} /> Subir video</button>
          </div>
          {modo === "link" ? (
            <label className="campo">Link del video
              <input type="url" inputMode="url" value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://www.tiktok.com/…" required />
            </label>
          ) : (
            <label className="campo">Video de tu galería
              <input type="file" accept="video/*" onChange={(e) => setArchivo(e.target.files?.[0] ?? null)} required />
            </label>
          )}
          <label className="campo">¿Qué ya tienes en casa? <span className="opcional">Opcional</span>
            <input value={despensa} onChange={(e) => setDespensa(e.target.value)} placeholder="sal, aceite, cebolla" />
          </label>
          <label className="interruptor">
            <input type="checkbox" checked={conMenu} onChange={(e) => setConMenu(e.target.checked)} />
            <span>Armar también el menú de la semana</span>
          </label>
          <button className="primario">Sacar receta</button>
        </form>
      )}

      {mostrarProgreso && (
        <section className="tarjeta progreso" ref={refProgreso} aria-live="polite">
          <div className="progreso-cabeza">
            <span className="paso-actual">
              {cargando ? <Loader2 size={16} className="girando" /> : terminado ? <Check size={16} /> : null}
              {cargando ? `Paso ${Math.min(listos + 1, pasos.length)} de ${pasos.length}` : terminado ? "Entregado" : "Se detuvo"}
            </span>
            {cargando && segundos > 0 && <span className="segundos">{segundos} s</span>}
          </div>
          <div className="barra-progreso"><div className={`relleno ${cargando ? "vivo" : ""} ${error ? "falla" : ""}`} style={{ width: `${pct}%` }} /></div>
          {!terminado && <ol className="agentes">
            {pasos.map(({ id, nombre, hace, Icono }) => (
              <li key={id} className={estados[id] ?? "espera"}>
                <span className="agente-icono">{estados[id] === "listo" ? <Check size={18} /> : <Icono size={18} />}</span>
                <span><b>{nombre}</b><small>{estados[id] === "trabajando" && mensaje ? mensaje : hace}</small></span>
              </li>
            ))}
          </ol>}
          {!cargando && mensaje && !error && <p className="ayuda">{mensaje}</p>}
          {error && <p className="aviso error">{error}</p>}
          {!cargando && (terminado || error) && (
            <button type="button" className="secundario" onClick={reiniciar}><RotateCcw size={16} /> Otra receta</button>
          )}
        </section>
      )}

      <Resultado key={receta?.nombre ?? "vacio"} receta={receta} lista={lista} menu={menu} />
    </>
  );
}
