import "./globals.css";
import type { Metadata, Viewport } from "next";

export const metadata: Metadata = {
  title: "Mandado · Del video a tu cocina",
  description: "Pega el link de un video de cocina y obtén la receta, la lista del súper con precios y el menú de la semana.",
  applicationName: "Mandado",
  appleWebApp: { capable: true, title: "Mandado", statusBarStyle: "default" },
  icons: { icon: "/icon-192.png", apple: "/apple-icon.png" },
};

export const viewport: Viewport = {
  width: "device-width", initialScale: 1, viewportFit: "cover", themeColor: "#f7f5f2",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es">
      <body>{children}</body>
    </html>
  );
}
