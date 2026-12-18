# Universe Engine

StemLab turns a song into a controllable visual universe. Every creative decision becomes a typed file before it becomes media.

## Pipeline

```text
audio -> stems -> lyrics.json -> ideas.json -> storyboard.json -> composition.json -> render graph -> mp4
```

| Stage | Owner | Status |
|---|---|---|
| Separate and analyse | Demucs, Librosa | working |
| Timed lyrics | WhisperX or stable-ts adapters in `app/lyrics.py` | written, needs model install and a real run |
| Ideas and storyboard | Claude or ChatGPT through `prompts/` | prompts and validators ready |
| Composition | `app/composition.py` | working and tested |
| Visual generation | ComfyUI, LTX-Video, Blender and others from `registry/` | not wired yet |
| Render | FFmpeg, Remotion, HyperFrames or Diffusion Studio core | not wired yet |

## Composition model (Diffusion Studio pattern)

A composition holds ordered layers; each layer holds clips of one kind with a `timeline_range`. Index 0 renders on top. Layers are always: titles, lyrics, effects, characters, scenes, background, audio. SEQUENTIAL layers cannot overlap.

## Rules

- `lyrics.json` is immutable timing truth; agents never edit it.
- Agents write only the files in their capability (`schemas/capability.schema.json`).
- Agents cannot install tools. They propose; a human approves (`docs/PLUGIN_FORGE.md`).
- Every render must be reproducible from project files, tool versions and a seed.
- GPL and AGPL tools run as separate processes, never imported into the app.
- Voice cloning tools require documented consent from the voice owner.

## Layers of choice

- `presets/styles.yaml`: eight looks (anime, manga, cartoon, hyperreal, documentary, cyberpunk, papercraft, alien interface).
- `presets/directors.yaml`: six directing archetypes controlling shot length, cut points, camera and effects budget.
- `registry/tools.yaml`: 88 candidate tools plus a backlog of names to resolve.
