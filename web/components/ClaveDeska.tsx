"use client";
import { useState } from "react";
import { KeyRound, Copy, Check } from "lucide-react";
import { sesion } from "../lib/api";

/** Clave para que el agente de Deska use Mandado con esta cuenta (se pega una vez en el panel). */
export function ClaveDeska() {
  const [copiada, setCopiada] = useState(false);
  const copiar = async () => {
    const t = sesion.token();
    if (!t) return;
    await navigator.clipboard.writeText(t);
    setCopiada(true);
    setTimeout(() => setCopiada(false), 2500);
  };
  return (
    <div className="tarjeta">
      <p><b><KeyRound size={16} style={{ verticalAlign: "-2px" }} /> Conectar con Deska</b></p>
      <p className="ayuda">
        Pega esta clave en el panel de Mandado en Deska. Así tu agente puede sacar recetas con tu cuenta y
        aparecen aquí, en Mis recetas. Vale 30 días; no la compartas.
      </p>
      <button type="button" className="secundario" onClick={copiar}>
        {copiada ? <><Check size={16} /> Copiada</> : <><Copy size={16} /> Copiar clave para Deska</>}
      </button>
    </div>
  );
}
