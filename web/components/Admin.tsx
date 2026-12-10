"use client";
import { useEffect, useState } from "react";
import { Save } from "lucide-react";
import { api } from "../lib/api";

type Resumen = {
  usuarios: number; recetas: number; costo_total_usd: number; recetas_hoy: number; costo_hoy_usd: number;
  recientes: { id: number; nombre: string; costo_usd: number; creado: string; email: string }[];
  ajustes: Record<string, string>; modelos: Record<string, string>; esfuerzos: string[];
};

const NOMBRE_ESFUERZO: Record<string, string> = {
  auto: "Automático (cada agente el suyo)", low: "Bajo · más rápido y barato", medium: "Medio", high: "Alto · más cuidadoso",
};

export function Admin() {
  const [r, setR] = useState<Resumen | null>(null);
  const [modelo, setModelo] = useState("");
  const [esfuerzo, setEsfuerzo] = useState("auto");
  const [limite, setLimite] = useState(5);
  const [registro, setRegistro] = useState(true);
  const [aviso, setAviso] = useState("");

  async function cargar() {
    const d = await api<Resumen>("/admin/resumen");
    setR(d);
    setModelo(d.ajustes.modelo); setEsfuerzo(d.ajustes.esfuerzo);
    setLimite(Number(d.ajustes.limite_diario)); setRegistro(d.ajustes.registro_abierto === "1");
  }
  useEffect(() => { cargar().catch((e) => setAviso(e.message)); }, []);

  async function guardar() {
    setAviso("");
    try {
      await api("/admin/ajustes", { method: "PUT", body: JSON.stringify({ modelo, esfuerzo, limite_diario: limite, registro_abierto: registro }) });
      setAviso("Guardado. Las recetas nuevas ya usan estos ajustes; no hace falta reiniciar.");
      cargar();
    } catch (e: any) { setAviso(e.message); }
  }

  if (!r) return <p className="ayuda">{aviso || "Cargando…"}</p>;
  return (
    <section>
      <h2 className="titulo-seccion">Administración</h2>
      <div className="metricas">
        <div><small>Usuarios</small><b>{r.usuarios}</b></div>
        <div><small>Recetas</small><b>{r.recetas}</b></div>
        <div><small>Hoy</small><b>{r.recetas_hoy}</b></div>
        <div><small>Gasto IA</small><b>${r.costo_total_usd.toFixed(2)}</b></div>
      </div>

      <div className="tarjeta formulario">
        <h3>Inteligencia del modelo</h3>
        <label className="campo">Modelo
          <select value={modelo} onChange={(e) => setModelo(e.target.value)}>
            {Object.entries(r.modelos).map(([id, nombre]) => <option key={id} value={id}>{nombre}</option>)}
          </select>
        </label>
        <label className="campo">Esfuerzo
          <select value={esfuerzo} onChange={(e) => setEsfuerzo(e.target.value)}>
            {r.esfuerzos.map((e) => <option key={e} value={e}>{NOMBRE_ESFUERZO[e] ?? e}</option>)}
          </select>
        </label>
        <label className="campo">Recetas nuevas por usuario al día
          <input type="number" min={0} max={100} value={limite} onChange={(e) => setLimite(Number(e.target.value))} />
        </label>
        <label className="interruptor">
          <input type="checkbox" checked={registro} onChange={(e) => setRegistro(e.target.checked)} />
          <span>Permitir cuentas nuevas</span>
        </label>
        {aviso && <p className="ayuda">{aviso}</p>}
        <button type="button" className="primario" onClick={guardar}><Save size={16} /> Guardar ajustes</button>
      </div>

      <h3 style={{ marginTop: 24 }}>Actividad reciente</h3>
      <ul className="tabla">
        {r.recientes.map((x) => (
          <li key={x.id}><span><b>{x.nombre}</b><small>{x.email}</small></span><span>${x.costo_usd.toFixed(2)}</span></li>
        ))}
        {r.recientes.length === 0 && <li><span className="ayuda">Todavía no hay recetas.</span></li>}
      </ul>
    </section>
  );
}
