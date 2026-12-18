# Pendulum animatic • PR 3

## Baseline and environments

Starting at 23e762d, the approved 720-frame sample took 118.066 seconds (0.164 s/frame). The bridge measured 70–71 pixels out of 360. All timings stay locked to Suno. The rig and its master audio remain local. No new installs. Use scripts/install.sh main or lyrics in separate environments, then scripts/test.sh with the main venv active. Clean install unverified. System Blender 4.3.2 includes Pycairo here, unlike the application Python. Use Blender for artwork and FFmpeg for sound.
The first sandboxed suite stalled on local sockets. The unrestricted run caught the missing render guardrail wording. Clarified the local-only scope and reran.

## Audio gate

Resolve audio before saving so relocating a blend does not silently drop the master. Reject missing paths before building any geometry. Integration test checks both exits in Blender.

## Bulk motion

Blender 4.3.2, stride 2. The first benchmark outside the repo missed the app import, corrected by adding the working directory. Original insertion 15.638767 s, bulk F-curves 0.083656 s. Saved 15.555 s (99.46%). Across 36 channels at every seventh frame including interpolated values, 34,884 samples had max absolute difference 0.0. Reproduce with blender/compare_motion.py and the rig from 23e762d. This measures motion construction only.

## Move and framing decisions

Horizontal 36 mm sensor, level optical axis. Nominal two-metre silhouette. Push, pull, pan, sway, dolly, locked and snap presets are sampled in the rig. For a pan the camera trucks laterally to preserve the face plane. A separate portrait lens scales by 256/81. Floor and wall are geometry in the reference rig.

| Shot | Lens mm | Height m | 2 m occupancy |
|---|---:|---:|---:|
| Extreme close | 135 | .86 | 233% |
| Close | 85 | 1.15 | 174% |
| Medium close | 50 | 1.68 | 119% |
| Medium | 35 | 2.55 | 78% |
| Wide | 24 | 4.55 | 44% |
| Extreme wide | 18 | 4.75 | 42% |

Run python -m scripts.rebuild to reproduce the two jobs. Reuse the original measured envelope arrays and stem paths, never the old lyric markers.

## Looks

18 four-colour keys shared between the 3D light, background and coat material and the illustrative pass. Punchier keys on kinetic shots. The light holds through each shot.

## Artwork review

Rejected a shaded box render for editorial review. The delivery pass is drawn with Pycairo inside Blender workers using the same camera plan, stem data and colour keys. The separate rig remains a technical 3D blocking pass. Wolfgang is an articulated drawing, based on the grey tufted turnaround, dark coat and cyan eyepiece on sheet 1797451153284.jpg. The walnut antagonist conducts in half time. New hands point, pocket a fine, conduct and offer a chair. The rap uses ink streaks and ghost poses. The bridge uses cutout shadows, fold lines and a sliding ramp.

Rendered a midpoint sheet for all 18 scenes. The first composition cut off the jaw in S001 and S010. Offset the aim for the illustrated skull and scaled down the ears' framing. Second pass initially failed on a missing GOLD import, fixed it. Second sheet exposed tight upper margins, an ungrounded ramp and paper crossing the face. Adjusted the close framing again, anchored the ramp, routed flying fines upstage and added per-frame alpha bounds for the head and full silhouette.

## Render command

From the root, run python -m scripts.film builds/pendulum/blender_job.json /tmp/film --workers 2 --width 640 --audio /path/to/master.wav --clips. Use the same command to resume. Ctrl-C or SIGTERM stops workers. An incomplete shot is recomputed. Completed shots require the expected frame count, PNG dimensions, end marker and SHA-256 of every image and silhouette log. One Blender process per shot takes explicit inclusive frame numbers and draws the ink stage to PNG. Hard links assemble the frame timeline without copying storage. FFmpeg encodes directly from the sequence, including the three 8-second extracts. The master is read only during encoding, so changing audio alone does not invalidate frames.

Eight-frame integration trial: cancel exit 130. First complete run 6.238 s. Warm resume skipped S001 and S002 in 0.608 s. Replacing 000005.png with invalid bytes caused just S002 to rerun (4.668 s).

## Editorial options — proposed only

Keep the exact start and end of each scene, and create child shots using absolute seconds only if approved later. All 18 duration advisories remain visible. S015 and S016 explicitly acknowledge their long holds. No editorial split in the delivered movie.

| Parent | Proposed interior cuts | Coverage in order |
|---|---|---|
| S002 | 16.3, 22.1 | Room, folding hinge, ruler's red line |
| S003 | 32.4, 37.0 | Sit, clock slides, off-centre two-shot |
| S004 | 48.1 | Eye track, twitch and falling ticket |
| S005 | 59.6, 64.6 | Ticket climb, waiting paw, bypass |
| S006 | 74.2, 78.8 | Counter, third group, collective bow |
| S007 | 88.0, 92.6 | Cutout, stolen ticket, breast pocket |
| S008 | 101.9, 106.6 | Wobble, paper shim, inspection |
| S009 | 115.9, 120.6 | Curl, entanglement, recoil |

## Verification method

Use python -m scripts.review builds/pendulum/blender_job.json /tmp/film --clips with the same master path. For every non-black frame record the wolf and head alpha bounding boxes during drawing. Inspect each cut visually as well, since a bounding box alone cannot catch a foreground obstruction. Compare decoded mono audio to the master at 48 kHz in each scene at zero offset. Fail if any head touches an edge, audio correlation falls below .98, a video cannot be decoded, or the final frame is not black.

## Full draft review

First 6,780 PNG run across two workers took 307.263 s. S016 filled 43.5%, up from 19.4%. Reviewed contact frames at 5, 49 and 93% of each shot as they became available. Head bounding boxes cleared the edges but the stage was repetitive. Portrait midpoint tests put the ear at x=0 on S001, S007, S010 and S012. Rejected that crop. Reframed vertical actors independently. All 18 portrait midpoint heads then cleared the frame. This is not a full vertical render.

Second pass adds an opening identity, reverse coverage on three shots, depth-dependent background scaling, a folding fan and a flight of paper birds. Moved the wastebasket up, put the ticket nearer the pocket, added a red inspection line and an eight-tick dial. The seated beat is a crouch. The shim and final crown are diagrammatic rather than simulated contacts. Animated a second full cut to check these changes in context.

## Cache inspection

The read-only --check-cache probe reported 4/18 hits mid-render, correctly identifying the only four finished scenes. It does not need the master or create output. Editing a shot or its active envelope samples changes its digest. Tested corruption handling and dependency isolation. Shared art and rig code changes conservatively invalidate the entire stage.
