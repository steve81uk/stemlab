# StemLab

A local-first visual stem separation and music analysis studio. Drop in a track, split it into six stems with Demucs, and inspect tempo, key and length with Librosa. The browser deck gives you mute, solo, level and loop controls.

![status](https://img.shields.io/badge/status-MVP-c8ff3d)

## Run it

You only need Docker.

```bash
git clone https://github.com/steve81uk/stemlab.git
cd stemlab
docker compose up --build
```

Open [http://localhost:8000](http://localhost:8000).

The first run downloads the Demucs model and installs PyTorch, so give it a few minutes. Files stay on your machine in `./data`.

## What it does

- Separates vocals, drums, bass, guitar, piano and other with `htdemucs_6s`.
- Detects estimated BPM and key using Librosa.
- Draws an interactive waveform for every stem.
- Provides mute, solo and per-stem volume.
- Loops any section using start and end times.
- Keeps uploads and rendered stems local.

## Requirements

- Docker Desktop, or Python 3.11 with FFmpeg for a manual install.
- A modern browser.
- CPU works, but separation is much faster with an NVIDIA GPU.

## Manual development

```bash
python -m venv .venv
source .venv/bin/activate
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
uvicorn app.main:app --reload
```

FFmpeg and libsndfile must be installed on your system.

## Mutation Deck API

After separating a track, create deterministic alternate arrangements from its stems:

```bash
curl -X POST http://localhost:8000/api/mutate \
  -H "Content-Type: application/json" \
  -d '{
    "job_id": "YOUR_JOB_ID",
    "count": 4,
    "grid_beats": 2,
    "strength": 45,
    "locked": ["vocals"]
  }'
```

- `count`: number of variations, 1–8.
- `grid_beats`: slice length in beats, 1–8.
- `strength`: how aggressively slices are reordered and processed, 0–100.
- `locked`: stem names to leave untouched.
- `seed`: optional integer. Reuse it to reproduce the same variations.

Each result includes a WAV URL and a recipe containing the exact segment order and seed. A strength of `0` produces an unchanged render.

## Roadmap

- Mutation Deck browser UI with variation contact sheet.
- Effect cards: reverse, stutter, gate, filter and drive.
- Project library and saved mixes.
- Stem export with gain settings.
- Beat grid and synced region editing.
- Spectrogram view.
- Drag-in second track and crossfade.
- Optional GPU container.

## Licence

MIT. See [LICENSE](LICENSE).
