"""Agente Extractor: baja el video, saca transcripción y frames clave."""
import base64
import glob
import os
import subprocess
import tempfile

import yt_dlp

WHISPER_MODELO = os.getenv("WHISPER_MODELO", "base")
_whisper = None


def _transcribir(ruta_audio: str) -> str:
    global _whisper
    if _whisper is None:
        from faster_whisper import WhisperModel
        _whisper = WhisperModel(WHISPER_MODELO, device="cpu", compute_type="int8")
    segmentos, _ = _whisper.transcribe(ruta_audio, language="es")
    return " ".join(s.text.strip() for s in segmentos)


def extraer(url: str, max_frames: int = 6) -> dict:
    carpeta = tempfile.mkdtemp(prefix="receta_")
    opciones = {
        "outtmpl": os.path.join(carpeta, "video.%(ext)s"),
        "format": "mp4[height<=480]/best[height<=480]/best",
        "quiet": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": ["es", "es-419", "en"],
        "subtitlesformat": "vtt",
    }
    with yt_dlp.YoutubeDL(opciones) as ydl:
        info = ydl.extract_info(url, download=True)
    video = glob.glob(os.path.join(carpeta, "video.mp4")) or glob.glob(os.path.join(carpeta, "video.*"))
    video = [v for v in video if not v.endswith(".vtt")][0]

    # 1) Subtítulos si existen (gratis); 2) si no, Whisper local.
    subs = glob.glob(os.path.join(carpeta, "*.vtt"))
    if subs:
        lineas = open(subs[0], encoding="utf-8").read().splitlines()
        transcripcion = " ".join(l for l in lineas if l and "-->" not in l and not l.startswith(("WEBVTT", "Kind:", "Language:")))
    else:
        audio = os.path.join(carpeta, "audio.wav")
        subprocess.run(["ffmpeg", "-y", "-i", video, "-ac", "1", "-ar", "16000", audio], check=True, capture_output=True)
        transcripcion = _transcribir(audio)

    # Frames repartidos a lo largo del video (para ingredientes que no se dicen).
    duracion = float(info.get("duration") or 60)
    frames = []
    for i in range(max_frames):
        t = duracion * (i + 0.5) / max_frames
        salida = os.path.join(carpeta, f"f{i}.jpg")
        subprocess.run(["ffmpeg", "-y", "-ss", f"{t:.1f}", "-i", video, "-frames:v", "1", "-vf", "scale=512:-1", salida],
                       check=True, capture_output=True)
        with open(salida, "rb") as f:
            frames.append(base64.b64encode(f.read()).decode())

    return {
        "titulo": info.get("title", ""),
        "descripcion": (info.get("description") or "")[:3000],
        "transcripcion": transcripcion[:20000],
        "frames": frames,
    }
