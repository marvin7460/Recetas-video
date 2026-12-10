# Recetas-video

Pega el link de un video de cocina (YouTube/TikTok) y un equipo de agentes con Claude te entrega la receta escrita, la lista del súper con precios y el menú de la semana. Proyecto para la Deskathon UNIAT 2026, temática "Agentes para todos".

## Agentes

| Agente | Qué hace | Herramientas |
|---|---|---|
| Extractor | Descarga el video, toma subtítulos o transcribe con Whisper y saca fotogramas | yt-dlp, ffmpeg, faster-whisper |
| Chef | Escribe la receta con cantidades, viendo transcripción + imágenes | Claude (visión, salida JSON) |
| Comprador | Arma la lista del súper y busca precios reales en Guadalajara | Claude + búsqueda web |
| Planificador | Menú de 7 días que reaprovecha los ingredientes | Claude |
| Orquestador | Corre a los agentes en orden y transmite el progreso a la pantalla | FastAPI streaming |

## Correr en local

```bash
# Backend (necesita ffmpeg instalado)
cd api && cp .env.example .env   # pon tu ANTHROPIC_API_KEY
pip install -r requirements.txt
uvicorn main:app --reload

# Frontend
cd web && cp .env.example .env.local
npm install && npm run dev        # http://localhost:3000
```

## Despliegue

- `api/` en Railway con el `Dockerfile` (incluye ffmpeg).
- `web/` en Vercel, con `NEXT_PUBLIC_API_URL` apuntando a Railway.
