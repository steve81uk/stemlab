"""Rebuild text jobs from the immutable alignment and measured local envelopes."""
import json
import re
from pathlib import Path

from app.blender_bridge import build_job
from app.composition import storyboard_to_composition, validate_composition
from app.storyboard import lint_storyboard, validate_storyboard

PACK = Path(__file__).resolve().parents[1] / 'builds/pendulum'


def read(name):
    return json.loads((PACK / (name + '.json')).read_text())


def write(name, data):
    text = json.dumps(data, indent=2, ensure_ascii=False)
    text = re.sub(r'\[\s*(?:[0-9.]+,\s*){100,}[0-9.]+\s*\]',
                  lambda m: json.dumps(json.loads(m[0]), separators=(',', ':')), text)
    assert json.loads(text) == data
    (PACK / (name + '.json')).write_text(text + '\n')


def main():
    lyrics, board, old = map(read, ('lyrics', 'storyboard', 'blender_job'))
    errors = validate_storyboard(board, lyrics)
    if errors:
        raise ValueError(errors)
    print(*lint_storyboard(board, lyrics), sep='\n')
    audio = next(l for l in read('composition')['layers'] if l['id'] == 'audio')
    stems = {c['metadata']['stem']: c['asset_path'] for c in audio['clips']}
    comp = storyboard_to_composition(board, lyrics, stems, old['style']['id'], fps=30)
    if validate_composition(comp):
        raise ValueError(validate_composition(comp))
    write('composition', comp)
    for name, size in [('blender_job', (1920,1080)), ('portrait_job', (1080,1920))]:
        job = build_job(comp, lyrics, old['envelopes'], old['style'], 30, size, old['audio_path'])
        write(name, job)


if __name__ == '__main__':
    main()
