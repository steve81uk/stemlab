"""Stamp known lyric text onto a vocals stem with CTC forced alignment.

Uses torchaudio's MMS_FA pipeline (installed with demucs' torch/torchaudio), so no
whisper model or extra package is needed. Because the words are known, the result keeps
the lyric sheet's exact wording; a star token between lines absorbs ad-libs and unsung
material. The model (~1.2 GB) is downloaded on first use into TORCH_HOME.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

SAMPLE_CHUNK_S = 30


def normalise(word: str) -> str:
    """Lowercase a-z and apostrophes only; the MMS_FA dictionary has nothing else."""
    w = word.lower().replace('\u2019', "'")
    return re.sub(r"[^a-z']", '', w).strip("'")


def parse_lyric_text(text: str) -> list[dict[str, Any]]:
    """Split a lyric sheet into sung lines; [Section] headers become the section name."""
    lines: list[dict[str, Any]] = []
    section = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith('[') and line.endswith(']'):
            section = line[1:-1].split(':')[0].split('\u2013')[0].strip() or None
            continue
        if any(normalise(w) for w in line.split()):
            lines.append({'text': line, 'section': section})
    return lines


def build_transcript(lines: list[dict[str, Any]]) -> tuple[list[str], list[tuple[int, str] | None]]:
    """Tokens for the aligner, with '*' between lines, and which (line, word) each token is."""
    tokens: list[str] = []
    index: list[tuple[int, str] | None] = []
    for li, line in enumerate(lines):
        tokens.append('*')
        index.append(None)
        for word in line['text'].split():
            n = normalise(word)
            if n:
                tokens.append(n)
                index.append((li, word))
    tokens.append('*')
    index.append(None)
    return tokens, index


def align_lyric_text(audio_path: Path, text: str) -> list[dict[str, Any]]:
    """Return [{'word', 'start', 'end', 'score', 'line', 'section'}] for every sung word."""
    try:
        import soundfile as sf
        import torch
        import torchaudio
        from torchaudio.pipelines import MMS_FA as bundle
    except ImportError as exc:  # pragma: no cover - torch ships with demucs
        raise RuntimeError('torch and torchaudio are required for forced alignment') from exc
    lines = parse_lyric_text(text)
    if not lines:
        raise ValueError('No sung lines found in the lyric text')
    tokens, index = build_transcript(lines)
    data, sr = sf.read(str(audio_path), dtype='float32', always_2d=True)
    wav = torch.from_numpy(data.T.copy()).mean(0, keepdim=True)
    wav = torchaudio.functional.resample(wav, sr, bundle.sample_rate)
    model = bundle.get_model(with_star=True).eval()
    chunk = SAMPLE_CHUNK_S * bundle.sample_rate
    emissions = []
    with torch.inference_mode():
        for i in range(0, wav.shape[1], chunk):
            seg = wav[:, i:i + chunk]
            if seg.shape[1] >= 400:
                emissions.append(model(seg)[0])
    emission = torch.cat(emissions, 1)
    seconds_per_frame = wav.shape[1] / emission.shape[1] / bundle.sample_rate
    spans = bundle.get_aligner()(emission[0], bundle.get_tokenizer()(tokens))
    words = []
    for span, ref in zip(spans, index):
        if ref is None:
            continue
        li, word = ref
        frames = sum(len(t) for t in span)
        words.append({
            'word': word,
            'start': round(span[0].start * seconds_per_frame, 3),
            'end': round(span[-1].end * seconds_per_frame, 3),
            'score': round(float(sum(t.score * len(t) for t in span) / frames), 3),
            'line': li,
            'section': lines[li].get('section'),
        })
    return words
