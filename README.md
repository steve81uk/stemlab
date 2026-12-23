# StemLab

A local-first visual stem separation and music analysis studio. Drop in a track, split it into six stems with Demucs, and inspect tempo, key and length with Librosa. The browser deck gives you mute, solo, level and loop controls.

![status](https://img.shields.io/badge/status-MVP-c8ff3d)

## Phone-only Quick Start with GitHub Codespaces

1. Sign in to GitHub in your phone browser and [create a StemLab codespace](https://codespaces.new/steve81uk/stemlab). Tap **Create codespace**. If the editor controls are hidden, request the desktop site and rotate your phone sideways.
2. Wait for setup to finish. The first build installs FFmpeg, libsndfile and Python dependencies, including CPU PyTorch. This can take several minutes.
3. In the editor menu, choose **Terminal → New Terminal**, enter `make dev` and leave it running.
4. Tap **Open in Browser** when prompted. Alternatively, open **Ports** beside the terminal and tap the forwarded address for **8000**. Keep the port private.
5. Choose a track from your phone. The first separation downloads the model. Audio is processed and stored in the codespace. Download any stems you want to keep before deleting it.

To check Python syntax and the health endpoint, run `make test` in a second terminal while the server is running. When finished, [stop your codespace](https://github.com/codespaces) from its **…** menu to save compute time.

## Run locally with Docker (or `make docker` from the repo)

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

## song.json: one analysis for every engine

StemLab is the front of the music-video pipeline, so it writes the one file every engine reads instead of
each engine analysing the audio again: `song.json`, schema `stemlab.song/1` ([schemas/song.schema.json](schemas/song.schema.json)).

| Field | What it holds |
|---|---|
| `tempo`, `beats`, `downbeats` | BPM from a line fitted through every beat; downbeats where low-end attack and chord changes land |
| `key` | tonic and mode (Albrecht–Shanahan profiles on the harmonic part, the bass breaks relative-key ties), with a confidence |
| `sections` | bar-aligned sections from a novelty curve over the bar self-similarity matrix; repeats share a letter; per-section energy |
| `frames.channels` | per-frame 0..1 `energy bright hue kick snare hats vocals drums bass melodic`, fast attack and slow release; `frames.estimated` lists stems that were estimated from the mix |
| `onsets`, `lyrics` | drum and mix hits in seconds; lines and words from `lyrics.json` when there is one |

```bash
python -m app.song track.wav --stems data/outputs/<job>/htdemucs_6s/track --lyrics lyrics.json --out song.json
# or, in the running app
curl -X POST localhost:8000/api/projects/<id>/song -H 'content-type: application/json' -d '{"fps": 30}'
curl localhost:8000/api/projects/<id>/song.json
```

**Song Scope** (`/song.html`) plays a track and draws its song.json live, one picture element per channel:
kick is the core, snare throws bursts, hats spark the rim, bass is the wobbling body, vocals the outer ribbon,
melodic the petals, chord colour the hue, and every beat and bar sends a ring. Lanes underneath show the whole
song with sections; click to seek, or drop your own song.json and audio on the page.

The demo it opens with is synthesised by [examples/make_demo_song.py](examples/make_demo_song.py), so its answer
is known (120 BPM, A minor, a change every 8 bars, the verse repeated), and `tests/test_song.py` checks the analysis
against that answer.

![Song Scope](docs/song-scope.jpg)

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
