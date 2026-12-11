import type { MetadataRoute } from "next";

// Hace que el sitio se pueda instalar en el celular como app (PWA).
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Mandado · Del video a tu cocina",
    short_name: "Mandado",
    description: "Receta, lista del súper con precios y menú de la semana a partir de un video de cocina.",
    start_url: "/",
    display: "standalone",
    background_color: "#f7f5f2",
    theme_color: "#f7f5f2",
    lang: "es-MX",
    icons: [
      { src: "/icon-192.png", sizes: "192x192", type: "image/png" },
      { src: "/icon-512.png", sizes: "512x512", type: "image/png" },
      { src: "/icon-maskable.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
