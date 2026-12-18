from __future__ import annotations

import json
import py_compile
import tempfile
import unittest
from pathlib import Path

import numpy as np
import soundfile as sf

from app.blender_bridge import blender_command, build_job, shot_camera
from app.composition import storyboard_to_composition
from app.envelopes import compute_envelope, compute_envelopes
from app.rigspec import BONES, CHANNELS, REACTIVE_MAP

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / 'examples'


class RigSpecTests(unittest.TestCase):
    def test_bones_are_a_valid_tree(self):
        names = [b[0] for b in BONES]
        self.assertEqual(len(names), len(set(names)))
        order = {n: i for i, n in enumerate(names)}
        for name, parent, head, tail in BONES:
            if parent:
                self.assertIn(parent, order, name)
                self.assertLess(order[parent], order[name], name)
            self.assertNotEqual(head, tail, name)

    def test_sides_are_symmetric(self):
        left = {b[0][:-2] for b in BONES if b[0].endswith('.L')}
        right = {b[0][:-2] for b in BONES if b[0].endswith('.R')}
        self.assertEqual(left, right)

    def test_reactive_map_is_valid(self):
        names = {b[0] for b in BONES}
        for bone, stem, prop, axis, gain in REACTIVE_MAP:
            self.assertIn(bone, names)
            self.assertIn(stem, CHANNELS)
            self.assertIn(prop, ('location', 'rotation_euler'))
            self.assertIn(axis, (0, 1, 2))

    def test_blender_script_compiles(self):
        py_compile.compile(str(ROOT / 'blender' / 'stemlab_rig.py'), doraise=True)


class EnvelopeTests(unittest.TestCase):
    def test_loud_second_half_gives_higher_envelope(self):
        sr = 22050
        t = np.arange(sr * 4) / sr
        tone = 0.5 * np.sin(2 * np.pi * 220 * t)
        tone[: sr * 2] *= 0.05
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'drums.wav'
            sf.write(path, tone, sr)
            env, rate = compute_envelope(path, fps=24)
            self.assertAlmostEqual(rate, 24, delta=0.5)
            half = len(env) // 2
            self.assertGreater(sum(env[half + 5:]) / len(env[half + 5:]), 3 * sum(env[:half - 5]) / len(env[:half - 5]))
            self.assertTrue(all(0.0 <= v <= 1.0 for v in env))
            result = compute_envelopes({'drums': path, 'guitar': path}, 24)
            self.assertIn('melodic', result['stems'])


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.lyrics = json.loads((EX / 'lyrics.example.json').read_text())
        board = json.loads((EX / 'storyboard.example.json').read_text())
        self.comp = storyboard_to_composition(board, self.lyrics)

    def test_shot_mapping_prefers_specific_phrases(self):
        self.assertEqual(shot_camera('extreme wide')['focal'], 18)
        self.assertEqual(shot_camera('medium close-up')['focal'], 50)
        self.assertEqual(shot_camera('wide')['focal'], 24)
        self.assertEqual(shot_camera(None)['focal'], 35)

    def test_job_has_frames_scenes_and_markers(self):
        job = build_job(self.comp, self.lyrics, {'rate': 24, 'stems': {}}, fps=24)
        self.assertEqual(len(job['scenes']), 3)
        self.assertEqual(job['scenes'][0]['frame'], 1)
        self.assertEqual(job['frames'], round(42.8 * 24))
        self.assertEqual(len(job['lyrics']), 3)

    def test_command_is_a_list_without_shell(self):
        cmd = blender_command('blender', Path('job.json'), save=Path('out.blend'))
        self.assertEqual(cmd[:5], ['blender', '-b', '--python-exit-code', '1', '-P'])
        self.assertIn('--save', cmd)


if __name__ == '__main__':
    unittest.main()
