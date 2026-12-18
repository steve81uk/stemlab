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

For a portable proxy build, place the original WAV in the ignored data/uploads directory under the filename in blender_job.json. From the repository root run

```sh
blender -b -P blender/stemlab_rig.py -- builds/pendulum/blender_job.json --stride 2 --save data/marionette.blend
```

The stored job uses the relative audio path above. Without the WAV Blender silently omits sound. The four motion channels are vocals, bass, drums and a maximum envelope over guitar, piano and other. The full master extends beyond the camera edit. Check the last frame and intended black cut during finishing. No WAV, stems, sprite images, credentials or Blender files are part of this change.
