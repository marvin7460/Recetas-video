"use client";
import { useState } from "react";
import { ArrowRight, Film, ListChecks, CalendarDays } from "lucide-react";
import { api, sesion, Usuario } from "../lib/api";
import { Logo } from "./Logo";

export function Acceso({ alEntrar }: { alEntrar: (u: Usuario) => void }) {
  const [modo, setModo] = useState<"entrar" | "registro">("registro");
  const [nombre, setNombre] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);

  async function enviar(e: React.FormEvent) {
    e.preventDefault();
    setError(""); setEnviando(true);
    try {
      const r = await api<{ token: string; usuario: Usuario }>(modo === "registro" ? "/auth/registro" : "/auth/entrar", {
        method: "POST",
        body: JSON.stringify(modo === "registro" ? { nombre, email, password } : { email, password }),
      });
      sesion.guardar(r.token);
      alEntrar(r.usuario);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="acceso">
      <header className="acceso-cabeza">
        <Logo tam={56} />
        <h1>Mandado</h1>
        <p>Pega el link de un video de cocina. Te damos la receta, la lista del súper con precios de tu ciudad y el menú de la semana.</p>
      </header>

      <ul className="beneficios">
        <li><Film size={18} /> Funciona con TikTok, YouTube, Instagram o un video tuyo</li>
        <li><ListChecks size={18} /> Lista del súper con precios reales y total estimado</li>
        <li><CalendarDays size={18} /> Menú de 7 días que aprovecha lo que sobra</li>
      </ul>

      <form className="tarjeta formulario" onSubmit={enviar}>
        <div className="segmento" role="tablist">
          <button type="button" role="tab" aria-selected={modo === "registro"} className={modo === "registro" ? "activo" : ""} onClick={() => setModo("registro")}>Crear cuenta</button>
          <button type="button" role="tab" aria-selected={modo === "entrar"} className={modo === "entrar" ? "activo" : ""} onClick={() => setModo("entrar")}>Ya tengo cuenta</button>
        </div>
        {modo === "registro" && (
          <label className="campo">Nombre
            <input value={nombre} onChange={(e) => setNombre(e.target.value)} autoComplete="name" required />
          </label>
        )}
        <label className="campo">Correo
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" required />
        </label>
        <label className="campo">Contraseña
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} minLength={6}
                 autoComplete={modo === "registro" ? "new-password" : "current-password"} required />
        </label>
        {error && <p className="aviso error">{error}</p>}
        <button className="primario" disabled={enviando}>
          {enviando ? "Un momento…" : modo === "registro" ? "Crear cuenta gratis" : "Entrar"} <ArrowRight size={18} />
        </button>
      </form>
    </div>
  );
}
