# Recetas-video

Pega el link de un video de cocina (YouTube/TikTok) y un equipo de agentes con Claude te entrega la receta escrita, la lista del súper con precios y el menú de la semana. Proyecto para la Deskathon UNIAT 2026, temática "Agentes para todos".

<p align="center">
  <img src="docs/capturas/1-inicio.png" width="200">
  <img src="docs/capturas/2-agentes-trabajando.png" width="200">
  <img src="docs/capturas/4-lista-super.png" width="200">
  <img src="docs/capturas/5-menu-semana.png" width="200">
</p>

## Agentes

| Agente | Qué hace | Herramientas |
|---|---|---|
| Extractor | Descarga el video, toma subtítulos o transcribe con Whisper y saca fotogramas | yt-dlp, ffmpeg, faster-whisper |
| Chef | Escribe la receta con cantidades, viendo transcripción + imágenes | Claude (visión, salida JSON) |
| Comprador | Arma la lista del súper y busca precios reales en Guadalajara | Claude + búsqueda web |
| Planificador | Menú de 7 días que reaprovecha los ingredientes | Claude |
| Orquestador | Corre a los agentes en orden y transmite el progreso a la pantalla | FastAPI streaming |

## Panel de Deska

La carpeta `deska-panel/` es la misma app como panel de comunidad de Deska, con acciones para que Dex y las tareas cocinen videos y consulten la lista. Ver `deska-panel/README.md`.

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

## Funciones

- Pegar link de YouTube o TikTok, o **subir el video** si la descarga falla.
- Decir qué ya tienes en casa para que no aparezca en la lista.
- Lista del súper con casillas, total pendiente y botón para mandarla por WhatsApp.
- Cada resultado se guarda en `api/guardadas/`: el mismo video no se paga dos veces y sirve de respaldo para la demo (aparece en "Recetas ya cocinadas").

## Pruebas

```bash
cd api && pytest -q
```

## Despliegue

**Opción A: todo en Vercel (un solo proyecto)**
1. [vercel.com/new](https://vercel.com/new) → importa `Recetas-video` con **Root Directory en la raíz del repo**. Vercel lee `vercel.json` y crea dos servicios: `web` (Next.js) en `/` y `api` (contenedor con el `Dockerfile`, ffmpeg y Whisper) en `/api`.
2. Variables de entorno del proyecto: `ANTHROPIC_API_KEY` y `MODELO=claude-opus-5-5`. **No** pongas `NEXT_PUBLIC_API_URL`: la web llama a `/api` del mismo dominio.
3. Límites del plan Hobby: 5 min por receta y videos subidos de hasta 4.5 MB (para videos más pesados, usa el link).
4. Revisa `https://<tu-app>.vercel.app/api/salud`.

**Opción B: API en Render + web en Vercel** (pasos abajo)

**API en Render**
1. New → Blueprint → elige `Recetas-video`. Render lee `render.yaml` (Docker con ffmpeg y Whisper) y te pide la `ANTHROPIC_API_KEY`.
2. Cuando termine, revisa `https://recetas-video-api.onrender.com/salud` (o el dominio que te asigne).
3. El plan gratis se duerme tras 15 min sin uso y tarda ~1 min en despertar: abre `/salud` un par de minutos antes de la demo. Si Whisper se queda sin memoria (512 MB), sube a Starter.

**Web en Vercel**
1. Add New → Project → `Recetas-video`, **Root Directory** = `web`.
2. Variable `NEXT_PUBLIC_API_URL=https://recetas-video-api.onrender.com`.
3. Deploy. Para meterla en un panel o iframe usa `https://<tu-app>.vercel.app/?embed=1`.

**Antes de la demo:** procesa 3 videos en local (`uvicorn` en tu compu) y haz commit de `api/guardadas/`. Render borra el disco en cada deploy, así que el respaldo debe ir en el repo.
