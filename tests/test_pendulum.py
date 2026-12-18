import json
import unittest
from pathlib import Path

from app.blender_bridge import build_job
from app.composition import storyboard_to_composition
from app.storyboard import lint_storyboard, validate_storyboard

PACK = Path(__file__).resolve().parents[1] / 'builds' / 'pendulum'


class StoryTests(unittest.TestCase):
    def setUp(self):
        self.lyrics = {'duration': 2, 'lines': [{'id': 'L001', 'start': 1.8, 'end': 2}]}
        self.scene = {'id': 'S001', 'start': 0, 'end': 2, 'lyric_line_ids': []}
        self.board = {'scenes': [self.scene]}

    def test_instrumental(self):
        self.scene['instrumental'] = True
        self.scene.pop("lyric_line_ids")
        comp = storyboard_to_composition(self.board, dict(self.lyrics, lines=[]))
        self.assertTrue(comp["layers"][4]["clips"][0]["metadata"]["instrumental"])
        self.assertEqual(validate_storyboard(self.board, self.lyrics), [])
        self.scene['lyric_line_ids'] = ['missing']
        self.assertIn('unknown lyric', validate_storyboard(self.board, self.lyrics)[0])

    def test_missing_reference(self):
        self.assertIn('no lyric', validate_storyboard(self.board, self.lyrics)[0])

    def test_lint_is_advisory(self):
        self.scene.update(lyric_line_ids=['L001'], director_id='symmetrist')
        self.assertEqual(validate_storyboard(self.board, self.lyrics), [])
        self.assertEqual(len(lint_storyboard(self.board, self.lyrics)), 2)
        self.lyrics['lines'][0]['start'] = 1.75
        self.scene['director_id'] = 'kinetic-maximalist'
        self.assertEqual(lint_storyboard(self.board, self.lyrics), [])


class PackTests(unittest.TestCase):
    def setUp(self):
        self.board = json.loads((PACK / 'storyboard.json').read_text())
        lyrics = json.loads((PACK / 'lyrics.json').read_text())
        comp = storyboard_to_composition(self.board, lyrics)
        self.job = build_job(comp, lyrics, {}, fps=30)

    def test_close_shot_windows(self):
        types = {'extreme close', 'close', 'medium close'}
        seen = set()
        for shot in self.job['scenes']:
            if shot['shot_type'] in types:
                seen.add(shot['shot_type'])
                height = shot['distance'] * 36 / shot['focal'] * 9 / 16
                self.assertAlmostEqual(height, shot['frame_height'])
                self.assertLessEqual(shot['aim_z'] - height / 2, 1.68, shot['id'])
                self.assertGreaterEqual(shot['aim_z'] + height / 2, 1.92, shot['id'])
        self.assertEqual(seen, types)

    def test_suno_job(self):
        stored = json.loads((PACK / 'blender_job.json').read_text())
        for key in ('lyrics', 'scenes', 'black_frame', 'audio_fade_seconds'):
            self.assertEqual(stored[key], self.job[key])
        self.assertEqual(len(stored['lyrics']), 55)
        self.assertEqual(stored['black_frame'], 6780)
        self.assertGreater(stored['audio_fade_seconds'], 0)
        refs = json.loads((PACK / 'scene_lines.json').read_text())['scenes']
        for scene, shot in zip(self.board['scenes'], stored['scenes'], strict=True):
            self.assertEqual(scene['lyric_line_ids'], refs[scene['id']]['lyric_line_ids'])
            self.assertEqual(shot['instrumental'], scene['id'] in ('S001', 'S007'))
            for key in ('look', 'director_id', 'reference_sheet'):
                self.assertEqual(scene[key], shot[key])


class BuildRulesTests(unittest.TestCase):
    def test_empty_upload_cleaned(self):
        import asyncio
        import tempfile
        from io import BytesIO
        from unittest.mock import patch

        from fastapi import HTTPException, UploadFile
        from app import main

        with tempfile.TemporaryDirectory() as tmp, patch.object(main, 'UPLOAD_DIR', Path(tmp)), \
                patch.object(main, 'OUTPUT_DIR', Path(tmp)), patch.object(main.subprocess, 'run') as run:
            with self.assertRaises(HTTPException) as error:
                asyncio.run(main.separate(UploadFile(file=BytesIO(), filename='empty.wav')))
            self.assertEqual(error.exception.status_code, 400)
            self.assertEqual(list(Path(tmp).iterdir()), [])
            run.assert_not_called()

    def test_alignment_versions(self):
        lines = (PACK.parents[1] / 'requirements-lyrics.txt').read_text().splitlines()
        self.assertEqual([s for s in lines if s.startswith(('whisperx', 'ctranslate2'))],
                         ['whisperx==3.7.0', 'ctranslate2==4.6.0'])

    def test_repository_guardrails(self):
        rules = (PACK.parents[1] / 'AGENTS.md').read_text()
        for term in ('pendulum-leans-build', 'builds/pendulum/lyrics.json', 'app.registry plan',
                     'Never push to main', 'Do not render video', 'credentials', 'BLOCKED'):
            self.assertIn(term, rules)
