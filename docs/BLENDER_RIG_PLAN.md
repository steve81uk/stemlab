# Marionette: Blender Rig Integration Plan

Status: the code is written and its data logic is unit tested. The Blender script itself has not been run in Blender in this environment, so treat the first real run as a test.

## What exists

| File | Role |
|---|---|
| `app/rigspec.py` | Bone list, proportions and the stem-to-bone reactive map (pure data) |
| `app/envelopes.py` | Turns each stem into a 0 to 1 loudness curve with attack and release smoothing |
| `app/blender_bridge.py` | Builds `blender_job.json` from the composition, lyrics and envelopes; maps shot types to focal length and distance; builds the Blender command |
| `app/blender_api.py` | `POST /api/projects/{id}/blender/job` writes the job and returns the command to run |
| `blender/stemlab_rig.py` | Runs inside Blender: builds the armature and a box-proxy body, keyframes it from the envelopes, adds one camera per scene bound to timeline markers, adds lyric markers and the song, configures render |

## Data flow

```text
stems -> envelopes -> blender_job.json -> stemlab_rig.py -> marionette.blend -> (optional) mp4
composition.json ---^   lyrics.json ----^
```

## Reactive map (default)

- Drums: hip bounce, chest lean, foot tap.
- Bass: hip and spine sway.
- Vocals: head nod and jaw movement.
- Melodic (guitar, piano, other): arm swing.

Edit `REACTIVE_MAP` in `app/rigspec.py` to change behaviour; tests check every bone and channel name.

## Run it

```bash
# 1. Produce stems, lyrics, storyboard and composition through the API.
# 2. Create the job (also returns the exact command):
curl -X POST localhost:8000/api/projects/$PID/blender/job -H 'Content-Type: application/json' -d '{"style_id":"anime-cel"}'
# 3. On a machine with Blender installed, run the returned command, for example:
blender -b -P blender/stemlab_rig.py -- data/projects/$PID/blender_job.json --save marionette.blend
# 4. Add --render out.mp4 to render the animation.
```

Blender is not in the Docker image. Set `STEMLAB_BLENDER` to the Blender binary path if it is not on PATH.

## Phases

1. First run: open the saved `.blend`, check bone orientation, camera cuts and audio sync; fix `rigspec.py` proportions.
2. Rig adapters: add a character slot so an existing rig (your own character rigs, or the page at `oxgoldtooth.github.io/blender-rig/` once its contents are available) can replace the box body. The adapter only needs bone names mapped to the reactive map.
3. Lip sync: add Rhubarb Lip Sync output as a mouth-shape track, replacing the jaw-from-vocals shortcut.
4. Style passes: map Palette styles to materials and render settings (toon shading, outlines, grain).
5. Agent control: expose `blender-mcp` through the Forge as an approved tool so an agent can adjust the scene interactively.
6. Kiln: a render worker that runs the Blender command, then muxes and upscales with FFmpeg and optional RIFE and Real-ESRGAN.

## Known limits and risks

- The body is a box proxy, not a finished character.
- Blender Python names changed across 4.x and 5.x (render engine names, sequencer collection). The script tries both forms, but a version difference may still need a fix.
- Camera placement is simple: one camera per scene aimed at a focus point. Director archetypes do not yet drive camera moves.
- Loudness curves drive motion; they do not detect beats or phrases. Beat-aware accents are a later step.
- The rig page URL could not be fetched, so no rig from it is integrated.
- Only use voices, music and characters you have rights to.
