"""song.json: one analysis of a track that every engine can read (schema stemlab.song/1).

StemLab is the front of the music-video pipeline. Instead of each engine analysing the audio again,
StemLab writes one file with everything the picture can follow:

    tempo, key, beats, downbeats      the grid
    sections (A/B/C, repeats share a letter) and their energy
    frames: per-frame 0..1 channels   energy, bright, hue, kick, snare, hats, and per stem
                                      vocals, drums, bass, melodic (stems when present, estimates when not)
    onsets                            drum hits and mix onsets in seconds
    lyrics                            the lines and words from lyrics.json, when there is one

    python -m app.song track.wav --stems data/outputs/<job>/htdemucs_6s/track --lyrics lyrics.json --out song.json

Deterministic: the same audio gives the same file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import string
from pathlib import Path
from typing import Any

import numpy as np

SCHEMA = 'stemlab.song/1'
SR = 22050
HOP = 512
NOTES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
# Albrecht & Shanahan (2013) key profiles: they weight the third far more than Krumhansl's, which is
# what separates major from minor
MAJOR = np.array([0.238, 0.006, 0.111, 0.006, 0.137, 0.094, 0.016, 0.214, 0.009, 0.080, 0.008, 0.081])
MINOR = np.array([0.220, 0.006, 0.104, 0.123, 0.019, 0.103, 0.012, 0.214, 0.062, 0.022, 0.061, 0.052])
STEM_CHANNELS = {'vocals': ('vocals',), 'drums': ('drums',), 'bass': ('bass',),
                 'melodic': ('guitar', 'piano', 'other', 'keyboard', 'synth')}
CHANNELS = ('energy', 'bright', 'hue', 'kick', 'snare', 'hats', 'vocals', 'drums', 'bass', 'melodic')


def _load(path: Path) -> np.ndarray:
    import librosa
    y, _ = librosa.load(str(path), sr=SR, mono=True)
    return y


def _norm(x: np.ndarray, q: float = 98.0) -> np.ndarray:
    x = np.asarray(x, float)
    if not x.size:
        return x
    lo, hi = np.percentile(x, 5), np.percentile(x, q)
    return np.clip((x - lo) / max(1e-9, hi - lo), 0.0, 1.0)


def _envelope(x: np.ndarray, fps: float, attack_s: float, release_s: float) -> np.ndarray:
    a, r = np.exp(-1.0 / max(1e-6, attack_s * fps)), np.exp(-1.0 / max(1e-6, release_s * fps))
    out, v = np.zeros(len(x)), 0.0
    for i, s in enumerate(x):
        v = a * v + (1 - a) * s if s > v else r * v + (1 - r) * s
        out[i] = v
    return out


def _to_frames(feat: np.ndarray, n_frames: int, fps: float) -> np.ndarray:
    t_feat = np.arange(len(feat)) * HOP / SR
    return np.interp(np.arange(n_frames) / fps, t_feat, feat)


def _channel(feat: np.ndarray, n: int, fps: float, attack: float, release: float) -> list[float]:
    v = _norm(_envelope(_norm(_to_frames(feat, n, fps)), fps, attack, release))
    return [round(float(x), 3) for x in v]


def _band_onset(y: np.ndarray, lo: float, hi: float) -> np.ndarray:
    import librosa
    S = np.abs(librosa.stft(y, hop_length=HOP))
    freqs = librosa.fft_frequencies(sr=SR)
    band = S[(freqs >= lo) & (freqs < hi)]
    return librosa.onset.onset_strength(S=librosa.amplitude_to_db(band, ref=np.max), sr=SR, hop_length=HOP)


def _rms(y: np.ndarray) -> np.ndarray:
    import librosa
    return librosa.feature.rms(y=y, hop_length=HOP)[0]


def estimate_key(chroma: np.ndarray, bass_chroma: np.ndarray | None = None) -> dict[str, Any]:
    """Correlate the average chroma with every major and minor key profile.

    A minor and C major share every note, so the profile alone often cannot choose. The bass lands on
    the tonic more than anywhere else, so its share of each pitch class breaks the tie between tonics.
    It votes for a tonic only, never a mode: a distorted bass adds a fifth harmonic, the major third.
    """
    prof = chroma.mean(axis=1)
    bass = np.zeros(12)
    if bass_chroma is not None:
        b = bass_chroma.mean(axis=1)
        bass = b / (b.max() + 1e-9)
    scored = []
    for tonic in range(12):
        for mode, ref in (('major', MAJOR), ('minor', MINOR)):
            r = float(np.corrcoef(prof, np.roll(ref, tonic))[0, 1])
            scored.append((r + 0.35 * float(bass[tonic]), tonic, mode))
    scored.sort(reverse=True)
    best, second = scored[0], scored[1]
    return {'tonic': NOTES[best[1]], 'mode': best[2], 'name': f'{NOTES[best[1]]} {best[2]}',
            'confidence': round(min(1.0, max(0.0, best[0] - second[0]) * 5), 3)}


def downbeats_from(beats: np.ndarray, low_onset: np.ndarray, chroma: np.ndarray | None = None,
                   meter: int = 4) -> list[float]:
    """Pick the bar phase where the music most often lands: low-end attack plus harmonic change.

    Many songs put the kick on every beat, so the kick alone cannot find the one; chords usually
    change on it, so the change in harmony from the previous beat votes too.
    """
    if len(beats) < 2 * meter:
        return [round(float(b), 3) for b in beats[:1]]
    t_on = np.arange(len(low_onset)) * HOP / SR
    strength = _norm(np.interp(beats, t_on, low_onset))
    vote = strength.copy()
    if chroma is not None:
        import librosa
        frames = librosa.time_to_frames(beats, sr=SR, hop_length=HOP)
        sync = librosa.util.sync(chroma, frames, aggregate=np.median)[:, 1:len(beats) + 1]
        sync = sync / (np.linalg.norm(sync, axis=0, keepdims=True) + 1e-9)
        flux = np.concatenate([[0.0], 1 - np.sum(sync[:, 1:] * sync[:, :-1], axis=0)])[:len(beats)]
        vote = vote + 2 * _norm(flux)
    phase = int(np.argmax([vote[p::meter].mean() for p in range(meter)]))
    return [round(float(b), 3) for b in beats[phase::meter]]


def find_sections(y: np.ndarray, beats: np.ndarray, duration: float, downbeats: list[float]) -> list[dict[str, Any]]:
    """Song sections from a bar-by-bar novelty curve, with repeats sharing a letter.

    Each bar becomes a vector of harmony, timbre and loudness. A checkerboard kernel slid along the
    diagonal of the bar self-similarity matrix peaks where the music before a point differs from the
    music after it (Foote 2000), which follows sections rather than chord changes.
    """
    import librosa
    from scipy.signal import find_peaks
    bars = [b for b in downbeats if b < duration - 1.0]
    if len(bars) < 8:
        return [{'label': 'A', 'start': 0.0, 'end': round(duration, 3), 'energy': 1.0}]
    chroma = librosa.feature.chroma_cqt(y=y, sr=SR, hop_length=HOP)
    mfcc = librosa.feature.mfcc(y=y, sr=SR, hop_length=HOP, n_mfcc=13)[1:]
    rms = _rms(y)[None, :]
    n = min(chroma.shape[1], mfcc.shape[1], rms.shape[1])
    feat = np.vstack([chroma[:, :n], mfcc[:, :n] / (np.abs(mfcc).max() + 1e-9), 4 * rms[:, :n] / (rms.max() + 1e-9)])
    edges = librosa.time_to_frames(np.asarray(bars), sr=SR, hop_length=HOP)
    per_bar = librosa.util.sync(feat, list(edges) + [n], aggregate=np.mean)[:, 1:len(bars) + 1]
    per_bar = per_bar - per_bar.mean(axis=1, keepdims=True)
    per_bar /= np.linalg.norm(per_bar, axis=0, keepdims=True) + 1e-9
    ssm = per_bar.T @ per_bar
    w = 4 if len(bars) >= 16 else 2
    sign = np.sign(np.arange(-w, w) + 0.5)
    kernel = np.outer(sign, sign) * np.outer(np.hanning(2 * w), np.hanning(2 * w))
    padded = np.pad(ssm, w, mode='edge')
    novelty = np.array([float((padded[i:i + 2 * w, i:i + 2 * w] * kernel).sum()) for i in range(len(bars))])
    novelty = np.clip(novelty, 0, None)
    peaks, _ = find_peaks(novelty, distance=max(2, w), height=0.25 * (novelty.max() or 1))
    cuts = [0] + [int(p) for p in peaks if 0 < p < len(bars)] + [len(bars)]
    times = [0.0] + [float(bars[c]) for c in cuts[1:-1]] + [duration]
    sections, vecs = [], []
    for (ca, cb), (ta, tb) in zip(zip(cuts[:-1], cuts[1:]), zip(times[:-1], times[1:])):
        v = per_bar[:, ca:cb].mean(axis=1)
        vecs.append(v / (np.linalg.norm(v) + 1e-9))
        seg = y[int(ta * SR):int(tb * SR)]
        sections.append({'start': round(ta, 3), 'end': round(tb, 3), 'rms': float(np.sqrt(np.mean(seg ** 2))) if seg.size else 0.0})
    labels: list[str] = []
    for i, v in enumerate(vecs):
        match = next((labels[j] for j in range(i) if float(v @ vecs[j]) > 0.9), None)
        labels.append(match or string.ascii_uppercase[len(set(labels)) % 26])
    top = max(s['rms'] for s in sections) or 1.0
    return [{'label': lab, 'start': s['start'], 'end': s['end'], 'energy': round(s['rms'] / top, 3)}
            for lab, s in zip(labels, sections)]


def hue_per_beat(chroma: np.ndarray, beats: np.ndarray, n: int, fps: float) -> list[float]:
    """Dominant pitch class per beat as a position on the circle of fifths (0..1): chord colour.

    `chroma` is the chroma of the harmonic mix that build_song already computed for the key and the
    downbeats, so it is calculated once and shared.
    """
    tf = np.arange(chroma.shape[1]) * HOP / SR
    fifths = [(i * 7) % 12 for i in range(12)]
    hue = np.zeros(n)
    edges = list(beats) + [n / fps + 1]
    for a, b in zip(edges[:-1], edges[1:]):
        sel = (tf >= a) & (tf < b)
        if sel.any():
            hue[max(0, int(a * fps)):min(n, int(b * fps))] = fifths.index(int(np.argmax(chroma[:, sel].mean(1)))) / 12
    return [round(float(h), 4) for h in hue]


def tempo_from_beats(beats: np.ndarray, fallback: float) -> float:
    """Fit a line through every beat: each beat time snaps to a 23 ms frame, but the slope averages
    that out (librosa's own tempo grid steps about 2 BPM near 120)."""
    if len(beats) < 4:
        return round(float(fallback), 2)
    gaps = np.diff(beats)
    keep = np.abs(gaps - np.median(gaps)) < 0.25 * np.median(gaps)
    if keep.sum() < 3:
        return round(float(fallback), 2)
    idx = np.concatenate([[0], np.cumsum(np.round(gaps / np.median(gaps)))])
    slope = np.polyfit(idx, beats, 1)[0]
    return round(60.0 / float(slope), 2)


def metrical_level(mix_bpm: float, kick: np.ndarray) -> float:
    """Pick the tempo level the kick drum is playing. On a whole mix, librosa's tracker can lock onto a
    neighbouring level: double, or a 3:4, 2:3 or 4:5 pulse that 16th hats and arpeggios invite. The low band
    (30 to 150 Hz) carries far less of that, so when it has a clear pulse and disagrees, the kick wins. A kick
    that is faint or has no clear pulse (ambient, spoken word) leaves the mix's reading alone."""
    import librosa
    if kick.size < 8 or float(np.median(kick)) <= 0 or float(np.percentile(kick, 99)) < 4 * float(np.median(kick)):
        return mix_bpm
    kick_bpm = float(librosa.feature.tempo(onset_envelope=kick, sr=SR, hop_length=HOP)[0])
    if not 60 <= kick_bpm <= 200 or abs(kick_bpm / mix_bpm - 1) < 0.04:
        return mix_bpm
    return kick_bpm


def find_stems(stems_dir: Path | None) -> dict[str, Path]:
    if not stems_dir:
        return {}
    return {p.stem.lower(): p for p in sorted(Path(stems_dir).glob('*.wav'))}


def build_song(audio: Path, stems_dir: Path | None = None, lyrics: dict | None = None, fps: float = 30.0,
               title: str | None = None) -> dict[str, Any]:
    import librosa
    audio = Path(audio)
    y = _load(audio)
    duration = round(len(y) / SR, 3)
    n = max(1, int(round(duration * fps)))
    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=SR, hop_length=HOP)
    kick = _band_onset(y, 30, 150)
    level = metrical_level(float(np.atleast_1d(tempo)[0]), kick)
    if level != float(np.atleast_1d(tempo)[0]):   # same tracker and onsets, held to the kick's level
        tempo, beat_frames = librosa.beat.beat_track(y=y, sr=SR, hop_length=HOP, bpm=level)
    beats = librosa.frames_to_time(beat_frames, sr=SR, hop_length=HOP)
    harmonic_mix = librosa.effects.harmonic(y)  # drums smear noise across every pitch class
    chroma = librosa.feature.chroma_cqt(y=harmonic_mix, sr=SR, hop_length=HOP)
    downbeats = downbeats_from(beats, kick, chroma)
    stems = find_stems(stems_dir)
    loaded = {name: _load(path) for name, path in stems.items()}
    low = loaded.get('bass', y)
    bass_chroma = librosa.feature.chroma_cqt(y=low, sr=SR, hop_length=HOP, fmin=librosa.note_to_hz('C1'), n_octaves=3)

    ch: dict[str, list[float]] = {}
    estimated: list[str] = []
    ch['energy'] = _channel(_rms(y), n, fps, 0.4, 1.5)
    ch['bright'] = _channel(librosa.feature.spectral_centroid(y=y, sr=SR, hop_length=HOP)[0], n, fps, 0.3, 1.0)
    ch['hue'] = hue_per_beat(chroma, beats, n, fps)
    drum_src = loaded.get('drums', y)
    ch['kick'] = _channel(_band_onset(drum_src, 30, 150), n, fps, 0.01, 0.18)
    ch['snare'] = _channel(_band_onset(drum_src, 150, 2500), n, fps, 0.01, 0.15)
    ch['hats'] = _channel(_band_onset(drum_src, 6000, 11000), n, fps, 0.005, 0.08)
    harmonic = percussive = None
    for name, sources in STEM_CHANNELS.items():
        present = [loaded[s] for s in sources if s in loaded]
        if present:
            ch[name] = _channel(np.max([_rms(p) for p in present], axis=0), n, fps, 0.03, 0.4)
            continue
        if harmonic is None:
            harmonic, percussive = librosa.effects.hpss(y)
        estimated.append(name)
        if name == 'drums':
            ch[name] = _channel(_rms(percussive), n, fps, 0.01, 0.2)
        elif name == 'bass':
            ch[name] = _channel(_band_onset(y, 40, 200), n, fps, 0.03, 0.35)
        elif name == 'vocals':
            ch[name] = _channel(_rms(librosa.effects.preemphasis(harmonic)), n, fps, 0.05, 0.6)
        else:
            ch[name] = _channel(_rms(harmonic), n, fps, 0.05, 0.5)

    onset_env = librosa.onset.onset_strength(y=drum_src, sr=SR, hop_length=HOP)
    drum_hits = librosa.onset.onset_detect(onset_envelope=onset_env, sr=SR, hop_length=HOP, units='time')
    mix_hits = librosa.onset.onset_detect(y=y, sr=SR, hop_length=HOP, units='time')
    song: dict[str, Any] = {
        'schema': SCHEMA,
        'title': title or audio.stem,
        'source': {'file': audio.name, 'sha256': hashlib.sha256(audio.read_bytes()).hexdigest()},
        'duration': duration,
        'tempo': {'bpm': tempo_from_beats(beats, float(np.atleast_1d(tempo)[0])), 'meter': 4},
        'key': estimate_key(chroma, bass_chroma),
        'beats': [round(float(b), 3) for b in beats],
        'downbeats': downbeats,
        'sections': find_sections(y, beats, duration, downbeats),
        'frames': {'fps': fps, 'count': n, 'estimated': estimated, 'channels': ch},
        'onsets': {'drums': [round(float(t), 3) for t in drum_hits], 'mix': [round(float(t), 3) for t in mix_hits]},
        'stems': sorted(stems),
    }
    if lyrics:
        song['lyrics'] = {'language': lyrics.get('language', 'en'),
                          'lines': [{k: line[k] for k in ('id', 'start', 'end', 'text', 'words') if k in line}
                                    for line in lyrics.get('lines', [])]}
    return song


def validate_song(song: dict[str, Any]) -> list[str]:
    """Checks the schema cannot express: order, ranges and lengths."""
    errors: list[str] = []
    if song.get('schema') != SCHEMA:
        errors.append(f'schema must be {SCHEMA}')
    duration = float(song.get('duration', 0))
    if duration <= 0:
        errors.append('duration must be positive')
    for name in ('beats', 'downbeats'):
        seq = song.get(name, [])
        if any(b2 <= b1 for b1, b2 in zip(seq, seq[1:])):
            errors.append(f'{name} must be strictly increasing')
        if seq and (seq[0] < 0 or seq[-1] > duration + 0.05):
            errors.append(f'{name} must lie inside the song')
    if not set(song.get('downbeats', [])) <= set(song.get('beats', [])):
        errors.append('every downbeat must be a beat')
    prev = 0.0
    for i, s in enumerate(song.get('sections', [])):
        if abs(s['start'] - prev) > 0.01:
            errors.append(f'section {i} must start where the previous one ends')
        if s['end'] <= s['start']:
            errors.append(f'section {i} is empty')
        prev = s['end']
    if song.get('sections') and abs(prev - duration) > 0.05:
        errors.append('sections must cover the whole song')
    frames = song.get('frames', {})
    for name, vals in frames.get('channels', {}).items():
        if len(vals) != frames.get('count'):
            errors.append(f'channel {name} has {len(vals)} values, expected {frames.get("count")}')
        if vals and (min(vals) < 0 or max(vals) > 1):
            errors.append(f'channel {name} must stay within 0..1')
    for c in CHANNELS:
        if c not in frames.get('channels', {}):
            errors.append(f'missing channel {c}')
    return errors


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description='Write song.json (stemlab.song/1) for a track.')
    ap.add_argument('audio', type=Path)
    ap.add_argument('--stems', type=Path, help='folder of separated stem WAVs')
    ap.add_argument('--lyrics', type=Path, help='lyrics.json from StemLab')
    ap.add_argument('--fps', type=float, default=30.0)
    ap.add_argument('--title')
    ap.add_argument('--out', type=Path, default=Path('song.json'))
    a = ap.parse_args(argv)
    lyrics = json.loads(a.lyrics.read_text(encoding='utf-8')) if a.lyrics else None
    song = build_song(a.audio, a.stems, lyrics, a.fps, a.title)
    errors = validate_song(song)
    if errors:
        raise SystemExit('song.json failed validation: ' + '; '.join(errors))
    a.out.write_text(json.dumps(song, separators=(',', ':')), encoding='utf-8')
    print(f"{a.out}: {song['tempo']['bpm']} BPM, {song['key']['name']}, {len(song['beats'])} beats, "
          f"{len(song['sections'])} sections ({''.join(s['label'] for s in song['sections'])}), "
          f"{len(song['frames']['channels'])} channels x {song['frames']['count']} frames")


if __name__ == '__main__':
    main()
