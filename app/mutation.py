from __future__ import annotations

import hashlib
import json
import secrets
from pathlib import Path

import numpy as np
import soundfile as sf

FADE_SECONDS = 0.008


def _name_seed(name: str) -> int:
    return int.from_bytes(hashlib.sha256(name.encode("utf-8")).digest()[:4], "big")


def _peak_safe(audio: np.ndarray, ceiling: float = 0.98) -> np.ndarray:
    peak = float(np.max(np.abs(audio))) if audio.size else 0.0
    if peak > ceiling:
        audio = audio * (ceiling / peak)
    return audio


def render_variation(
    stems: list[tuple[str, Path]],
    bpm: float,
    total_frames: int,
    samplerate: int,
    grid_beats: int,
    strength: int,
    seed: int,
    locked: set[str],
    output: Path,
) -> dict:
    """Arrange beat-aligned slices into a deterministic alternate version."""
    beat_seconds = 60.0 / max(bpm, 40.0)
    segment_frames = max(1, int(round(beat_seconds * grid_beats * samplerate)))
    segment_count = max(1, int(np.ceil(total_frames / segment_frames)))
    rng = np.random.default_rng(seed)

    order = np.arange(segment_count)
    if strength > 0:
        changed = max(1, int(round(segment_count * strength / 100.0)))
        slots = rng.choice(segment_count, size=changed, replace=False)
        replacements = rng.choice(segment_count, size=changed, replace=True)
        order[slots] = replacements

    handles = [(name, sf.SoundFile(path)) for name, path in stems]
    channels = handles[0][1].channels
    fade_frames = min(int(FADE_SECONDS * samplerate), max(1, segment_frames // 8))
    fade_in = np.linspace(0.0, 1.0, fade_frames, dtype=np.float32)[:, None]
    fade_out = fade_in[::-1]

    per_stem = {}
    for name, _ in handles:
        stem_rng = np.random.default_rng(seed ^ _name_seed(name))
        per_stem[name] = {
            "stem_rng": stem_rng,
            "gain_db": float(stem_rng.uniform(-3.0, 3.0) * strength / 100.0),
            "reverse_rate": strength / 360.0,
            "drop_rate": max(0.0, (strength - 65.0) / 500.0),
        }

    output.parent.mkdir(parents=True, exist_ok=True)
    written = 0
    with sf.SoundFile(
        output,
        mode="w",
        samplerate=samplerate,
        channels=channels,
        subtype="PCM_16",
    ) as out:
        for slot in order:
            start = int(slot) * segment_frames
            frames = min(segment_frames, total_frames - start)
            if frames <= 0:
                continue

            mix = np.zeros((frames, channels), dtype=np.float32)
            for name, handle in handles:
                handle.seek(start)
                chunk = handle.read(frames=frames, dtype="float32", always_2d=True)
                if chunk.shape[0] < frames:
                    chunk = np.pad(chunk, ((0, frames - chunk.shape[0]), (0, 0)))

                info = per_stem[name]
                if name not in locked:
                    if info["stem_rng"].random() < info["reverse_rate"]:
                        chunk = chunk[::-1].copy()
                    if info["stem_rng"].random() < info["drop_rate"]:
                        chunk.fill(0.0)
                    chunk *= 10.0 ** (info["gain_db"] / 20.0)

                mix += chunk.astype(np.float32, copy=False)

            if fade_frames > 1:
                mix[:fade_frames] *= fade_in
                mix[-fade_frames:] *= fade_out
            out.write(_peak_safe(mix))
            written += frames

    for _, handle in handles:
        handle.close()

    recipe = {
        "seed": seed,
        "bpm": round(float(bpm), 2),
        "grid_beats": grid_beats,
        "strength": strength,
        "locked": sorted(locked),
        "segments": [int(v) for v in order],
        "duration": round(written / samplerate, 3),
    }
    output.with_suffix(".json").write_text(json.dumps(recipe, indent=2), encoding="utf-8")
    return recipe


def new_seed() -> int:
    return secrets.randbits(32)
