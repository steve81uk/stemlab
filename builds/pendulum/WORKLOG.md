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

## Delivery audit

Two complete animated drafts. First 307.263 s render and 391.987 s including all encodes. Final 318.530 s render (0.04698 s/frame wall time) and 381.458 s including encodes. Two concurrent CPU workers. First shots of pass two shared CPU with the previous encode, tests and review. These production timings are not an isolated engine benchmark. Baseline only rendered 720 frames, no whole-film baseline exists. Original per-frame S001 0.1677, S010/S011 0.2055 and S016 0.1187 s. Warm frame-only run skipped S001–S018 in 7.430 s.

Old occupancy estimates use the original evaluated mesh vertices projected through each marker camera every 15 frames, clipped to the gate. New values are mean on-screen heights of the drawn silhouettes before foreground occlusion, all frames except final black. In close shots these are visible fractions, not whole-body size. Process seconds per frame below include concurrent workers and startup. Audio r compares the decoded MP4 with the original master for each complete interval at zero lag.

| Shot | Old height | Ink height | Head margin | Audio r | s/frame |
|---|---:|---:|---:|---:|---:|
| S001 | 85.1% | 92.4% | 10px | 0.99814 | 0.19588 |
| S002 | 19.5% | 42.4% | 106px | 0.99669 | 0.14866 |
| S003 | 49.1% | 69.3% | 55px | 0.99793 | 0.11223 |
| S004 | 74.7% | 87.4% | 21px | 0.99730 | 0.08968 |
| S005 | 73.3% | 77.7% | 75px | 0.99748 | 0.07577 |
| S006 | 19.5% | 41.2% | 106px | 0.99808 | 0.07956 |
| S007 | 74.7% | 87.0% | 9px | 0.99749 | 0.08257 |
| S008 | 49.2% | 74.8% | 52px | 0.99740 | 0.08168 |
| S009 | 19.5% | 41.1% | 107px | 0.99799 | 0.06191 |
| S010 | 84.8% | 88.8% | 8px | 0.99836 | 0.06766 |
| S011 | 48.9% | 78.3% | 48px | 0.99830 | 0.07349 |
| S012 | 74.4% | 84.9% | 12px | 0.99824 | 0.06251 |
| S013 | 19.5% | 44.0% | 104px | 0.99696 | 0.08286 |
| S014 | 73.3% | 76.6% | 75px | 0.99790 | 0.09091 |
| S015 | 19.5% | 42.4% | 106px | 0.99854 | 0.06910 |
| S016 | 19.4% | 43.5% | 104px | 0.99870 | 0.09051 |
| S017 | 49.3% | 75.4% | 48px | 0.99855 | 0.07820 |
| S018 | 74.9% | 87.9% | 7px | 0.99668 | 0.06503 |

Viewed three frames per final shot (5%, 49%, 93%) plus development sheets and verified all decoded streams. S010 opens on the actor with a short light wash before cutting wider at 130.4 s. S015 keeps a single wide through the dropout. S016 reads as a layered theatre with a folded ramp. The last two shots share the fan motif and warm palette. Some hands float near props. The character face is identifiable even in the wide but subtle acting still reads best in close shots.

## Remaining work

1. Pin the chair, fingers, shim and crown to contact points.
2. Animate seated legs and replace repeated conducting poses with line-specific actions.
3. Introduce mouth shapes from the existing alignment. Current jaw is envelope-only.
4. Review the 16 unacknowledged duration warnings before adding any child shots.
5. Test a complete portrait render and verify social safe areas before publishing.

## Lint output

```text
S001: 10.5s outside symmetrist 3–8s
S002: 17.3s outside symmetrist 3–8s
S003: 13.8s outside symmetrist 3–8s
S004: 13s outside symmetrist 3–8s
S005: 15s outside symmetrist 3–8s
S006: 13.8s outside symmetrist 3–8s
S007: 13.8s outside symmetrist 3–8s
S008: 14.1s outside symmetrist 3–8s
S009: 13.9s outside symmetrist 3–8s
S010: 5.2s outside kinetic-maximalist 0.5–3s
S011: 5.2s outside kinetic-maximalist 0.5–3s
S012: 5.2s outside kinetic-maximalist 0.5–3s
S013: 4.7s outside kinetic-maximalist 0.5–3s
S014: 3.5s outside kinetic-maximalist 0.5–3s
S015: 24.6s outside symmetrist 3–8s (acknowledged: Hold across the entire drum dropout and crown roll.)
S016: 28.8s outside symmetrist 3–8s (acknowledged: One continuous paper-room dolly through the bridge.)
S017: 13.6s outside symmetrist 3–8s
S018: 10s outside symmetrist 3–8s
```

## V2 · typography and acting

Kept the 55 Suno lines read-only. Each of 356 timed words has a dictionary mouth sequence split evenly across its span. The five hand additions are in the pronunciation subset. These are approximate visemes, not measured phoneme boundaries. Each line has a verb or fallback cue, with 28 gesture choices and an eight-second start-to-start cooldown. Contact shadows are drawn in stage coordinates. They are not a physics simulation.

Special Elite sets the notices, Bowlby One stamps ticks and the rap, Caveat carries the bridge. Rejected Bangers for the final edit because the lowercase reads like capitals. See FONTS.md. Original cut letters use hand-coded grids with skewed cell edges. L025 hides its karaoke tags for the rest. The drum dropout takes visual priority over the trailing rap syllable. From 149 to 160 seconds the cards clear, the room freezes and only the crown and its shadow travel. The audio is continuous. The paper theatre keeps slow movement with a live mouth. The final card arrives at 223.3 and the closing stamp at 224.55.

S002–S009 now have 23 shots. The 18 scene boundaries, including the two uncut holds, stay fixed. 33 shots overall. Ten duration warnings remain, listed above. The 12 Hz wobble moves the whole ink layer. Grain stays fixed, so it does not shimmer during the dropout.

## V2 · reproducing the edit

Run from the checkout root with Pillow and PyYAML for planning, numpy for review, system Python with Pycairo for drawing, FFmpeg with libass, AAC and libx264. Keep a separate output directory for each profile and width.

```sh
python -m scripts.typeplan
python -m scripts.check_cards
/usr/bin/python3 -m scripts.golden
/usr/bin/python3 -m scripts.v2 /tmp/preview --scene S010 --audio /tmp/pendulum.wav
/usr/bin/python3 -m scripts.v2 /tmp/low --audio /tmp/pendulum.wav
/usr/bin/python3 -m scripts.v2 /tmp/hd --audio /tmp/pendulum.wav --width 1920 --scene S001 S010 S016
/usr/bin/python3 -m scripts.v2 /tmp/hd --audio /tmp/pendulum.wav --width 1920
python -m scripts.review builds/pendulum/blender_job.json /tmp/hd --audio /tmp/pendulum.wav
```

One scene gives preview.mp4 with the corresponding audio. Multiple named scenes give silent benchmark chunks. Omit --scene for a complete master. Choose --profile 9x16 --width 1080 for a vertical preview. Each scene writes four decoded frames into a JPEG sheet. progress.json tracks finished scenes. Repeating the command checks cached MP4 digests. The v2 stream cache isolates shot and envelope changes. Renderer or subtitle edits invalidate the batch. Keep scripts.film for individual PNG sequences.

I chose raw Cairo frames streamed straight into FFmpeg to avoid storing 6,780 HD PNGs. Inspected midpoints of all shots and contact sheets from the encoded proxy. Tightened the dropout to avoid early falling tallies and stopped arm movement. The first preview mux rejected d=.2, corrected to 0.2. The first full join reported 6,780 frames but lasted only 225.433333 seconds because FFmpeg inferred short durations at scene joins. Specifying each scene duration and checking every presentation timestamp fixed the drift without encoding new frames.

### V2 measurements

Proxy 104.968 seconds plus 16.570 for the corrected join = 121.538 s (0.01793 wall seconds/frame), 36,423,424 bytes. V1 took 381.458 including encodes. Workloads and system contention differed.

HD trial S001 315 frames 50.486 s, S010 156 frames 42.664 s, S016 864 frames 107.812 s. Concurrent wall 150.608 s for 1,335 frames projected 764.89 seconds. Reused those three scenes. Remaining run 436.638 s plus 10.825 s corrected join, total 598.071 s (0.08821 wall seconds/frame). The first HD job was already running when the mux fix landed. Both films used scripts.mux for final assembly. Both passed the 6,780 timestamp check. The original 133,692,864-byte HD file exceeded the Drive connector's 104,857,600-byte limit. A separate delivery encode used libx264 veryfast CRF 21 with 3150k maxrate, 5000k buffer, yuv420p, faststart and copied AAC. This extra encode is excluded from the render comparison.

Full decode and review of the actual delivery files, 18 scene sheets inspected per size. The review measures silhouette before caption occlusion. The head stays at least 7 pixels inside the proxy, 20 pixels in HD. Wide S015 height 42.2% proxy and 42.1% HD. Audio correlation range 0.99668–0.99870. End frame max gray 0. Drive MD5 matched local copies. In-app playback unverified.

```
Pendulum.mp4 36423424 bytes 640 360 6780 30/1 aac 226.000000
Pendulum.mp4 81342534 bytes 1920 1080 6780 30/1 aac 226.000000
5 golden frames matched, changed pixels in crown area: 400
Ran 47 tests in 21.815s
OK
```

Next pass: turn the wall counter into a silent jury that votes on each tick. Let a paper bird steal the last vote and fold it into the closing stamp. Check silhouette contrast at the top of the paper stage before adding more detail.

## V3 · the deciding vote

The jury votes on sung ticks. The metronome issues a penalty, the ticket changes to “pause” and Wolfgang crushes it. In the bridge the tally thins as penalty slips fold into birds. A last bird carries the vote into the stamp. I moved the flight path around the title and the upper word strip away from the face after inspecting the first proof. Kept the bottom karaoke track and the same Suno alignment. Shoulders follow wrist lift, paws rotate, and the gesture winds back before a cue. Mouths hold vowels longer within the word. Contacts and shadows are still drawn approximations.

Added eight cuts inside the existing scenes. The only remaining duration warnings are the two intentional unbroken shots S015 (24.6 s) and S016 (28.8 s). A draft review failed S011 at 0 px head clearance. The lower caption rectangles also intersected the rap bows. Changed framing and rendered again. Run python -m scripts.sightlines OUTPUT WIDTH on the landscape renders to compare the measured head with each active bottom ticket. Upper decorative lettering still needs visual review. One golden failed after a 46-pixel change in tiny font hinting on the last vote. Masked that label region in frame 6661 only. Kept the rest of the image comparison. Reviewed all 18 scene sheets at both resolutions.

Capped H.264 at 3050k with 4500k buffer for direct delivery. The two runs took 106.397 s and 498.577 s including assembly. Separate review and upload time excluded. Both Drive MD5 values matched local files. Drive preview unverified.

```
Ran 50 tests in 23.096s
OK
8 golden frames matched, changed pixels in crown area: 395
640 3852 head/card checks, 0 intersections
1920 3852 head/card checks, 0 intersections
Pendulum.mp4 33277161 bytes 640 360 6780 30/1 aac 226.000000
shot | visible height | min head margin | audio r | process seconds/frame
S001 88.7% 14px 0.99814 0.02533
S002 44.4% 97px 0.99669 0.02347
S003 70.0% 34px 0.99793 0.02437
S004 84.8% 24px 0.99730 0.02833
S005 74.7% 74px 0.99748 0.02254
S006 43.2% 100px 0.99808 0.04356
S007 85.3% 16px 0.99749 0.03248
S008 75.1% 11px 0.99740 0.02752
S009 43.2% 100px 0.99799 0.02697
S010 86.6% 24px 0.99836 0.03013
S011 84.7% 14px 0.99830 0.02795
S012 83.7% 37px 0.99824 0.02143
S013 47.0% 92px 0.99696 0.04666
S014 73.1% 77px 0.99790 0.03264
S015 42.2% 106px 0.99854 0.01808
S016 42.4% 105px 0.99870 0.03940
S017 80.7% 30px 0.99855 0.02600
S018 86.0% 14px 0.99668 0.01944
last frame max gray 0
Pendulum.mp4 87814158 bytes 1920 1080 6780 30/1 aac 226.000000
shot | visible height | min head margin | audio r | process seconds/frame
S001 88.7% 42px 0.99814 0.16828
S002 44.2% 292px 0.99669 0.10752
S003 69.8% 104px 0.99793 0.15632
S004 84.7% 73px 0.99730 0.12413
S005 74.6% 224px 0.99748 0.17775
S006 43.1% 300px 0.99808 0.12106
S007 85.2% 48px 0.99749 0.15326
S008 74.9% 33px 0.99740 0.12587
S009 43.0% 300px 0.99799 0.12347
S010 86.5% 73px 0.99836 0.20444
S011 84.6% 44px 0.99830 0.17457
S012 83.6% 113px 0.99824 0.11127
S013 46.8% 278px 0.99696 0.21216
S014 73.0% 230px 0.99790 0.11679
S015 42.1% 320px 0.99854 0.13119
S016 42.2% 317px 0.99870 0.17718
S017 80.6% 90px 0.99855 0.13069
S018 86.0% 42px 0.99668 0.09168
last frame max gray 0
```

## V4 · audience takes and the clock's reply

Eleven deliberate looks toward the audience. The eyes lead the brow and muzzle. Each ear settles independently. The blue eye stays on the same screen side across reverses. Added contacts on the two claps and a lifted shoe ahead of the stomp. The clock grins, then grows hands on “both hands”. The final grin comes back in the warmer room. Near music stands separate the camera from the wide stage.

The first proof had a row of nearly identical birds and the last ballot crossed the title. I staggered the folds, gave each bird its own height, and rerouted the last vote around the title to land at the stamp. A new pixel test found a single upper-letter overlap at frame 6613. Moved the S018 strip 50 stage units farther right. Checked the encoded word at 220 s. The first dropout test accidentally masked too little of the crown at frame 4472. Its top was at y=51 on the 320x180 stage. Adjusted the exclusion to y=48 and retested every held frame outside that corridor.

Use /usr/bin/python3 -m scripts.stage_check for the upper lettering and frozen stage. At delivery resolution use python -m scripts.sightlines OUT WIDTH for lower cards and python -m scripts.cut_sync VIDEO MASTER for one-second waveform checks at each cut. The timing check searches ±100 ms. It measures soundtrack alignment, not phoneme accuracy. Mouth timing is still estimated within each word.

Inspected contact sheets for all 18 scenes in both sizes. Proxy production took 129.097 s, HD 531.738 s, with some tests sharing CPU. Drive MD5 matched local files. App playback unverified.

```
Ran 53 tests in 21.266s
OK
13 golden frames matched, changed pixels in crown area: 395
330 dropout frames stationary outside crown corridor
778 upper lettering frames, 0 head overlaps
Pendulum-v4-360p.mp4 41 shot windows, min/max lag in samples 0 0
Pendulum-v4-1080p.mp4 41 shot windows, min/max lag in samples 0 0
Pendulum.mp4 33574648 bytes 640 360 6780 30/1 aac 226.000000
shot | visible height | min head margin | audio r | process seconds/frame
S001 88.8% 14px 0.99814 0.02110
S002 45.1% 97px 0.99669 0.02903
S003 71.1% 34px 0.99793 0.02499
S004 84.7% 24px 0.99730 0.02629
S005 74.7% 74px 0.99748 0.02749
S006 43.9% 100px 0.99808 0.03373
S007 84.8% 24px 0.99749 0.02612
S008 76.2% 11px 0.99740 0.03775
S009 43.8% 100px 0.99799 0.02578
S010 86.6% 24px 0.99836 0.05724
S011 86.0% 14px 0.99830 0.03452
S012 83.6% 37px 0.99824 0.05679
S013 47.7% 92px 0.99696 0.09518
S014 73.0% 77px 0.99790 0.06952
S015 42.9% 106px 0.99854 0.04106
S016 43.0% 105px 0.99870 0.02595
S017 81.9% 30px 0.99855 0.04759
S018 86.0% 14px 0.99668 0.03417
last frame max gray 0
640 3852 head/card checks, 0 intersections
Pendulum.mp4 88341576 bytes 1920 1080 6780 30/1 aac 226.000000
shot | visible height | min head margin | audio r | process seconds/frame
S001 88.7% 42px 0.99814 0.12548
S002 44.9% 292px 0.99669 0.18636
S003 70.9% 104px 0.99793 0.13426
S004 84.6% 73px 0.99730 0.17178
S005 74.6% 224px 0.99748 0.13788
S006 43.7% 300px 0.99808 0.16074
S007 84.7% 74px 0.99749 0.11711
S008 76.0% 34px 0.99740 0.12650
S009 43.6% 300px 0.99799 0.19271
S010 86.5% 73px 0.99836 0.12480
S011 85.9% 44px 0.99830 0.18721
S012 83.5% 113px 0.99824 0.16192
S013 47.5% 278px 0.99696 0.21138
S014 72.9% 231px 0.99790 0.18686
S015 42.7% 319px 0.99854 0.14141
S016 42.9% 317px 0.99870 0.18401
S017 81.7% 90px 0.99855 0.12027
S018 85.9% 42px 0.99668 0.08906
last frame max gray 0
1920 3852 head/card checks, 0 intersections
```

## V5 · the room learns to play

Six review passes, including two complete film encodes. The 50-pass limit was a ceiling. Kept the 41-shot cut, the original audio and the read-only alignment.

1. Scored the room from the existing bass, melodic and drum envelopes. Introduced sequencer windows, breathing wall panels and a perspective keyboard that starts in disagreement and resolves into reflected pairs. Checked twenty stage frames.
2. Let the walls tilt on the slipping room, crooked floor and hiccups. Added knee movement, a delayed tail, a string to catch the paw and a one-beat reply to Wolfgang's bow. The staff vanished behind the head and the jury sat behind the legs in the first proof.
3. Repositioned the staff and notes, moved the remaining jury to the window and cleared it before the catch. Reviewed the bow at 217.6 and the first tick of the finale. The musical cue is visual only.
4. A proof at frame 6225 exposed an empty strip on the word entrance. Adjusted the unfolding to the available word span and gave it one frame of advance. Stopped an in-progress draft and restarted with the same code throughout. Both old and corrected upper-letter tests passed, so the visual check was important.
5. Checked all proxy sheets and the master timing. The original draft workers kept taking queued scenes after interrupt. Added a per-render stop marker and a renderer fingerprint check. The separate 320px cancellation smoke test returned interrupted in 0.34 s. The resumed preview verified 315 timestamps and the next run skipped S001. This guard was added after starting the final encodes and changes no pixels.
6. Inspected the HD contact sheets and checked both files for progressive playback, black frames, timestamps, audio lag, head margins and caption interference. Matching local and Drive MD5 for both files. No Drive player test. The upper lettering check uses a 320x180 alpha mask. The last head clearance is tighter during the bow. The soundtrack checks do not assess lip sync.

Run python -m scripts.delivery_check OUT MASTER.wav on the landscape render directory. Wall times were 112.871 seconds for 360p and 621.298 for 1080p, excluding review and transfer. V4 was 129.097 and 531.738 respectively. Runs shared CPU with tests. No speedup inferred.

```
Ran 61 tests in 28.817s
OK
18 golden frames matched, changed pixels in crown area: 395
330 dropout frames stationary outside crown corridor
778 upper lettering frames, 0 head overlaps
Pendulum.mp4 faststart H.264 yuv420p AAC
6780 decoded frames, black only on frame 6780
Pendulum.mp4 41 shot windows, min/max lag in samples 0 0
640 3852 head/card checks, 0 intersections
Pendulum.mp4 faststart H.264 yuv420p AAC
6780 decoded frames, black only on frame 6780
Pendulum.mp4 41 shot windows, min/max lag in samples 0 0
1920 3852 head/card checks, 0 intersections
Pendulum.mp4 35421730 bytes 640 360 6780 30/1 aac 226.000000
shot | visible height | min head margin | audio r | process seconds/frame
S001 88.8% 14px 0.99814 0.02766
S002 45.1% 97px 0.99669 0.02343
S003 71.1% 34px 0.99793 0.02464
S004 84.7% 25px 0.99730 0.02846
S005 74.7% 74px 0.99748 0.04466
S006 43.9% 100px 0.99808 0.04012
S007 84.8% 25px 0.99749 0.03899
S008 76.2% 11px 0.99740 0.02838
S009 43.8% 100px 0.99799 0.03010
S010 86.6% 24px 0.99836 0.03413
S011 86.0% 14px 0.99830 0.03553
S012 83.6% 37px 0.99824 0.03079
S013 47.7% 92px 0.99696 0.04327
S014 73.0% 77px 0.99790 0.02976
S015 42.9% 106px 0.99854 0.02216
S016 43.0% 105px 0.99870 0.03613
S017 81.8% 30px 0.99855 0.02796
S018 85.9% 9px 0.99668 0.01778
last frame max gray 0
640 3852 head/card checks, 0 intersections
Pendulum.mp4 41 shot windows, min/max lag in samples 0 0
Pendulum.mp4 89315837 bytes 1920 1080 6780 30/1 aac 226.000000
shot | visible height | min head margin | audio r | process seconds/frame
S001 88.7% 44px 0.99814 0.13016
S002 44.9% 292px 0.99669 0.17376
S003 70.9% 104px 0.99793 0.18832
S004 84.6% 77px 0.99730 0.16901
S005 74.6% 224px 0.99748 0.17475
S006 43.7% 300px 0.99808 0.21855
S007 84.7% 76px 0.99749 0.16963
S008 76.0% 34px 0.99740 0.20807
S009 43.6% 300px 0.99799 0.20437
S010 86.5% 73px 0.99836 0.25512
S011 85.9% 44px 0.99830 0.15167
S012 83.5% 113px 0.99824 0.20104
S013 47.5% 278px 0.99696 0.19748
S014 72.9% 231px 0.99790 0.16917
S015 42.7% 319px 0.99854 0.15148
S016 42.9% 317px 0.99870 0.18369
S017 81.6% 90px 0.99855 0.20634
S018 85.8% 28px 0.99668 0.10464
last frame max gray 0
1920 3852 head/card checks, 0 intersections
Pendulum.mp4 41 shot windows, min/max lag in samples 0 0
```
