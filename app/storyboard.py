from __future__ import annotations

from typing import Any

TOLERANCE = 0.12


def validate_lyrics(lyrics: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    duration = float(lyrics.get("duration", 0))
    previous_end = 0.0
    seen: set[str] = set()

    for line in lyrics.get("lines", []):
        line_id = line.get("id", "")
        if line_id in seen:
            errors.append(f"Duplicate lyric line ID: {line_id}")
        seen.add(line_id)

        start = float(line.get("start", -1))
        end = float(line.get("end", -1))
        if start < 0 or end <= start:
            errors.append(f"{line_id}: invalid line timing")
        if end > duration + TOLERANCE:
            errors.append(f"{line_id}: ends beyond song duration")
        if start < previous_end - TOLERANCE:
            errors.append(f"{line_id}: overlaps the previous lyric line")
        previous_end = max(previous_end, end)

        for word in line.get("words", []):
            ws = float(word.get("start", -1))
            we = float(word.get("end", -1))
            if ws < start - TOLERANCE or we > end + TOLERANCE or we <= ws:
                errors.append(f"{line_id}: word timing outside its line: {word.get('word', '?')}")
    return errors


def validate_storyboard(storyboard: dict[str, Any], lyrics: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    lines = {line["id"]: line for line in lyrics.get("lines", [])}
    duration = float(lyrics.get("duration", 0))
    scenes = storyboard.get("scenes", [])

    if not scenes:
        return ["Storyboard has no scenes"]

    previous_end = 0.0
    for index, scene in enumerate(scenes):
        scene_id = scene.get("id", f"scene-{index}")
        start = float(scene.get("start", -1))
        end = float(scene.get("end", -1))

        if start < 0 or end <= start:
            errors.append(f"{scene_id}: invalid timing")
        if start < previous_end - TOLERANCE:
            errors.append(f"{scene_id}: overlaps the previous scene")
        if start > previous_end + TOLERANCE:
            errors.append(f"{scene_id}: leaves a timeline gap after {previous_end:.2f}s")
        if end > duration + TOLERANCE:
            errors.append(f"{scene_id}: ends beyond song duration")

        refs = scene.get("lyric_line_ids", [])
        if not refs and scene.get("instrumental") is not True:
            errors.append(f"{scene_id}: no lyric line reference")
        for ref in refs:
            if ref not in lines:
                errors.append(f"{scene_id}: unknown lyric line ID {ref}")

        cursor = start
        for child in scene.get("shots", []):
            if child["start"] != cursor or child["end"] <= cursor:
                errors.append(f"{scene_id}: invalid child shot boundary")
            cursor = child["end"]
        if scene.get("shots") and cursor != end:
            errors.append(f"{scene_id}: child shots do not cover parent")
        previous_end = max(previous_end, end)

    if abs(previous_end - duration) > TOLERANCE:
        errors.append(f"Storyboard ends at {previous_end:.2f}s but song lasts {duration:.2f}s")
    return errors


def lint_storyboard(storyboard: dict[str, Any], lyrics: dict[str, Any]) -> list[str]:
    """Return editorial suggestions separately from validation failures."""
    from app.presets import load_directors

    ranges = {p["id"]: p["shot_seconds"] for p in load_directors()}
    lines = {line["id"]: line for line in lyrics.get("lines", [])}
    warnings = []
    for scene in storyboard["scenes"]:
        sid = scene.get("id", "scene")
        start, end = float(scene["start"]), float(scene["end"])
        for ref in scene.get("lyric_line_ids", []):
            line = lines.get(ref)
            if line is None:
                continue  # Unknown IDs are validation errors.
            overlap = max(0, min(end, float(line["end"])) - max(start, float(line["start"])))
            if overlap < 0.25:
                warnings.append(f"{sid}: {ref} overlaps {overlap:.3f}s (<0.25s)")
        director = scene.get("director_id")
        if director in ranges:
            low, high = ranges[director]
            for child in scene.get("shots") or [scene]:
                duration = round(child["end"] - child["start"], 6)
                if not low <= duration <= high:
                    note = scene.get("duration_acknowledgement")
                    suffix = f" (acknowledged: {note})" if note else ""
                    warnings.append(f"{sid}: {duration:g}s outside {director} {low}–{high}s{suffix}")
    return warnings
