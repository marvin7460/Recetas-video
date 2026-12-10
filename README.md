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

**API en Railway**
1. New Project → Deploy from GitHub repo → `Recetas-video`.
2. En Settings, pon **Root Directory** = `api` (usa `api/railway.json` y el `Dockerfile` con ffmpeg y Whisper).
3. Variables: `ANTHROPIC_API_KEY`, `MODELO=claude-opus-5-5`.
4. Settings → Networking → Generate Domain. Revisa `https://<dominio>/salud`.

**API en Render (alternativa a Railway)**
1. New → Blueprint → `Recetas-video`. Render lee `render.yaml` y te pide la `ANTHROPIC_API_KEY`.
2. El plan gratis se duerme tras 15 min sin uso y tarda ~1 min en despertar: abre `https://<servicio>.onrender.com/salud` un par de minutos antes de la demo.
3. Usa ese dominio en `NEXT_PUBLIC_API_URL` y en el panel de Deska.

**Web en Vercel**
1. Add New → Project → `Recetas-video`, **Root Directory** = `web`.
2. Variable `NEXT_PUBLIC_API_URL=https://<dominio-de-railway>`.
3. Deploy. Para meterla en un panel o iframe usa `https://<tu-app>.vercel.app/?embed=1`.

**Antes de la demo:** procesa 3 videos con la app ya desplegada y haz commit de `api/guardadas/` para que queden como respaldo.
