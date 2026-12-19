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
from pydantic import BaseModel, Field

from app.mutation import new_seed, render_variation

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

app = FastAPI(title="StemLab", version="0.2.0")


class MutationRequest(BaseModel):
    job_id: str
    count: int = Field(default=4, ge=1, le=8)
    grid_beats: int = Field(default=2, ge=1, le=8)
    strength: int = Field(default=45, ge=0, le=100)
    seed: int | None = None
    locked: list[str] = Field(default_factory=list)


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
        if total == 0:
            raise HTTPException(400, "Empty upload")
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


@app.post("/api/mutate")
def mutate(request: MutationRequest) -> dict:
    job_dir = OUTPUT_DIR / request.job_id
    if not job_dir.exists():
        raise HTTPException(404, "Project not found")

    vocals = sorted(job_dir.rglob("vocals.wav"))
    if not vocals:
        raise HTTPException(404, "No separated stems found for this project")
    track_dir = vocals[0].parent
    stems = sorted((path.stem.lower(), path) for path in track_dir.glob("*.wav"))
    if not stems:
        raise HTTPException(404, "No WAV stems found")

    first = sf.info(str(stems[0][1]))
    total_frames = int(first.frames)
    samplerate = int(first.samplerate)
    bpm = 120.0
    uploads = sorted(UPLOAD_DIR.glob(f"{request.job_id}.*"))
    if uploads:
        bpm = float(analyse(uploads[0])["bpm"] or 120.0)

    base_seed = request.seed if request.seed is not None else new_seed()
    locked = {name.lower() for name in request.locked}
    variation_dir = job_dir / "variations"
    variations = []

    for index in range(request.count):
        seed = (base_seed + index) & 0xFFFFFFFF
        variation_id = f"{seed:08x}"
        target = variation_dir / f"{variation_id}.wav"
        recipe = render_variation(
            stems=stems,
            bpm=bpm,
            total_frames=total_frames,
            samplerate=samplerate,
            grid_beats=request.grid_beats,
            strength=request.strength,
            seed=seed,
            locked=locked,
            output=target,
        )
        rel = target.relative_to(DATA_DIR).as_posix()
        variations.append(
            {
                "id": variation_id,
                "seed": seed,
                "url": f"/media/{rel}",
                "duration": recipe["duration"],
                "recipe": recipe,
            }
        )

    return {
        "job_id": request.job_id,
        "bpm": round(float(bpm), 1),
        "grid_beats": request.grid_beats,
        "strength": request.strength,
        "locked": sorted(locked),
        "variations": variations,
    }


app.mount("/media", StaticFiles(directory=DATA_DIR), name="media")
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
