# The Pendulum Leans · production notes

The master is 241.44 seconds. The picture edit is [0, 226) at 30 fps, exactly 6,780 frames. Cut to black at the out point. The 226.6 outro and remaining fade are outside the edit. Finish audio with a short de-click at the boundary when rendering is authorised.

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

## Evidence

- tests.txt captures the initial environment failure. retest.txt uses the existing /tmp/stemdeps on PYTHONPATH.
- api.txt contains the three endpoint responses and isolated adversarial cases. The test project has a synthetic word solely for checking overwrite and validation. It is unrelated to the song.
- registry.txt records dry runs. Only Demucs, WhisperX, Librosa and dependencies were approved.
- preview.txt records the first Blender camera test before audio integration. No movie was rendered.
- delivery/checks.txt lists the profile values and copy counts. The 60-second limits are editorial choices for social extracts. Try 02:05–02:50 to include the rap and rolling crown.

## Alignment and handoff

WhisperX small (English, CPU int8) ran on vocals.wav via app.lyrics.align_with_whisperx. The full pass produced 345 words. The first and only song lyrics submission used the words ending by 226 seconds and the picture duration. The saved lyrics were never rewritten. The full-pass review.tsv includes two words outside the edit. Scores are unweighted means by word start in half-open windows, not transcription accuracy. The rap scored 0.717 across 70 words, the bridge 0.826 across 45. Check the flagged words against an authorised lyric sheet before publishing captions.

S001 anticipates L001, whose first word enters at 16.82. The held wide spans the tail of L038 and the pickup to L039. The composition copy preserves per-shot direction, look and sheet filenames as extra clip metadata. StemLab’s API adapter otherwise keeps only global style and camera notes.

The local run used Python 3.12, CPU Torch and torchaudio 2.5.1, Demucs 4.0.1, Librosa 0.10.2.post1 and WhisperX 3.3.1. CTranslate2 4.4.0 failed to import because its shared library requested an executable stack. Version 4.6.0 ran the adapter but violates WhisperX 3.3.1’s declared upper bound. Revalidate a compatible pair before making this a shared environment.

The exact local Blender command is in submission.txt. For a portable proxy build, place the original WAV in the ignored data/uploads directory under the filename in blender_job.json. From the repository root run

```sh
blender -b -P blender/stemlab_rig.py -- builds/pendulum/blender_job.json --stride 2 --save data/marionette.blend
```

The stored job uses the relative audio path above. Without the WAV Blender silently omits sound. The four motion channels are vocals, bass, drums and a maximum envelope over guitar, piano and other. The full master extends beyond the camera edit. Check the last frame and intended black cut during finishing. No WAV, stems, sprite images, credentials or Blender files are part of this change.
