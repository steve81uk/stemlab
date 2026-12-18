from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str) -> list[dict]:
    return yaml.safe_load((ROOT / 'presets' / name).read_text(encoding='utf-8'))


def load_styles() -> list[dict]:
    return _load('styles.yaml')


def load_directors() -> list[dict]:
    return _load('directors.yaml')
