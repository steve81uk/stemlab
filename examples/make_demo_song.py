"""Synthesise a 64-second demo song with known structure, as a mix plus four stems.

120 BPM, A minor (Am Am Dm E, the E chord's G# only fits A minor), 32 bars: intro (drums, bass) /
verse (adds keys and a voice) / chorus (new chords,
busier hats, louder) / verse again. Because the answer is known, it tests song.json end to end and
gives the viewer something to play without any copyrighted audio.

    python examples/make_demo_song.py OUT_DIR
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 22050
BPM = 120
BEAT = 60 / BPM
BARS = 32
LEN = int(BARS * 4 * BEAT * SR)
A4 = 440.0

# (bar range, chord roots as semitones from A, section)
VERSE = [0, 0, 0, 0, 5, 5, 7, 7]            # Am Am Am Am Dm Dm E E
CHORUS = [-4, -4, -2, -2, 0, 0, 7, 7]       # F F G G Am Am E E
MINOR = {0, 5}                              # A and D chords are minor, the rest major
PLAN = ['intro'] * 8 + ['verse'] * 8 + ['chorus'] * 8 + ['verse'] * 8
LYRICS = {'verse': ['the lamp is on', 'the street is wet', 'who took the case', 'the wolf will know'],
          'chorus': ['case file open', 'nobody sleeps', 'follow the bass', 'home before dawn']}
MELODY = {'verse': [0, 3, 7, 3, 5, 3, 0, -2], 'chorus': [7, 8, 7, 5, 3, 5, 7, 12]}


def hz(semi: float, octave: float = 0) -> float:
    return A4 * 2 ** ((semi + 12 * octave) / 12)


def env(n: int, attack: float, decay: float) -> np.ndarray:
    t = np.arange(n) / SR
    return np.minimum(1, t / max(attack, 1e-4)) * np.exp(-t / decay)


def place(buf: np.ndarray, start: float, sig: np.ndarray) -> None:
    i = int(start * SR)
    j = min(len(buf), i + len(sig))
    if i < len(buf):
        buf[i:j] += sig[:j - i]


def build(out: Path) -> dict[str, Path]:
    rng = np.random.default_rng(1951)
    drums, bass, keys, vocals = (np.zeros(LEN) for _ in range(4))
    for bar, part in enumerate(PLAN):
        t0 = bar * 4 * BEAT
        roots = CHORUS if part == 'chorus' else VERSE
        root = roots[bar % 8]
        loud = 1.25 if part == 'chorus' else 1.0
        for b in range(4):
            tb = t0 + b * BEAT
            n = int(0.35 * SR)
            t = np.arange(n) / SR
            kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-t * 30)) * t) * env(n, 0.002, 0.12)
            place(drums, tb, 0.9 * loud * kick)
            if b in (1, 3):
                m = int(0.2 * SR)
                snare = rng.standard_normal(m) * env(m, 0.001, 0.06) * 0.45 * loud
                place(drums, tb, snare)
            for h in range(4 if part == 'chorus' else 2):
                k = int(0.05 * SR)
                hat = np.diff(rng.standard_normal(k + 1)) * env(k, 0.0005, 0.012) * 0.18
                place(drums, tb + h * BEAT / (4 if part == 'chorus' else 2), hat)
            m = int(BEAT * 0.9 * SR)
            t = np.arange(m) / SR
            f = hz(root - 12 if root > 4 else root, -2)
            place(bass, tb, 0.5 * loud * np.tanh(2 * np.sin(2 * np.pi * f * t)) * env(m, 0.005, 0.4))
        if part != 'intro':
            m = int(4 * BEAT * SR)
            t = np.arange(m) / SR
            chord = sum(np.sin(2 * np.pi * hz(root + iv, -1) * t) for iv in (0, 3 if root % 12 in MINOR else 4, 7))
            place(keys, t0, 0.12 * loud * chord * env(m, 0.02, 2.5))
            notes = MELODY['chorus' if part == 'chorus' else 'verse']
            for q in range(2):
                note = notes[(bar % 4) * 2 + q]
                m = int(2 * BEAT * 0.95 * SR)
                t = np.arange(m) / SR
                f = hz(note, 0) * (1 + 0.006 * np.sin(2 * np.pi * 5.5 * t))
                voice = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)
                place(vocals, t0 + q * 2 * BEAT, 0.22 * loud * voice * env(m, 0.06, 1.2))
    out.mkdir(parents=True, exist_ok=True)
    stems_dir = out / 'stems'
    stems_dir.mkdir(exist_ok=True)
    paths = {}
    for name, sig in (('drums', drums), ('bass', bass), ('piano', keys), ('vocals', vocals)):
        paths[name] = stems_dir / f'{name}.wav'
        sf.write(paths[name], sig.astype(np.float32), SR)
    mix = drums + bass + keys + vocals
    mix = mix / (np.abs(mix).max() + 1e-9) * 0.9
    paths['mix'] = out / 'demo_song.wav'
    sf.write(paths['mix'], mix.astype(np.float32), SR)
    paths['lyrics'] = out / 'lyrics.json'
    paths['lyrics'].write_text(json.dumps(lyrics()), encoding='utf-8')
    return paths


def lyrics() -> dict:
    """One line per two bars, one word per beat, in the same lyrics.json shape StemLab writes."""
    lines = []
    for bar in range(0, len(PLAN), 2):
        part = PLAN[bar]
        if part == 'intro':
            continue
        text = LYRICS[part][(bar % 8) // 2]
        t0 = bar * 4 * BEAT
        words = [{'word': w, 'start': round(t0 + i * 2 * BEAT, 3), 'end': round(t0 + (i * 2 + 1.8) * BEAT, 3), 'score': 1.0}
                 for i, w in enumerate(text.split())]
        lines.append({'id': f'L{len(lines) + 1:03d}', 'start': words[0]['start'], 'end': words[-1]['end'], 'text': text, 'words': words})
    return {'schema_version': '1.0', 'language': 'en', 'lines': lines}


if __name__ == '__main__':
    print(build(Path(sys.argv[1] if len(sys.argv) > 1 else 'demo_song')))
