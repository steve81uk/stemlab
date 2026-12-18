# StemLab

A local-first visual stem separation and music analysis studio. Drop in a track, split it into six stems with Demucs, and inspect tempo, key and length with Librosa. The browser deck gives you mute, solo, level and loop controls.

![status](https://img.shields.io/badge/status-MVP-c8ff3d)

## Deploy to Hugging Face from your phone

Use your phone browser and switch to **Request Desktop Site** if menus are hidden. You need admin access to this GitHub repository or your own fork.

1. [Create a Hugging Face Space](https://huggingface.co/new-space). Choose **Docker → Blank**, CPU Basic and **Private** for personal audio. Copy the owner and name from the Space URL, for example `alex/stemlab`.
2. In [Hugging Face access tokens](https://huggingface.co/settings/tokens), create a fine-grained token with write access to that Space. Copy it.
3. On GitHub open your repository’s **Settings → Secrets and variables → Actions**. Tap **New repository secret** twice to save `HF_TOKEN` (the token) and `HF_SPACE` (the `owner/space-name` value without the URL).
4. Open **Actions → Deploy Hugging Face Space → Run workflow**, select `main` and tap **Run workflow**. Enable Actions first if prompted on a fork.
5. Once the workflow succeeds, open the Space and check **Logs** while Docker builds. When it shows **Running**, open **App** and choose a track. The first separation downloads the model and can be slow on CPU.

Changes to `space/`, `app/`, `requirements.txt` or the deployment workflow on `main` redeploy automatically. The workflow copies the existing app and requirements into `space/` before uploading its contents to the Space root. Make edits in GitHub because deployments replace the Space’s app files.

Audio is processed on Hugging Face. Anyone with Space access and a file’s media URL can download it. Save your stems before a restart or redeployment because the Space uses temporary storage.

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

## Roadmap

- Project library and saved mixes.
- Stem export with gain settings.
- Beat grid and synced region editing.
- Spectrogram view.
- Drag-in second track and crossfade.
- Optional GPU container.

## Licence

MIT. See [LICENSE](LICENSE).
