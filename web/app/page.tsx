"use client";
import { useEffect, useState } from "react";
import { ChefHat, BookOpen, UserRound, ShieldCheck, LogOut, Download } from "lucide-react";
import { api, sesion, Usuario } from "../lib/api";
import { ClaveDeska } from "../components/ClaveDeska";
import { Acceso } from "../components/Acceso";
import { Admin } from "../components/Admin";
import { Cocinar } from "../components/Cocinar";
import { Marca } from "../components/Logo";
import { MisRecetas } from "../components/MisRecetas";

type Vista = "cocinar" | "recetas" | "cuenta" | "admin";

export default function App() {
  const [usuario, setUsuario] = useState<Usuario | null>(null);
  const [revisando, setRevisando] = useState(true);
  const [vista, setVista] = useState<Vista>("cocinar");
  const [version, setVersion] = useState(0); // refresca "Mis recetas" al terminar una
  const [instalar, setInstalar] = useState<any>(null);

  useEffect(() => {
    if (!sesion.token()) { setRevisando(false); return; }
    api<Usuario>("/auth/yo").then(setUsuario).catch(() => sesion.cerrar()).finally(() => setRevisando(false));
  }, []);

  useEffect(() => {
    if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
    const guardar = (e: Event) => { e.preventDefault(); setInstalar(e); };
    window.addEventListener("beforeinstallprompt", guardar);
    return () => window.removeEventListener("beforeinstallprompt", guardar);
  }, []);

  if (revisando) return <main className="centro"><Marca /></main>;
  if (!usuario) return <main><Acceso alEntrar={setUsuario} /></main>;

  const pestanas: { id: Vista; nombre: string; Icono: typeof ChefHat }[] = [
    { id: "cocinar", nombre: "Cocinar", Icono: ChefHat },
    { id: "recetas", nombre: "Mis recetas", Icono: BookOpen },
    ...(usuario.admin ? [{ id: "admin" as Vista, nombre: "Admin", Icono: ShieldCheck }] : []),
    { id: "cuenta", nombre: "Cuenta", Icono: UserRound },
  ];

  return (
    <>
      <header className="barra-superior">
        <Marca />
        {instalar && (
          <button type="button" className="secundario chico" onClick={() => { instalar.prompt(); setInstalar(null); }}>
            <Download size={16} /> Instalar
          </button>
        )}
      </header>
      <main>
        {/* Cocinar se queda montado para no perder el progreso al cambiar de pestaña */}
        <div hidden={vista !== "cocinar"}><Cocinar alTerminar={() => setVersion((v) => v + 1)} /></div>
        {vista === "recetas" && <MisRecetas version={version} />}
        {vista === "admin" && usuario.admin && <Admin />}
        {vista === "cuenta" && (
          <section>
            <h2 className="titulo-seccion">Cuenta</h2>
            <div className="tarjeta">
              <p><b>{usuario.nombre}</b><br /><span className="ayuda">{usuario.email}</span></p>
              <button type="button" className="secundario" onClick={() => { sesion.cerrar(); setUsuario(null); }}>
                <LogOut size={16} /> Cerrar sesión
              </button>
            </div>
            <ClaveDeska />
            <p className="ayuda centro-texto">Mandado · hecho con agentes de IA (Claude) para la Deskathon UNIAT 2026</p>
          </section>
        )}
      </main>
      <nav className="navegacion">
        {pestanas.map(({ id, nombre, Icono }) => (
          <button key={id} type="button" className={vista === id ? "activo" : ""} onClick={() => setVista(id)} aria-current={vista === id}>
            <Icono size={22} /><span>{nombre}</span>
          </button>
        ))}
      </nav>
    </>
  );
}
