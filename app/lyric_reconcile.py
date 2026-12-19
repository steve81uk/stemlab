"""Fall back to a reference timing for lyric lines the forced aligner is unsure of.

A line moves to its reference start when its mean word score is below ``min_score`` and its
aligned start differs from the reference by more than ``max_diff`` seconds. The line keeps its
aligned word rhythm, squeezed if it would run into the next line; the line before is scaled to
end just ahead of it. Moved lines and words get ``timing_source = "reference"``. A move with no
room is skipped and reported. Lines are dicts with ``start``, ``end`` and ``words``
(``start``, ``end``, ``score``).
"""
from __future__ import annotations

import statistics
from typing import Any

GAP_S = 0.02


def _mean_score(line: dict[str, Any]) -> float:
    return statistics.mean(w.get("score", 1.0) for w in line["words"])


def _scale(words: list[dict[str, Any]], old0: float, new0: float, k: float) -> None:
    for w in words:
        w["start"] = round(new0 + (w["start"] - old0) * k, 3)
        w["end"] = round(new0 + (w["end"] - old0) * k, 3)


def reconcile(lines: list[dict[str, Any]], ref_starts: list[float | None], *, min_score: float = 0.45,
              max_diff: float = 0.5) -> dict[str, Any]:
    """Edit ``lines`` in place. Returns ``{"moved": [(index, old_start, new_start, score)], "skipped": [...]}``."""
    if len(ref_starts) != len(lines):
        raise ValueError("ref_starts must have one entry per line")

    def wants(i: int) -> bool:
        r, line = ref_starts[i], lines[i]
        return bool(r is not None and line["words"] and abs(line["start"] - r) > max_diff
                    and _mean_score(line) < min_score)

    todo = {i for i in range(len(lines)) if wants(i)}
    moved, skipped = [], []
    for i in sorted(todo):
        line, r = lines[i], ref_starts[i]
        dur = line["end"] - line["start"]
        nxt = next((ref_starts[k] for k in range(i + 1, len(lines)) if ref_starts[k] is not None), None)
        if i + 1 < len(lines) and lines[i + 1]["words"] and i + 1 not in todo:
            nxt = lines[i + 1]["start"] if nxt is None else min(nxt, lines[i + 1]["start"])
        end = r + dur if nxt is None else min(r + dur, nxt - 0.05)
        if end - r < min(dur, 0.12 * len(line["words"])):
            skipped.append((i, "no room after the reference start"))
            continue
        if i and lines[i - 1]["words"] and lines[i - 1]["end"] > r - GAP_S:
            prev = lines[i - 1]
            room = r - GAP_S - prev["start"]
            if room < 0.12 * len(prev["words"]):
                skipped.append((i, "no room before the reference start"))
                continue
            _scale(prev["words"], prev["start"], prev["start"], room / (prev["end"] - prev["start"]))
            prev["end"] = prev["words"][-1]["end"]
        old = line["start"]
        _scale(line["words"], old, r, (end - r) / dur if dur > 0 else 1.0)
        for w in line["words"]:
            w["timing_source"] = "reference"
        line["start"], line["end"], line["timing_source"] = line["words"][0]["start"], line["words"][-1]["end"], "reference"
        moved.append((i, round(old, 3), round(r, 3), round(_mean_score(line), 3)))
    return {"moved": moved, "skipped": skipped}
