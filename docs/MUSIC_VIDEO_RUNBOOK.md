# Music Video Runbook

Run the server with `uvicorn app.asgi:app` (Docker does this). `app.main:app` alone does not include the pipeline routes.

## Steps an agent follows

1. Upload a track with `POST /api/separate`; the response `id` is the project id.
2. Get timed lyrics. If you have the lyric sheet, `POST /api/projects/{id}/lyrics/align-text` with `{"text": "..."}` stamps every word onto the vocals stem by forced alignment (torchaudio MMS_FA; no extra install, model downloads on first use; about 2.5 min for a 4 min song on 4 CPUs; checked against hand-verified timing on 5 songs: median word-start difference 36-73 ms). Without a sheet: `POST /api/projects/{id}/lyrics/align` (needs `requirements-lyrics.txt`), or `POST /api/projects/{id}/lyrics` with a `words` array from any aligner.
3. Read `GET /api/projects/{id}/brief` and `GET /api/presets`.
4. Write `ideas.json` with `PUT /api/projects/{id}/ideas`, using `prompts/ideas_generation.md`.
5. Write the storyboard with `PUT /api/projects/{id}/storyboard`, using `prompts/storyboard_generation.md`. On 422, fix using `prompts/storyboard_repair.md`.
6. Build the timeline with `POST /api/projects/{id}/composition` and a `style_id`.
7. Download subtitles from `/api/projects/{id}/subtitles.srt` or `.vtt`.

## Not built yet

Generating scene images or clips and rendering the final MP4. Next slice: a render worker that reads `composition.json`, calls ComfyUI or LTX-Video per scene prompt, upscales with Real-ESRGAN, interpolates with RIFE, and muxes with FFmpeg. Each tool must be installed through the Plugin Forge first.
