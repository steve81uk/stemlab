"""Photosensitive flash check: a simplified ITU-R BT.1702 / WCAG 2.x "three flashes" test.

Every frame is reduced to 64x36 RGB. Relative luminance and saturated red are measured on the
whole frame and on each quarter (25% of the screen, the area the guidelines use).

- General flash transition: relative luminance changes by at least 0.1 and the darker state is below 0.8.
- Red flash transition: |change in (R - G - B) * 320| above 20, with saturated red
  (R / (R + G + B) >= 0.8) at either end.

A flash is a pair of opposing transitions. A one-second window with more than three flashes
(more than six transitions) fails. This is a screening tool, not a certified Harding test.
"""
from __future__ import annotations

import subprocess
from typing import Any

import numpy as np

W, H = 64, 36
GENERAL_DELTA = 0.1
GENERAL_DARK_MAX = 0.8
RED_DELTA = 20.0
RED_RATIO = 0.8
MAX_TRANSITIONS_PER_S = 6


def transitions(series, *, threshold: float = GENERAL_DELTA, qualifies=None) -> list[int]:
    """Frame indices of transitions between successive extremes of ``series``.

    A swing that keeps going in the same direction moves its extreme instead of counting twice.
    ``qualifies(i, j)`` decides whether the swing from frame j to frame i counts.
    """
    out: list[int] = []
    ref, state = 0, 0
    for i in range(1, len(series)):
        if (state == 1 and series[i] > series[ref]) or (state == -1 and series[i] < series[ref]):
            ref = i
            continue
        d = series[i] - series[ref]
        if abs(d) >= threshold:
            if qualifies is None or qualifies(i, ref):
                out.append(i)
            state, ref = (1 if d > 0 else -1), i
    return out


def worst_window(idx: list[int], fps: float) -> tuple[int, list[int]]:
    """Most transitions in any one-second window, and the seconds (int) where the limit is broken."""
    if not idx:
        return 0, []
    a = np.asarray(idx)
    counts = np.searchsorted(a, a + round(fps)) - np.arange(len(a))
    bad = sorted({int(i // fps) for i, c in zip(a, counts) if c > MAX_TRANSITIONS_PER_S})
    return int(counts.max()), bad


def _linear(c: np.ndarray) -> np.ndarray:
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def check_frames(frames: np.ndarray, fps: float) -> dict[str, Any]:
    """``frames``: uint8 or float array (n, h, w, 3) in sRGB. Returns the verdict and the worst numbers."""
    f = frames.astype(np.float32) / (255.0 if frames.dtype == np.uint8 else 1.0)
    lin = _linear(f)
    lum = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    red = np.clip(lin[..., 0] - lin[..., 1] - lin[..., 2], 0, None) * 320
    ratio = f[..., 0] / (f.sum(-1) + 1e-6)
    h, w = f.shape[1] // 2, f.shape[2] // 2
    areas = [(slice(None), slice(None)), (slice(0, h), slice(0, w)), (slice(0, h), slice(w, None)),
             (slice(h, None), slice(0, w)), (slice(h, None), slice(w, None))]
    gen_max = red_max = 0
    gen_bad: set[int] = set()
    red_bad: set[int] = set()
    for ys, xs in areas:
        s = lum[:, ys, xs].mean((1, 2))
        r = red[:, ys, xs].mean((1, 2))
        q = ratio[:, ys, xs].mean((1, 2))
        g = transitions(s, qualifies=lambda i, j, s=s: min(s[i], s[j]) < GENERAL_DARK_MAX)
        rr = transitions(r, threshold=RED_DELTA, qualifies=lambda i, j, q=q: q[i] >= RED_RATIO or q[j] >= RED_RATIO)
        m, b = worst_window(g, fps); gen_max = max(gen_max, m); gen_bad.update(b)
        m, b = worst_window(rr, fps); red_max = max(red_max, m); red_bad.update(b)
    return {"frames": len(f), "fps": fps,
            "max_general_transitions_per_s": gen_max, "general_fail_seconds": sorted(gen_bad),
            "max_red_transitions_per_s": red_max, "red_fail_seconds": sorted(red_bad),
            "verdict": "PASS" if not gen_bad and not red_bad else "FAIL"}


def check_video(path: str) -> dict[str, Any]:
    """Decode ``path`` with ffmpeg at its own frame rate and run :func:`check_frames`."""
    rate = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=r_frame_rate",
                           "-of", "csv=p=0", path], capture_output=True, text=True, check=True).stdout.strip()
    num, den = rate.split("/")
    fps = float(num) / float(den)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-an", "-sn", "-vf", f"scale={W}:{H}:flags=area",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    return {"file": path, **check_frames(frames, fps)}


if __name__ == "__main__":
    import json
    import sys

    for p in sys.argv[1:]:
        print(json.dumps(check_video(p)), flush=True)
