from __future__ import annotations

import unittest
from itertools import pairwise

from app.remaster import (
    GAIN_MAX,
    Shot,
    classify,
    merge_runs,
    shot_filter,
    shots_from_cuts,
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

    def test_pillar_shot_gets_fill(self):
        s = Shot(0, 0, 10, content_w=1440)
        s.tone = tone_for(s)
        vf = shot_filter(s, 1920, 1080, 1920, 1080, upscale=False)
        self.assertIn("gblur", vf)
        self.assertIn("crop=1440:1080:240:0", vf)


if __name__ == "__main__":
    unittest.main()
