# Pendulum animatic • PR 3

## Baseline and environments

Starting at 23e762d, the approved 720-frame sample took 118.066 seconds (0.164 s/frame). The bridge measured 70–71 pixels out of 360. All timings stay locked to Suno. The rig and its master audio remain local. No new installs. Use scripts/install.sh main or lyrics in separate environments, then scripts/test.sh with the main venv active. Clean install unverified. System Blender 4.3.2 includes Pycairo here, unlike the application Python. Use Blender for artwork and FFmpeg for sound.
The first sandboxed suite stalled on local sockets. The unrestricted run caught the missing render guardrail wording. Clarified the local-only scope and reran.

## Audio gate

Resolve audio before saving so relocating a blend does not silently drop the master. Reject missing paths before building any geometry. Integration test checks both exits in Blender.

## Bulk motion

Blender 4.3.2, stride 2. The first benchmark outside the repo missed the app import, corrected by adding the working directory. Original insertion 15.638767 s, bulk F-curves 0.083656 s. Saved 15.555 s (99.46%). Across 36 channels at every seventh frame including interpolated values, 34,884 samples had max absolute difference 0.0. Reproduce with blender/compare_motion.py and the rig from 23e762d. This measures motion construction only.
