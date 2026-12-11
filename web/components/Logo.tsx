// Ícono de Mandado: una bolsa del súper con el botón de "play" de un video.
export function Logo({ tam = 32 }: { tam?: number }) {
  return (
    <svg width={tam} height={tam} viewBox="0 0 64 64" aria-hidden="true">
      <rect width="64" height="64" rx="16" fill="#B4441B" />
      <path d="M20 24h24l-2.2 24.2A3 3 0 0 1 38.8 51H25.2a3 3 0 0 1-3-2.8L20 24Z" fill="#FFF8F1" />
      <path d="M26 24v-3a6 6 0 0 1 12 0v3" fill="none" stroke="#FFF8F1" strokeWidth="3.2" strokeLinecap="round" />
      <path d="M27.5 30.5v14l11.5-7-11.5-7Z" fill="#B4441B" />
    </svg>
  );
}

export function Marca() {
  return (
    <div className="marca">
      <Logo tam={30} />
      <span>Mandado</span>
    </div>
  );
}
