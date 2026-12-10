FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Descarga el modelo de Whisper al construir, no en la primera receta de la demo.
# "tiny" cabe en los 512 MB del plan gratis de Render.
ENV WHISPER_MODELO=tiny
RUN python -c "from faster_whisper import WhisperModel; WhisperModel('tiny', device='cpu', compute_type='int8')"
COPY . .
# Vercel (contenedor) escucha en el 80 por defecto; Render pone su propio PORT.
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-80}"]
