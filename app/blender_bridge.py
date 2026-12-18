from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'blender' / 'stemlab_rig.py'

# First keyword match wins, so specific phrases come before general ones.
SHOTS = [
    ('extreme wide', 18, 18.0, 1.0), ('extreme close', 135, 2.4, 1.8),
    ('medium close', 50, 4.5, 1.5), ('close', 85, 3.0, 1.75),
    ('medium', 35, 7.0, 1.2), ('wide', 24, 12.0, 1.0),
]


def shot_camera(shot_type: str | None) -> dict[str, float]:
    text = (shot_type or '').lower()
    for keyword, focal, distance, aim in SHOTS:
        if keyword in text:
            break
    else:
        focal, distance, aim = 35, 7.0, 1.2
    return {'focal': focal, 'distance': distance, 'aim_z': aim,
            'frame_height': distance * 36 / focal * 9 / 16}


def _frame(seconds: float, fps: float) -> int:
    return 1 + int(round(seconds * fps))


def build_job(composition: dict[str, Any], lyrics: dict[str, Any], envelopes: dict[str, Any],
              style: dict[str, Any] | None = None, fps: int = 24, resolution: tuple[int, int] = (1920, 1080),
              audio_path: str | None = None) -> dict[str, Any]:
    scenes_layer = next(layer for layer in composition['layers'] if layer['id'] == 'scenes')
    scenes = []
    for clip in scenes_layer['clips']:
        start, end = clip['timeline_range']
        meta = clip.get('metadata', {})
        scenes.append({
            'id': meta.get('scene_id', clip['clip_id']), 'start': start, 'end': end,
            'frame': _frame(start, fps), 'end_frame': _frame(end, fps),
            'shot_type': meta.get('shot_type'), 'camera_note': meta.get('camera'),
            'instrumental': meta.get('instrumental', False),
            **{key: meta.get(key) for key in ('look', 'director_id', 'reference_sheet')},
            **shot_camera(meta.get('shot_type')),
        })
    end_black = next((clip for layer in composition['layers'] if layer['id'] == 'effects'
                      for clip in layer['clips'] if clip['clip_id'] == 'end_black'), None)
    duration = float(composition['duration'])
    return {
        'schema_version': '1.0', 'project_id': composition.get('project_id', ''), 'rig': 'marionette',
        'fps': fps, 'frames': _frame(duration, fps) - 1, 'duration': duration,
        'black_frame': _frame(duration, fps) - 1 if end_black else None,
        'audio_fade_seconds': end_black['audio_fade_seconds'] if end_black else 0,
        'resolution': list(resolution), 'audio_path': audio_path,
        'style': {'id': style['id'], 'name': style['name']} if style else None,
        'envelopes': envelopes, 'scenes': scenes,
        'lyrics': [{'id': l['id'], 'frame': _frame(l['start'], fps), 'text': l['text']} for l in lyrics.get('lines', [])],
    }


def blender_command(blender_bin: str, job_path: Path, save: Path | None = None, render: Path | None = None,
                    stride: int = 2) -> list[str]:
    cmd = [blender_bin, '-b', '--python-exit-code', '1', '-P', str(SCRIPT), '--', str(job_path), '--stride', str(stride)]
    if save:
        cmd += ['--save', str(save)]
    if render:
        cmd += ['--render', str(render)]
    return cmd


if __name__ == '__main__':
    print(json.dumps(blender_command(sys.argv[1] if len(sys.argv) > 1 else 'blender', Path('blender_job.json'))))
