from __future__ import annotations

from typing import Any

TOL = 0.12
LAYER_ORDER = ['titles', 'lyrics', 'effects', 'characters', 'scenes', 'background', 'audio']
MODES = {'scenes': 'SEQUENTIAL', 'background': 'SEQUENTIAL', 'audio': 'AUDIO', 'effects': 'EFFECT'}


def _clip(cid: str, kind: str, start: float, end: float, **extra: Any) -> dict[str, Any]:
    clip = {
        'clip_id': cid, 'kind': kind, 'timeline_range': [round(start, 3), round(end, 3)],
        'transform': {'x': 0, 'y': 0, 'scale': 1.0, 'rotation': 0}, 'opacity': 1.0,
        'effects': [], 'metadata': {},
    }
    clip.update(extra)
    return clip


def storyboard_to_composition(storyboard: dict[str, Any], lyrics: dict[str, Any], stems: dict[str, str] | None = None,
                              style_id: str | None = None, width: int = 1920, height: int = 1080, fps: int = 30,
                              title_seconds: float = 3.0) -> dict[str, Any]:
    duration = float(lyrics['duration'])
    layers = {n: {'id': n, 'name': n.title(), 'mode': MODES.get(n, 'ABSOLUTE'), 'clips': []} for n in LAYER_ORDER}
    layers['titles']['clips'].append(_clip('title_001', 'text', 0.0, min(title_seconds, duration),
                                           text=storyboard.get('title', lyrics.get('title', ''))))
    layers['background']['clips'].append(_clip('bg_001', 'color', 0.0, duration, color='#08090c'))
    for scene in storyboard.get('scenes', []):
        meta = {k: scene.get(k) for k in ('section', 'shot_type', 'camera', 'lighting', 'transition', 'audio_event')}
        if scene.get('shots'):
            meta['shots'] = scene['shots']
        meta.update(look=scene.get('look'), director_id=scene.get('director_id'),
                    reference_sheet=scene.get('reference_sheet'), instrumental=scene.get('instrumental') is True)
        meta.update(scene_id=scene['id'], lyric_line_ids=scene.get('lyric_line_ids', []))
        layers['scenes']['clips'].append(_clip(
            f"clip_{scene['id']}", 'scene', scene['start'], scene['end'], asset_id=scene['id'],
            prompt=scene.get('image_prompt', ''), negative_prompt=scene.get('negative_prompt', ''),
            description=scene.get('description', ''), metadata=meta))
    if storyboard['scenes'] and storyboard['scenes'][-1].get('transition') == 'hard black':
        layers['effects']['clips'].append(_clip('end_black', 'color', max(0, duration - 1 / fps),
                                               duration, color='#000000', audio_fade_seconds=0.2))
    for line in lyrics.get('lines', []):
        layers['lyrics']['clips'].append(_clip(f"clip_{line['id']}", 'text', line['start'], line['end'],
                                               text=line['text'], metadata={'line_id': line['id']}))
    for name, path in sorted((stems or {}).items()):
        layers['audio']['clips'].append(_clip(f'audio_{name}', 'audio', 0.0, duration, asset_path=path,
                                              metadata={'stem': name}))
    return {
        'schema_version': '1.0', 'composition_id': 'comp_main', 'project_id': lyrics.get('project_id', ''),
        'style_id': style_id, 'canvas': {'width': width, 'height': height, 'fps': fps},
        'duration': duration, 'layers': [layers[n] for n in LAYER_ORDER],
    }


def validate_composition(comp: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    duration = float(comp.get('duration', 0))
    ids = [layer.get('id') for layer in comp.get('layers', [])]
    if ids != LAYER_ORDER:
        errors.append(f'Layers must be exactly {LAYER_ORDER} in that order')
    seen: set[str] = set()
    for layer in comp.get('layers', []):
        prev_end = 0.0
        clips = layer.get('clips', [])
        ordered = sorted(clips, key=lambda c: c['timeline_range'][0]) if layer.get('mode') == 'SEQUENTIAL' else clips
        for clip in ordered:
            cid = clip.get('clip_id', '?')
            if cid in seen:
                errors.append(f'{cid}: duplicate clip id')
            seen.add(cid)
            start, end = clip['timeline_range']
            if start < 0 or end <= start or end > duration + TOL:
                errors.append(f'{cid}: invalid or out-of-range timeline_range')
            if layer.get('mode') == 'SEQUENTIAL':
                if start < prev_end - TOL:
                    errors.append(f"{cid}: overlaps previous clip in sequential layer {layer['id']}")
                prev_end = max(prev_end, end)
    return errors
