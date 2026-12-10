import subprocess

from agentes import extractor


def test_leer_vtt_quita_repetidos_y_marcas(tmp_path):
    vtt = tmp_path / "s.vtt"
    vtt.write_text("WEBVTT\nKind: captions\n\n00:00.000 --> 00:02.000\nhola <00:00.5>mundo\n\n"
                   "00:02.000 --> 00:04.000\nhola mundo\nagrega el ajo\n", encoding="utf-8")
    assert extractor._leer_vtt(str(vtt)) == "hola mundo agrega el ajo"


def test_extraer_archivo_local_saca_frames(tmp_path, monkeypatch):
    video = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=duration=6:size=640x360:rate=10",
                    "-f", "lavfi", "-i", "sine=duration=6", "-shortest", str(video)], check=True, capture_output=True)
    monkeypatch.setattr(extractor, "_transcribir", lambda ruta: "pica la cebolla y fríela")
    r = extractor.extraer(archivo=str(video), max_frames=3)
    assert r["transcripcion"] == "pica la cebolla y fríela"
    assert len(r["frames"]) == 3 and all(len(f) > 1000 for f in r["frames"])
    assert video.exists()  # no borra el archivo del usuario


def test_whisper_puede_leer_audio(tmp_path):
    """faster-whisper debe poder decodificar el audio con la versión de PyAV instalada."""
    import subprocess
    from faster_whisper.audio import decode_audio

    video = tmp_path / "t.mp4"
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=2",
         "-f", "lavfi", "-i", "color=c=red:s=64x64:d=2", "-shortest", str(video)],
        check=True,
    )
    audio = decode_audio(str(video))
    assert len(audio) > 16000
