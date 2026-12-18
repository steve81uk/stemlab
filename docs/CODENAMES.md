# Codename Structure

Umbrella product: **StemLab**. Platform layer: **Universe Engine**. Each subsystem has a codename, a folder and one job.

| Codename | Job | Lives in | Status |
|---|---|---|---|
| Splice | Stem separation and analysis | `app/main.py`, `app/mutation.py` | working |
| Scribe | Timed lyrics and subtitles | `app/lyrics.py`, `app/exports.py` | written, needs a real WhisperX run |
| Muse | Ideas brief | `prompts/ideas_generation.md` | prompts ready |
| Auteur | Storyboard and director choice | `prompts/`, `presets/directors.yaml`, `app/storyboard.py` | prompts and validator ready |
| Loom | Timeline composition | `app/composition.py`, `schemas/composition.schema.json` | working |
| Marionette | Blender rig and 3D shots | `app/rigspec.py`, `app/envelopes.py`, `app/blender_*.py`, `blender/` | written, not yet run in Blender |
| Palette | Style packs | `presets/styles.yaml` | 8 looks |
| Forge | Tool registry and approved installs | `registry/`, `app/registry.py` | working, entries unverified |
| Kiln | Final render and encode | not built | next |
| Archive | Project store and retention | `app/projects.py` | basic |

## Folder map

```text
stemlab/
  app/            Python services (Splice, Scribe, Loom, Marionette bridge, Forge)
  blender/        Scripts that run inside Blender only
  presets/        Palette styles and Auteur directors
  registry/       Forge tool registry
  schemas/        JSON contracts
  prompts/        Agent prompts
  docs/           Specs and plans
  tests/          Unit tests (no Blender needed)
```

## Naming rules

- Codenames are for people and docs. Files and endpoints use plain names (`composition`, `blender_job`).
- One subsystem owns each file type. Marionette reads `composition.json` and writes `blender_job.json` and `.blend` files.
- Character rigs are slots: `marionette` is the default; other rigs register as adapters (see the plan).
