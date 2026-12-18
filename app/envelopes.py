from __future__ import annotations

from pathlib import Path
from typing import Any

MELODIC_SOURCES = ('guitar', 'piano', 'other')


def compute_envelope(path: Path, fps: float = 24.0, attack: float = 0.5, release: float = 0.15) -> tuple[list[float], float]:
    import numpy as np
    import soundfile as sf

    info = sf.info(str(path))
    hop = max(1, int(round(info.samplerate / fps)))
    rate = info.samplerate / hop
    values = [float(np.sqrt(np.mean(np.square(b)))) for b in sf.blocks(str(path), blocksize=hop, always_2d=True)]
    arr = np.asarray(values, dtype=float)
    ref = float(np.percentile(arr, 95)) if arr.size else 0.0
    norm = np.clip(arr / ref, 0.0, 1.0) if ref > 1e-9 else np.zeros_like(arr)
    out: list[float] = []
    y = 0.0
    for x in norm:
        y += (attack if x > y else release) * (x - y)
        out.append(round(float(y), 4))
    return out, rate


def compute_envelopes(stems: dict[str, Path], fps: float = 24.0) -> dict[str, Any]:
    series: dict[str, list[float]] = {}
    rate = fps
    for name, path in stems.items():
        series[name], rate = compute_envelope(Path(path), fps)
    result = {c: series[c] for c in ('vocals', 'drums', 'bass') if c in series}
    melodic = [series[n] for n in MELODIC_SOURCES if n in series]
    if melodic:
        length = min(len(m) for m in melodic)
        result['melodic'] = [max(m[i] for m in melodic) for i in range(length)]
    return {'rate': round(rate, 4), 'stems': result}
