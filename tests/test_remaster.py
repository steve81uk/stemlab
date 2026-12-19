from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from itertools import pairwise
from pathlib import Path

from app.remaster import (
    GAIN_MAX,
    Shot,
    classify,
    frame_luma,
    inherit_short_tone,
    merge_runs,
    shot_filter,
    shots_from_cuts,
    snap_to_beats,
    tone_expr,
    tone_for,
)


class ShotPlanTests(unittest.TestCase):
    def test_shots_cover_every_frame_once(self):
        shots = shots_from_cuts([1.0, 1.0, 2.5, 0.0, 99.0], 30, 120)
        self.assertEqual(shots[0].start, 0)
        self.assertEqual(shots[-1].end, 120)
        self.assertEqual(sum(s.frames for s in shots), 120)
        for a, b in pairwise(shots):
            self.assertEqual(a.end, b.start)

    def test_strobe_run_and_flash(self):
        shots = [Shot(0, 0, 60, y_avg=50)]
        shots += [Shot(i, 60 + 5 * (i - 1), 65 + 5 * (i - 1), y_avg=220 if i % 2 else 60) for i in range(1, 7)]
        shots += [Shot(7, 90, 150, y_avg=50), Shot(8, 150, 151, y_avg=120), Shot(9, 151, 200, y_avg=55)]
        classify(shots, 30)
        self.assertEqual([s.kind for s in shots[1:7]], ["strobe"] * 6)
        self.assertEqual(shots[8].kind, "flash")
        self.assertEqual(shots[0].kind, "normal")
        merged = merge_runs(shots)
        self.assertEqual(sum(s.frames for s in merged), 200)
        self.assertEqual(len([s for s in merged if s.kind == "strobe"]), 1)

    def test_tone_is_conservative(self):
        flat = tone_for(Shot(0, 0, 10, y_low=29, y_high=46, sat=8))
        self.assertGreater(flat["gain"], 1.0)
        self.assertLessEqual(flat["gain"], GAIN_MAX)
        self.assertGreaterEqual(flat["black"], 16)
        bright = tone_for(Shot(0, 0, 10, y_low=16, y_high=230, sat=30))
        self.assertEqual(bright["gain"], 1.0)
        self.assertEqual(bright["sat"], 1.0)
        self.assertEqual(tone_for(Shot(0, 0, 10, sat=0.5), mono=True)["sat"], 1.0)

    def test_snap_moves_cuts_onto_beats_and_keeps_length(self):
        fps = 30
        shots = shots_from_cuts([1.2, 2.1, 2.133, 4.0], fps, 180)  # 2.1|2.133 is a 1-frame flash
        beats = [i * 0.5 for i in range(13)]  # 120 BPM, beat every 15 frames
        moved = snap_to_beats(shots, beats, fps)
        self.assertGreaterEqual(moved, 2)
        self.assertEqual(sum(s.out_frames for s in shots), 180)
        self.assertEqual(shots[0].out_end % 15, 0)  # 36 -> 30
        self.assertEqual(shots[2].out_frames, 1)  # flash moved with its neighbour cut
        self.assertEqual(shots[2].source_span()[:2], (shots[2].start, shots[2].end))
        for a, b in pairwise(shots):
            self.assertEqual(a.out_end, b.out_start)

    def test_pillar_shot_gets_fill(self):
        s = Shot(0, 0, 10, content_w=1440)
        s.tone = tone_for(s)
        vf = shot_filter(s, 1920, 1080, 1920, 1080, upscale=False)
        self.assertIn("gblur", vf)
        self.assertIn("crop=1440:1080:240:0", vf)


class SourceSpanTests(unittest.TestCase):
    def test_moved_cut_holds_edge_frame_and_keeps_sync(self):
        s = Shot(0, 100, 200)
        s.out_start, s.out_end = 94, 200  # cut moved 6 frames earlier
        self.assertEqual(s.source_span(), (100, 200, 6, 0))
        s.out_start, s.out_end = 100, 207  # next cut moved later
        self.assertEqual(s.source_span(), (100, 200, 0, 7))
        s.out_start, s.out_end = 104, 196  # both ends trimmed: frames 104-195 play at their own time
        self.assertEqual(s.source_span(), (104, 196, 0, 0))

    def test_flash_moves_whole(self):
        s = Shot(0, 100, 103)
        s.out_start, s.out_end = 96, 99
        self.assertEqual(s.source_span(), (100, 103, 0, 0))

    def test_spans_fill_output_exactly(self):
        for oa, ob in [(90, 120), (110, 130), (100, 101), (140, 150)]:
            s = Shot(0, 100, 130)
            s.out_start, s.out_end = oa, ob
            a, b, ha, hb = s.source_span()
            self.assertEqual(b - a + ha + hb, ob - oa)


class ShortShotTests(unittest.TestCase):
    def test_short_transition_keeps_previous_grade(self):
        shots = [Shot(0, 0, 330, y_low=20, y_high=110), Shot(1, 330, 333, y_low=60, y_high=140),
                 Shot(2, 333, 700, y_low=18, y_high=90)]
        for s in shots:
            s.tone = tone_for(s)
        shots.insert(2, Shot(9, 333, 344, y_low=40, y_high=150))  # 11-frame fast cut
        shots[2].tone = tone_for(shots[2])
        inherit_short_tone(shots, 30.0)
        self.assertEqual(shots[1].tone, shots[0].tone)
        self.assertEqual(shots[2].tone, shots[0].tone)
        self.assertNotEqual(shots[3].tone, shots[0].tone)

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
    def test_frame_luma_reads_only_the_shot(self):
        with tempfile.TemporaryDirectory() as d:
            clip = Path(d) / "flash.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=0x303030:s=64x64:r=30:d=1",
                            "-f", "lavfi", "-i", "color=c=0xC0C0C0:s=64x64:r=30:d=0.1",
                            "-f", "lavfi", "-i", "color=c=0x303030:s=64x64:r=30:d=1",
                            "-filter_complex", "[0][1][2]concat=n=3", "-pix_fmt", "yuv420p", str(clip)], check=True)
            bright = frame_luma(clip, Shot(1, 30, 33), 30.0)
            self.assertGreater(bright, 150)


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
class ToneCurveTests(unittest.TestCase):
    """The grade lifts mid-tones but never makes a highlight brighter than the source."""

    def lut(self, value: int, tone: dict) -> int:
        cmd = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c=black:s=16x16:d=0.04,format=gray,lutyuv=y={value}",
               "-vf", f"lutyuv=y='{tone_expr(tone)}'", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
        out = subprocess.run(cmd, capture_output=True, check=True).stdout
        return out[0]

    def test_mid_tones_are_lifted(self):
        self.assertGreater(self.lut(100, {"black": 22.4, "gain": 1.288}), 110)

    def test_flash_inside_lifted_shot_is_not_brighter(self):
        tone = {"black": 22.4, "gain": 1.288}  # Shadow Step shot 2, whose tail is a white-out at 24.5 s
        for v in (206, 210, 220, 235):
            self.assertLessEqual(self.lut(v, tone), max(v, 205), v)

    def test_curve_is_monotonic(self):
        tone = {"black": 19.2, "gain": GAIN_MAX}
        ys = [self.lut(v, tone) for v in range(16, 236, 12)]
        self.assertEqual(ys, sorted(ys))


if __name__ == "__main__":
    unittest.main()
