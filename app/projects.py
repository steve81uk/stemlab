from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

DATA_DIR = Path(os.getenv('STEMLAB_DATA', Path(__file__).resolve().parent.parent / 'data')).resolve()
PROJECTS = DATA_DIR / 'projects'
OUTPUTS = DATA_DIR / 'outputs'
ID_RE = re.compile(r'^[a-f0-9]{32}$')
FILES = ('lyrics', 'ideas', 'storyboard', 'composition')


def project_dir(pid: str, create: bool = False) -> Path:
    if not ID_RE.match(pid):
        raise ValueError('Invalid project id')
    path = PROJECTS / pid
    if create:
        path.mkdir(parents=True, exist_ok=True)
    elif not path.exists():
        raise FileNotFoundError('Project not found')
    return path


def load(pid: str, name: str) -> dict[str, Any] | None:
    path = project_dir(pid, create=True) / f'{name}.json'
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else None


def save(pid: str, name: str, data: dict[str, Any], overwrite: bool = True) -> None:
    path = project_dir(pid, create=True) / f'{name}.json'
    if path.exists() and not overwrite:
        raise FileExistsError(f'{name}.json already exists; pass overwrite=true to replace it')
    path.write_text(json.dumps(data, indent=2), encoding='utf-8')


def find_stems(pid: str) -> dict[str, str]:
    root = OUTPUTS / pid
    stems: dict[str, str] = {}
    for wav in sorted(root.rglob('*.wav')) if root.exists() else []:
        if 'variations' not in wav.parts:
            stems[wav.stem.lower()] = wav.relative_to(DATA_DIR).as_posix()
    return stems


def brief(pid: str) -> dict[str, Any]:
    out: dict[str, Any] = {'project_id': pid, 'stems': find_stems(pid)}
    for name in FILES:
        out[name] = load(pid, name)
    out['next_step'] = next((n for n in FILES if out[n] is None), 'render')
    return out
