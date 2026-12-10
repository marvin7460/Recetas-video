import "./globals.css";

export const metadata = { title: "Recetas-video", description: "De video de cocina a receta y lista del súper" };
export const viewport = { width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es">
      <body>{children}</body>
    </html>
  );
}
