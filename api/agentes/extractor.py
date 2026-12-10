"""Agente Extractor: baja el video, saca transcripción y frames clave."""
import base64
import glob
import os
import re
import shutil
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


def _descargar(url: str, carpeta: str) -> tuple[str, dict]:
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
    videos = [v for v in glob.glob(os.path.join(carpeta, "video.*")) if not v.endswith(".vtt")]
    return videos[0], info


def _leer_vtt(ruta: str) -> str:
    vistas, salida = set(), []
    for l in open(ruta, encoding="utf-8").read().splitlines():
        l = re.sub(r"<[^>]+>", "", l).strip()  # quita marcas de tiempo por palabra
        if not l or "-->" in l or l.startswith(("WEBVTT", "Kind:", "Language:")) or l in vistas:
            continue
        vistas.add(l)  # los subtítulos automáticos repiten cada línea
        salida.append(l)
    return " ".join(salida)


def _duracion(video: str) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 60.0


def _frames(video: str, carpeta: str, duracion: float, n: int) -> list[str]:
    frames = []
    for i in range(n):
        t = duracion * (i + 0.5) / n
        salida = os.path.join(carpeta, f"f{i}.jpg")
        subprocess.run(["ffmpeg", "-y", "-ss", f"{t:.1f}", "-i", video, "-frames:v", "1", "-vf", "scale=512:-2", salida],
                       check=True, capture_output=True)
        with open(salida, "rb") as f:
            frames.append(base64.b64encode(f.read()).decode())
    return frames


def extraer(url: str | None = None, archivo: str | None = None, max_frames: int = 6) -> dict:
    """Recibe un link (YouTube/TikTok) o la ruta de un video subido por el usuario."""
    carpeta = tempfile.mkdtemp(prefix="receta_")
    try:
        if url:
            video, info = _descargar(url, carpeta)
        else:
            video, info = archivo, {"title": os.path.basename(archivo or "video")}

        subs = glob.glob(os.path.join(carpeta, "*.vtt"))
        transcripcion = _leer_vtt(subs[0]) if subs else ""
        if len(transcripcion) < 50:  # sin subtítulos útiles: Whisper local
            audio = os.path.join(carpeta, "audio.wav")
            r = subprocess.run(["ffmpeg", "-y", "-i", video, "-vn", "-ac", "1", "-ar", "16000", audio], capture_output=True)
            transcripcion = _transcribir(audio) if r.returncode == 0 else ""

        duracion = float(info.get("duration") or _duracion(video))
        return {
            "titulo": info.get("title", ""),
            "descripcion": (info.get("description") or "")[:3000],
            "transcripcion": transcripcion[:20000],
            "frames": _frames(video, carpeta, duracion, max_frames),
        }
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)
