"use client";
import { useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, Clock, Trash2 } from "lucide-react";
import { api, Resultado as TResultado, ResumenReceta } from "../lib/api";
import { Resultado } from "./Resultado";

const fecha = (s: string) => new Date(s.replace(" ", "T") + "Z").toLocaleDateString("es-MX", { day: "numeric", month: "short" });

export function MisRecetas({ version }: { version: number }) {
  const [recetas, setRecetas] = useState<ResumenReceta[] | null>(null);
  const [abierta, setAbierta] = useState<(TResultado & { id: number }) | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<ResumenReceta[]>("/mis-recetas").then(setRecetas).catch((e) => setError(e.message));
  }, [version]);

  async function abrir(id: number) {
    try { setAbierta(await api(`/mis-recetas/${id}`)); } catch (e: any) { setError(e.message); }
  }

  async function borrar(id: number) {
    await api(`/mis-recetas/${id}`, { method: "DELETE" });
    setAbierta(null);
    setRecetas((r) => (r ?? []).filter((x) => x.id !== id));
  }

  if (abierta)
    return (
      <>
        <div className="fila-acciones">
          <button type="button" className="secundario" onClick={() => setAbierta(null)}><ChevronLeft size={16} /> Mis recetas</button>
          <button type="button" className="secundario peligro" onClick={() => borrar(abierta.id)}><Trash2 size={16} /> Borrar</button>
        </div>
        <Resultado receta={abierta.receta} lista={abierta.lista} menu={abierta.menu} />
      </>
    );

  return (
    <section>
      <h2 className="titulo-seccion">Mis recetas</h2>
      {error && <p className="aviso error">{error}</p>}
      {recetas === null && !error && <p className="ayuda">Cargando…</p>}
      {recetas?.length === 0 && <div className="tarjeta vacio">Aún no tienes recetas. Pega el link de un video en Cocinar.</div>}
      <ul className="lista-recetas">
        {recetas?.map((r) => (
          <li key={r.id}>
            <button type="button" onClick={() => abrir(r.id)}>
              <span>
                <b>{r.nombre}</b>
                <small>
                  {fecha(r.creado)}
                  {r.tiempo_minutos ? <> · <Clock size={12} /> {r.tiempo_minutos} min</> : null}
                  {r.total_mxn ? ` · $${r.total_mxn.toFixed(0)} de súper` : ""}
                </small>
              </span>
              <ChevronRight size={18} />
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
