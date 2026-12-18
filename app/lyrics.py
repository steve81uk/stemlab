from __future__ import annotations

from pathlib import Path
from typing import Any

SENTENCE_END = ('.', '!', '?')


def _fill_missing(words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = [dict(w) for w in words]
    for i, w in enumerate(out):
        if w.get('start') is None or w.get('end') is None:
            prev_end = out[i - 1]['end'] if i and out[i - 1].get('end') is not None else 0.0
            nxt = next((x['start'] for x in out[i + 1:] if x.get('start') is not None), prev_end)
            w['start'] = prev_end if w.get('start') is None else w['start']
            w['end'] = max(nxt, w['start'] + 0.05) if w.get('end') is None else w['end']
            w['score'] = 0.0
        w['score'] = float(w.get('score', 1.0) or 0.0)
        w['start'] = round(float(w['start']), 3)
        w['end'] = round(max(float(w['end']), w['start'] + 0.01), 3)
    return out


def group_words(words: list[dict[str, Any]], max_gap: float = 0.8, max_words: int = 10) -> list[list[dict[str, Any]]]:
    lines: list[list[dict[str, Any]]] = []
    cur: list[dict[str, Any]] = []
    for w in sorted(_fill_missing(words), key=lambda x: x['start']):
        if cur and (
            w['start'] - cur[-1]['end'] > max_gap
            or len(cur) >= max_words
            or cur[-1]['word'].rstrip().endswith(SENTENCE_END)
        ):
            lines.append(cur)
            cur = []
        cur.append(w)
    if cur:
        lines.append(cur)
    return lines


def build_lyrics(project_id: str, title: str, words: list[dict[str, Any]], language: str = 'en',
                 duration: float = 0.0, bpm: float = 0.0, key: str = '') -> dict[str, Any]:
    grouped = group_words(words)
    lines = []
    for i, ws in enumerate(grouped, start=1):
        lines.append({
            'id': f'L{i:03d}',
            'start': ws[0]['start'],
            'end': ws[-1]['end'],
            'text': ' '.join(w['word'].strip() for w in ws),
            'words': [{'word': w['word'].strip(), 'start': w['start'], 'end': w['end'], 'score': round(w['score'], 3)} for w in ws],
        })
    last_end = lines[-1]['end'] if lines else 0.0
    sections: list[dict[str, Any]] = []
    for line in lines:
        if sections and line['start'] - sections[-1]['end'] <= 6.0:
            sections[-1]['end'] = line['end']
        else:
            sections.append({'name': f'part-{len(sections) + 1}', 'start': line['start'], 'end': line['end']})
    return {
        'schema_version': '1.0', 'project_id': project_id, 'title': title, 'language': language,
        'duration': round(max(float(duration or 0.0), last_end), 3), 'bpm': bpm, 'key': key,
        'sections': sections, 'lines': lines,
    }


def align_with_whisperx(audio_path: Path, language: str = 'en', model: str = 'small', device: str = 'cpu') -> list[dict[str, Any]]:
    try:
        import whisperx
    except ImportError as exc:
        raise RuntimeError('Install extras first: pip install -r requirements-lyrics.txt') from exc
    audio = whisperx.load_audio(str(audio_path))
    asr = whisperx.load_model(model, device, compute_type='int8', language=language)
    result = asr.transcribe(audio, batch_size=8)
    align_model, meta = whisperx.load_align_model(language_code=language, device=device)
    aligned = whisperx.align(result['segments'], align_model, meta, audio, device, return_char_alignments=False)
    return [{'word': w['word'], 'start': w.get('start'), 'end': w.get('end'), 'score': w.get('score', 0.0)}
            for w in aligned.get('word_segments', [])]


def align_known_text(audio_path: Path, text: str, language: str = 'en', model: str = 'base') -> list[dict[str, Any]]:
    try:
        import stable_whisper
    except ImportError as exc:
        raise RuntimeError('Install extras first: pip install -r requirements-lyrics.txt') from exc
    result = stable_whisper.load_model(model).align(str(audio_path), text, language=language)
    return [{'word': w.word, 'start': w.start, 'end': w.end, 'score': getattr(w, 'probability', 1.0)}
            for seg in result.segments for w in seg.words]
