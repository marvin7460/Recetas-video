// En Vercel con la API en Render, define NEXT_PUBLIC_API_URL (tipo Config, no Secret).
export const API = process.env.NEXT_PUBLIC_API_URL ?? "/api";
export const MAX_SUBIDA_MB = 4; // solo aplica si la API vive en Vercel

export type Ingrediente = { nombre: string; cantidad: number; unidad: string; inferido: boolean };
export type Receta = { nombre: string; porciones: number; tiempo_minutos: number; ingredientes: Ingrediente[]; pasos: string[]; notas: string };
export type Articulo = { producto: string; presentacion: string; precio_mxn: number; tienda: string; fuente: string };
export type Lista = { articulos: Articulo[]; total_mxn: number; consejo_ahorro: string };
export type Menu = { dias: { dia: string; comida: string; reusa: string[] }[]; ingredientes_extra: string[] };
export type Resultado = { receta: Receta | null; lista: Lista | null; menu: Menu | null; costo_usd?: number; desde_cache?: boolean };
export type Usuario = { id: number; email: string; nombre: string; admin: boolean };
export type Evento = { agente: string; estado?: string; receta?: Receta; lista?: Lista; menu?: Menu; resultado?: any; mensaje?: string };
export type ResumenReceta = { id: number; url: string | null; nombre: string; creado: string; total_mxn: number | null; tiempo_minutos: number | null };

const CLAVE = "mandado.sesion";

export const sesion = {
  token: () => (typeof window === "undefined" ? null : localStorage.getItem(CLAVE)),
  guardar: (t: string) => localStorage.setItem(CLAVE, t),
  cerrar: () => localStorage.removeItem(CLAVE),
};

export class ErrorApi extends Error {
  constructor(public estado: number, mensaje: string) { super(mensaje); }
}

export async function api<T = any>(ruta: string, opciones: RequestInit = {}): Promise<T> {
  const cabeceras: Record<string, string> = { ...(opciones.headers as Record<string, string>) };
  const t = sesion.token();
  if (t) cabeceras.Authorization = `Bearer ${t}`;
  if (opciones.body && !(opciones.body instanceof FormData)) cabeceras["Content-Type"] = "application/json";
  let r: Response;
  try {
    r = await fetch(`${API}${ruta}`, { ...opciones, headers: cabeceras });
  } catch {
    throw new ErrorApi(0, "No pudimos conectar con el servidor. Si es la primera vez del día, espera un minuto a que despierte y vuelve a intentar");
  }
  if (!r.ok) {
    const d = await r.json().catch(() => null);
    throw new ErrorApi(r.status, d?.detail ?? `El servidor respondió ${r.status}`);
  }
  return r.json();
}

export function compartirLista(nombre: string, lista: Lista) {
  const texto = `Lista para ${nombre}\n` +
    lista.articulos.map((a) => `• ${a.producto} (${a.presentacion}) $${a.precio_mxn}`).join("\n") +
    `\nTotal aprox: $${lista.total_mxn.toFixed(0)} MXN`;
  window.open(`https://wa.me/?text=${encodeURIComponent(texto)}`, "_blank");
}
