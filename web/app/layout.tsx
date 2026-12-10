export const metadata = { title: "Recetas-video", description: "De video de cocina a receta y lista del súper" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es">
      <body style={{ fontFamily: "system-ui, sans-serif", maxWidth: 760, margin: "0 auto", padding: 24, background: "#fffaf3", color: "#2b2118" }}>
        {children}
      </body>
    </html>
  );
}
