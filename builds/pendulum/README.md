# The Pendulum Leans · production notes

The master is 241.44 seconds. The picture edit is [0, 226) at 30 fps, exactly 6,780 frames. Cut to black at the out point. The 226.6 outro and remaining fade are outside the edit. The job fades audio over six frame intervals and finishes on one black frame.

Use the supplied section marks as absolute seconds. Keep the musical grid at 138 BPM in 4/4. StemLab reported 136 BPM (−2 BPM versus the supplied grid). An independent full-mix spectral flux check measured 137.87 BPM (−0.13). That global estimate does not establish local meter changes. Let the counter group eight eighth notes as 3+3+2, then let the rap interrupt the pattern. The wide starts 0.8 seconds before the instrumental section so the entire 149–160 drum dropout plays without a cut. Preserve the bridge pulse in the paper folds.

## Character continuity

The 31 JPEG boards in the supplied Drive folder are illustrated pose and style references. Their labels, gutters and backgrounds need to stay out of frame. No sheets are bundled.

| Sheet | Direction |
|---|---|
| 1797451153284.jpg | Match the turnaround’s muzzle length, ear spacing, coat hem and tail volume in every style. |
| 1797449918976.jpg | Carry the level brow and narrowed eyes into close shots. Use the ear for the punchline. |
| 1797449853188.jpg | Use the physical acting poses for the chair sit. Plant feet before lowering hips. |
| 1797449126756.jpg | Borrow the graphic afterimages for the rap. Keep the tie sharp against the smear. |
| 1797451176976.jpg | Translate the alternate silhouettes into folded card for the bridge. |
| 1797449132722.jpg | Use the body language sheet for the final shared lean. Keep the two pivots distinct. |

The metronome pivots at the escapement. The crown lags each reversal, finally falling free. After the break it stays on the floor until the closing chair reveal. The rig only represents Wolfgang with boxes. Camera notes, paper props, eye acting, style transitions and the final black cut are direction for the eventual render pass.

## Historical evidence from the first build

- tests.txt captures the initial environment failure. retest.txt uses the existing /tmp/stemdeps on PYTHONPATH.
- api.txt contains the three endpoint responses and isolated adversarial cases. The test project has a synthetic word solely for checking overwrite and validation. It is unrelated to the song.
- registry.txt records dry runs. Only Demucs, WhisperX, Librosa and dependencies were approved.
- preview.txt records the first Blender camera test before audio integration. No movie was rendered.
- delivery/checks.txt lists the profile values and copy counts. The 60-second limits are editorial choices for social extracts. Try 02:05–02:50 to include the rap and rolling crown.

## Alignment and handoff

The immutable Suno alignment in `lyrics.json` supplies 55 lines. The scene mapping in `scene_lines.json` supersedes the previous WhisperX references. S001 and S007 are instrumental. All 18 shot lengths exceed the advisory director ranges. The original timings are intentional. See `suno-checks.txt` for current evidence. Older transcripts and review.tsv describe the superseded build.

The app preserves shot look, director, reference sheet and instrumental status through the composition and job. Blender uses the per-shot aim height and a 36 mm horizontal sensor. The last six frame intervals fade the sound to zero and frame 6780 is black.

For unrelated transcription work, use a separate environment for requirements-lyrics.txt because WhisperX 3.7.0 requires NumPy 2. The CPU test with CTranslate2 4.6.0 and Torch 2.7.1 used synthetic silence only. Default Pyannote checkpoint loading failed under Torch’s weights-only policy. A local test with scoped, explicitly allowlisted classes loaded the bundled checkpoint. VAD detected no speech. A forced decode of the same silence hallucinated “you”. The pins alone do not resolve the default checkpoint loader. Never transcribe this master again.

## Rendering

Use a Python environment with NumPy for verification, Blender 4.3.2 with the Python module cairo available inside Blender, and FFmpeg with libx264, AAC and ffprobe. Give the movie command an absolute path to your local master. No separation or alignment is required. Run from the checkout root.

```sh
job=builds/pendulum/blender_job.json
out=/tmp/pendulum-ink
python -m scripts.film "$job" "$out" --workers 2 --clips --audio "$MASTER"
python -m scripts.film "$job" "$out" --check-cache
python -m scripts.review "$job" "$out" --clips --audio "$MASTER"
```

The ink pass is specific to this storyboard. For portrait previews select portrait_job.json and --width 360 for 360×640. The job canvas itself is 1080×1920. The width option controls output and defaults to 640. Allow at least 1.5 GB per landscape draft. Stop with Ctrl-C and rerun the same command to resume. Cache inspection returns a nonzero exit on any incomplete shot. Use a separate output folder for concurrent runs.

The independent Blender scene is for technical blocking. It has 3D camera moves, floor, backdrop, lighting and a box rig. The illustrated actor and props are drawn by the ink pass. To save the technical scene, make the master available at the audio_path in your **local copy** of the job, or explicitly request --allow-silent. Missing configured audio fails by default.

```sh
blender -b --python-exit-code 1 -P blender/stemlab_rig.py -- /tmp/local-job.json --stride 2 --save /tmp/marionette.blend
```

The four motion channels are vocals, bass, drums and a maximum envelope over guitar, piano and other. See WORKLOG.md for the production decisions and measurements.
