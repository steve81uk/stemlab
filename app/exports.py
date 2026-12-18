from __future__ import annotations


def _stamp(seconds: float, sep: str) -> str:
    ms = int(round(max(seconds, 0.0) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f'{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}'


def to_srt(lyrics: dict) -> str:
    blocks = []
    for i, line in enumerate(lyrics.get('lines', []), start=1):
        blocks.append(f"{i}\n{_stamp(line['start'], ',')} --> {_stamp(line['end'], ',')}\n{line['text']}\n")
    return '\n'.join(blocks)


def to_vtt(lyrics: dict) -> str:
    blocks = ['WEBVTT\n']
    for line in lyrics.get('lines', []):
        blocks.append(f"{line['id']}\n{_stamp(line['start'], '.')} --> {_stamp(line['end'], '.')}\n{line['text']}\n")
    return '\n'.join(blocks)
