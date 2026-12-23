from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'examples'))

from app.song import (CHANNELS, HOP, SCHEMA, SR, build_song, estimate_key, metrical_level,  # noqa: E402
                      tempo_from_beats, validate_song)
from make_demo_song import BEAT, PLAN, build  # noqa: E402

import numpy as np  # noqa: E402


class DemoSongTests(unittest.TestCase):
    """The demo song has a known answer: 120 BPM, A minor, a section change every 8 bars (16 s)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        paths = build(Path(cls.tmp.name))
        lyrics = {'language': 'en', 'lines': [{'id': 'L001', 'start': 16.0, 'end': 18.0, 'text': 'test card',
                                               'words': [{'word': 'test', 'start': 16.0, 'end': 17.0, 'score': 1.0}]}]}
        cls.song = build_song(paths['mix'], paths['mix'].parent / 'stems', lyrics, fps=30, title='Demo')
        cls.mix_only = build_song(paths['mix'], fps=30)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_passes_validation_and_schema_shape(self):
        for song in (self.song, self.mix_only):
            self.assertEqual(validate_song(song), [])
            self.assertEqual(song['schema'], SCHEMA)
            self.assertEqual(set(CHANNELS) - set(song['frames']['channels']), set())

    def test_tempo_and_key(self):
        self.assertAlmostEqual(self.song['tempo']['bpm'], 120, delta=1.0)
        self.assertEqual(self.song['key']['name'], 'A minor')

    def test_section_changes_land_on_the_real_ones(self):
        bars = 4 * BEAT
        truth = [i * bars for i in range(1, len(PLAN)) if PLAN[i] != PLAN[i - 1]]
        starts = [s['start'] for s in self.song['sections']]
        for t in truth:
            self.assertLess(min(abs(t - s) for s in starts), 0.6, f'no section change near {t}s: {starts}')

    def test_repeated_verse_shares_a_label(self):
        def label_at(t):
            return next(s['label'] for s in self.song['sections'] if s['start'] <= t < s['end'])
        self.assertEqual(label_at(17.0), label_at(49.0))
        self.assertNotEqual(label_at(17.0), label_at(33.0))

    def test_downbeats_are_bar_lines(self):
        phase = [(d % (4 * BEAT)) for d in self.song['downbeats']]
        off = [min(p, 4 * BEAT - p) for p in phase]
        self.assertLess(float(np.median(off)), 0.1)

    def test_stems_used_or_estimated(self):
        self.assertEqual(self.song['frames']['estimated'], ['melodic'] if 'piano' not in self.song['stems'] else [])
        self.assertEqual(sorted(self.mix_only['frames']['estimated']), ['bass', 'drums', 'melodic', 'vocals'])

    def test_chorus_is_louder_than_intro(self):
        energy = {s['start']: s['energy'] for s in self.song['sections']}
        chorus = max(e for t, e in energy.items() if 32 <= t < 48)
        intro = max(e for t, e in energy.items() if t < 16)
        self.assertGreater(chorus, intro)

    def test_lyrics_carried_and_json_round_trips(self):
        self.assertEqual(self.song['lyrics']['lines'][0]['text'], 'test card')
        self.assertEqual(json.loads(json.dumps(self.song)), self.song)

    def test_deterministic(self):
        again = build_song(Path(self.tmp.name) / 'demo_song.wav', fps=30)
        self.assertEqual(again, self.mix_only)


class PartsTests(unittest.TestCase):
    def test_tempo_fit_beats_frame_snapping(self):
        beats = np.round(np.arange(40) * 0.5 / 0.02322) * 0.02322   # 120 BPM snapped to 23 ms frames
        self.assertAlmostEqual(tempo_from_beats(beats, 117.45), 120.0, delta=0.3)

    def test_bass_breaks_relative_key_tie(self):
        notes = np.zeros((12, 4))
        for pc in (0, 2, 4, 5, 7, 9, 11):  # C major scale = A natural minor scale
            notes[pc] = 1.0
        bass = np.zeros((12, 4)); bass[9] = 1.0  # bass sits on A
        self.assertEqual(estimate_key(notes, bass)['tonic'], 'A')

    def test_validation_catches_bad_files(self):
        bad = {'schema': SCHEMA, 'duration': 10, 'beats': [1, 0.5], 'downbeats': [2], 'sections': [{'start': 1, 'end': 3}],
               'frames': {'count': 3, 'channels': {'energy': [0, 2]}}}
        errors = ' '.join(validate_song(bad))
        for phrase in ('beats must be strictly increasing', 'every downbeat must be a beat', 'start where',
                       'has 2 values', 'within 0..1', 'missing channel kick'):
            self.assertIn(phrase, errors)


if __name__ == '__main__':
    unittest.main()


class MetricalLevelTests(unittest.TestCase):
    """A whole-mix tracker that locks onto double or a 3:4 pulse is put back on the kick's level."""

    @staticmethod
    def kick_envelope(bpm: float, seconds: float = 40.0) -> np.ndarray:
        fps = SR / HOP
        env = np.full(int(seconds * fps), 0.1)
        for t in np.arange(0, seconds, 60.0 / bpm):
            env[int(t * fps)] = 5.0
        return env

    def test_kick_corrects_double_and_dotted_readings(self):
        kick = self.kick_envelope(86)
        for wrong in (172.0, 86 * 4 / 3, 86 * 2 / 3):
            self.assertAlmostEqual(metrical_level(wrong, kick), 86, delta=2.5)

    def test_agreeing_or_faint_kick_changes_nothing(self):
        self.assertEqual(metrical_level(87.0, self.kick_envelope(86)), 87.0)
        self.assertEqual(metrical_level(172.0, np.full(2000, 0.3)), 172.0)
