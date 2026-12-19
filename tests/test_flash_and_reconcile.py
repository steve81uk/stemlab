from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from itertools import pairwise
from pathlib import Path

import numpy as np

from app.flash_check import check_frames, check_video, transitions
from app.lyric_reconcile import reconcile


def strobe(hz: float, fps: int = 30, seconds: int = 3, colour=(255, 255, 255)) -> np.ndarray:
    n = fps * seconds
    period = fps / hz
    on = (np.arange(n) % period) < period / 2
    f = np.zeros((n, 36, 64, 3), np.uint8)
    f[on] = colour
    return f


class FlashCheckTests(unittest.TestCase):
    def test_fast_strobe_fails(self):
        r = check_frames(strobe(8), 30)
        self.assertEqual(r["verdict"], "FAIL")
        self.assertGreater(r["max_general_transitions_per_s"], 6)

    def test_slow_pulse_passes(self):
        self.assertEqual(check_frames(strobe(1), 30)["verdict"], "PASS")

    def test_red_strobe_trips_red_rule(self):
        r = check_frames(strobe(8, colour=(255, 0, 0)), 30)
        self.assertTrue(r["red_fail_seconds"])

    def test_bright_flicker_above_dark_limit_does_not_count(self):
        # both states brighter than 0.8 relative luminance: not a general flash
        f = strobe(8)
        f[...] = np.where(f == 255, 255, 245).astype(np.uint8)
        self.assertEqual(check_frames(f, 30)["max_general_transitions_per_s"], 0)

    def test_monotonic_ramp_is_one_transition(self):
        self.assertEqual(len(transitions(np.linspace(0, 1, 30))), 1)

    def test_flash_in_one_quarter_is_seen(self):
        f = np.zeros((90, 36, 64, 3), np.uint8)
        f[np.arange(90) % 4 < 2, :18, :32] = 255
        self.assertEqual(check_frames(f, 30)["verdict"], "FAIL")

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
    def test_video_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "s.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                            "color=c=black:s=128x72:r=30:d=2,geq=lum='if(lt(mod(N,4),2),20,235)':cb=128:cr=128",
                            str(p)], check=True)
            self.assertEqual(check_video(str(p))["verdict"], "FAIL")


def line(start: float, end: float, n: int, score: float) -> dict:
    step = (end - start) / n
    return {"start": start, "end": end,
            "words": [{"start": start + k * step, "end": start + (k + 1) * step - 0.01, "score": score} for k in range(n)]}


class ReconcileTests(unittest.TestCase):
    def test_unsure_line_moves_to_reference(self):
        lines = [line(10, 12, 3, 0.9), line(20, 22, 3, 0.1), line(30, 32, 3, 0.9)]
        r = reconcile(lines, [10, 24, 30])
        self.assertEqual([m[0] for m in r["moved"]], [1])
        self.assertAlmostEqual(lines[1]["start"], 24)
        self.assertEqual(lines[1]["timing_source"], "reference")

    def test_confident_or_close_lines_stay(self):
        lines = [line(10, 12, 3, 0.9), line(20, 22, 3, 0.1)]
        r = reconcile(lines, [14, 20.3])
        self.assertEqual(r["moved"], [])
        self.assertEqual(lines[0]["start"], 10)

    def test_no_overlap_with_neighbours(self):
        lines = [line(10, 15, 4, 0.9), line(20, 26, 4, 0.1), line(27, 30, 3, 0.9)]
        reconcile(lines, [10, 13, 27])
        words = [w for ln in lines for w in ln["words"]]
        self.assertTrue(all(b["start"] >= a["end"] - 1e-6 for a, b in pairwise(words)))
        self.assertTrue(all(w["end"] > w["start"] for w in words))

    def test_no_room_is_skipped(self):
        lines = [line(10, 11, 2, 0.9), line(20, 21, 5, 0.1), line(10.2, 12, 2, 0.9)]
        r = reconcile(lines, [10, 10.1, None])
        self.assertTrue(r["skipped"])
        self.assertEqual(lines[1]["start"], 20)

    def test_length_mismatch_raises(self):
        with self.assertRaises(ValueError):
            reconcile([line(0, 1, 1, 0.1)], [])


if __name__ == "__main__":
    unittest.main()
