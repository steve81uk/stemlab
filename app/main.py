from __future__ import annotations

import os
import shutil
import subprocess
import uuid
from pathlib import Path

import numpy as np
import soundfile as sf
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("STEMLAB_DATA", BASE_DIR.parent / "data")).resolve()
UPLOAD_DIR = DATA_DIR / "uploads"
OUTPUT_DIR = DATA_DIR / "outputs"
STATIC_DIR = BASE_DIR / "static"
MAX_UPLOAD_MB = int(os.getenv("STEMLAB_MAX_UPLOAD_MB", "150"))
ALLOWED = {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac"}
MODEL = "htdemucs_6s"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="StemLab", version="0.1.0")


def analyse(path: Path) -> dict:
    import librosa

    duration = round(float(sf.info(str(path)).duration), 2)
    try:
        y, sr = librosa.load(path, sr=22050, mono=True, duration=120)
        tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
        bpm = round(float(np.atleast_1d(tempo)[0]), 1)
        chroma = librosa.feature.chroma_cqt(y=y, sr=sr)
        notes = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
        key = notes[int(np.argmax(chroma.mean(axis=1)))]
    except Exception:
        bpm, key = 0.0, "Unknown"
    return {"bpm": bpm, "key": key, "duration": duration}


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "model": MODEL}


@app.post("/api/separate")
async def separate(file: UploadFile = File(...)) -> dict:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED:
        raise HTTPException(400, f"Unsupported format: {suffix or 'unknown'}")

    job_id = uuid.uuid4().hex
    source = UPLOAD_DIR / f"{job_id}{suffix}"
    total = 0

    try:
        with source.open("wb") as out:
            while chunk := await file.read(1024 * 1024):
                total += len(chunk)
                if total > MAX_UPLOAD_MB * 1024 * 1024:
                    raise HTTPException(413, f"File exceeds {MAX_UPLOAD_MB} MB")
                out.write(chunk)
    except HTTPException:
        source.unlink(missing_ok=True)
        raise

    output_root = OUTPUT_DIR / job_id
    output_root.mkdir(parents=True, exist_ok=True)
    cmd = ["demucs", "-n", MODEL, "--out", str(output_root), str(source)]
    proc = subprocess.run(cmd, capture_output=True, text=True)

    if proc.returncode != 0:
        shutil.rmtree(output_root, ignore_errors=True)
        source.unlink(missing_ok=True)
        raise HTTPException(500, f"Demucs failed: {proc.stderr[-1500:]}")

    track_dir = output_root / MODEL / source.stem
    if not track_dir.exists():
        matches = list(output_root.rglob("vocals.wav"))
        if not matches:
            raise HTTPException(500, "Separation finished but no stems were found")
        track_dir = matches[0].parent

    stems = []
    for wav in sorted(track_dir.glob("*.wav")):
        rel = wav.relative_to(DATA_DIR).as_posix()
        stems.append({"name": wav.stem.title(), "url": f"/media/{rel}"})

    info = analyse(source)
    return {
        "id": job_id,
        "title": Path(file.filename or "Untitled").stem,
        "bpm": info["bpm"],
        "key": info["key"],
        "duration": info["duration"],
        "stems": stems,
    }


app.mount("/media", StaticFiles(directory=DATA_DIR), name="media")
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
