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

## Roadmap

- Project library and saved mixes.
- Stem export with gain settings.
- Beat grid and synced region editing.
- Spectrogram view.
- Drag-in second track and crossfade.
- Optional GPU container.

## Licence

MIT. See [LICENSE](LICENSE).
