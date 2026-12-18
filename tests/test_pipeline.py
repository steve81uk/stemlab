from __future__ import annotations

import json
import unittest
from pathlib import Path

from app import registry
from app.composition import LAYER_ORDER, storyboard_to_composition, validate_composition
from app.exports import to_srt, to_vtt
from app.lyrics import build_lyrics, group_words
from app.presets import load_directors, load_styles
from app.storyboard import validate_lyrics, validate_storyboard

EX = Path(__file__).resolve().parents[1] / 'examples'
WORDS = [
    {'word': 'Run', 'start': 1.0, 'end': 1.4, 'score': 0.9},
    {'word': 'me', 'start': 1.4, 'end': 1.7, 'score': 0.9},
    {'word': 'home.', 'start': 1.7, 'end': 2.5, 'score': 0.8},
    {'word': 'Again', 'start': 2.6, 'end': 3.1, 'score': 0.9},
    {'word': '42', 'start': None, 'end': None},
    {'word': 'times', 'start': 3.6, 'end': 4.2, 'score': 0.7},
    {'word': 'later', 'start': 9.0, 'end': 9.5, 'score': 0.9},
]


class LyricsTests(unittest.TestCase):
    def test_grouping_splits_on_sentence_and_gap(self):
        lines = group_words(WORDS)
        self.assertEqual([len(x) for x in lines], [3, 3, 1])

    def test_missing_timestamps_are_filled_not_dropped(self):
        words = [w for line in group_words(WORDS) for w in line]
        self.assertEqual(len(words), len(WORDS))
        filled = next(w for w in words if w['word'] == '42')
        self.assertEqual(filled['score'], 0.0)
        self.assertGreater(filled['end'], filled['start'])

    def test_built_lyrics_pass_validation(self):
        lyrics = build_lyrics('a' * 32, 'T', WORDS, duration=12)
        self.assertEqual(validate_lyrics(lyrics), [])
        self.assertEqual(lyrics['lines'][0]['id'], 'L001')


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.lyrics = json.loads((EX / 'lyrics.example.json').read_text())

    def test_srt_and_vtt(self):
        srt, vtt = to_srt(self.lyrics), to_vtt(self.lyrics)
        self.assertIn('00:00:08,200 --> 00:00:12,100', srt)
        self.assertTrue(vtt.startswith('WEBVTT'))
        self.assertIn('00:00:08.200 --> 00:00:12.100', vtt)


class CompositionTests(unittest.TestCase):
    def setUp(self):
        self.lyrics = json.loads((EX / 'lyrics.example.json').read_text())
        self.board = json.loads((EX / 'storyboard.example.json').read_text())

    def test_adapter_output_is_valid(self):
        comp = storyboard_to_composition(self.board, self.lyrics, {'vocals': 'outputs/x/vocals.wav'}, 'anime-cel')
        self.assertEqual([layer['id'] for layer in comp['layers']], LAYER_ORDER)
        self.assertEqual(validate_composition(comp), [])
        scenes = next(layer for layer in comp['layers'] if layer['id'] == 'scenes')
        self.assertEqual(len(scenes['clips']), len(self.board['scenes']))

    def test_overlap_in_sequential_layer_is_caught(self):
        comp = storyboard_to_composition(self.board, self.lyrics)
        scenes = next(layer for layer in comp['layers'] if layer['id'] == 'scenes')
        scenes['clips'][1]['timeline_range'][0] -= 5
        self.assertTrue(any('overlaps' in e for e in validate_composition(comp)))


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.reg = registry.load_registry()

    def test_ids_unique_and_fields_present(self):
        ids = [t['id'] for t in self.reg['tools']]
        self.assertEqual(len(ids), len(set(ids)))
        for t in self.reg['tools']:
            self.assertTrue({'id', 'cat', 'role'} <= set(t), t['id'])

    def test_plan_rejects_unknown_and_flags_consent(self):
        with self.assertRaises(KeyError):
            registry.plan_install(self.reg, ['not-a-tool'])
        step = registry.plan_install(self.reg, ['rvc'])[0]
        self.assertEqual(step['consent'], 'required')
        self.assertTrue(step['requires_approval'])

    def test_install_is_dry_run_without_approval(self):
        result = registry.apply_plan(registry.plan_install(self.reg, ['whisperx']))
        self.assertFalse(result[0]['ran'])

    def test_unsafe_package_name_blocked(self):
        reg = {'tools': [{'id': 'bad', 'cat': 'x', 'role': 'x', 'pip': 'x; rm -rf /'}]}
        with self.assertRaises(ValueError):
            registry.plan_install(reg, ['bad'])

    def test_style_tools_exist_in_registry(self):
        ids = {t['id'] for t in self.reg['tools']}
        for style in load_styles():
            self.assertTrue(set(style['tools']) <= ids, style['id'])
        self.assertEqual(len(load_directors()), 6)


if __name__ == '__main__':
    unittest.main()
