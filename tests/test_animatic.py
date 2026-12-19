import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / 'builds/pendulum'


class Tools(unittest.TestCase):
    def test_environments(self):
        for script in ('install', 'test'):
            subprocess.run(['sh', '-n', ROOT / f'scripts/{script}.sh'], check=True)
        self.assertIn('.venv-lyrics', (ROOT / 'scripts/install.sh').read_text())

    @unittest.skipUnless(__import__('shutil').which('blender'), 'Blender unavailable')
    def test_missing_audio(self):
        import tempfile
        job = json.loads((PACK / 'blender_job.json').read_text())
        job.update(frames=2, audio_path='/missing/test.wav')
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'test.json'
            p.write_text(json.dumps(job))
            cmd = ['blender', '-b', '--python-exit-code', '1', '-P',
                   str(ROOT / 'blender/stemlab_rig.py'), '--', str(p)]
            fail = subprocess.run(cmd, capture_output=True)
            self.assertNotEqual(fail.returncode, 0)
            self.assertIn(b'Missing audio', fail.stderr)
            subprocess.run(cmd + ['--allow-silent'], check=True, capture_output=True)

    def test_moves_and_wides(self):
        from app.camera import SHOTS, MOVES, camera_plan, camera_at
        for kind in SHOTS:
            for move in MOVES:
                for aspect in (16/9, 9/16):
                    shot = camera_plan(kind, move, 0, aspect)
                    self.assertEqual(shot['move'], move)
                    for i in range(21):
                        c = camera_at(shot, i/20)
                        h = c['distance'] * 36 / c['focal'] / aspect
                        self.assertLess(c['aim_z']-h/2, 1.68)
                        self.assertGreater(c['aim_z']+h/2, 1.92)
                        if 'wide' in kind:
                            self.assertTrue(.4 <= 2/h <= .5)

    def test_portrait_job(self):
        portrait, landscape = (json.loads((PACK / p).read_text()) for p in ('portrait_job.json', 'blender_job.json'))
        self.assertEqual(portrait['resolution'], [1080, 1920])
        for a,b in zip(portrait['scenes'], landscape['scenes'], strict=True):
            self.assertAlmostEqual(a['focal'] / b['focal'], 256/81)
            self.assertEqual(a['frame_height'], b['frame_height'])

    def test_looks(self):
        from app.art import palette
        shots = json.loads((PACK / 'blender_job.json').read_text())['scenes']
        self.assertEqual(len(set(map(palette, shots))), 18)

    @unittest.skipUnless(__import__('shutil').which('blender'), 'Blender unavailable')
    def test_ink(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(['blender','-b','--python-exit-code','1','-P',str(ROOT / 'blender/animatic.py'),
                            '--',str(PACK / 'blender_job.json'),'S010','3757','3758','640','360',d],
                           check=True, capture_output=True)
            for frame in json.loads((Path(d)/'bounds.json').read_text()):
                x,y,right,bottom = frame['head']
                self.assertTrue(0 < x < right < 639 and 0 < y < bottom < 359)


class RenderTests(unittest.TestCase):
    def test_scene_cache(self):
        from scripts.film import scene_key
        job=json.loads((PACK/'blender_job.json').read_text())
        a,b=job['scenes'][:2]

        def key(shot):
            return scene_key(job,shot,640,360,'v1')

        first,second=key(a),key(b)
        job['envelopes']['stems']['bass'][10]+=.02
        self.assertNotEqual(first,key(a))
        self.assertEqual(second,key(b))
        b['look']='new'
        self.assertNotEqual(second,key(b))
        self.assertNotEqual(key(b),scene_key(job,b,640,360,'v2'))

    def test_cancel(self):
        import sys
        import threading
        from scripts.film import run
        stop=threading.Event()
        threading.Timer(.1,stop.set).start()
        with self.assertRaises(InterruptedError):
            run([sys.executable,'-c','import time; time.sleep(4)'],stop)

    def test_invalid_png(self):
        from scripts.film import valid
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/'done.json').write_text('{"hashes":[]}')
            (p/'000001.png').write_bytes(b'truncated')
            self.assertFalse(valid(p,dict(frame=1,end_frame=2),640,360))

    def test_intentional_holds_stay_visible(self):
        from app.storyboard import lint_storyboard
        from scripts.rebuild import read
        warnings=lint_storyboard(read('storyboard'),read('lyrics'))
        self.assertEqual(len(warnings),10)
        self.assertEqual([w[:4] for w in warnings if 'acknowledged' in w],['S015','S016'])


class ReviewTests(unittest.TestCase):
    def test_visible_bounds(self):
        from scripts.review import margins
        height, margin = margins([{'head':[5,10,40,25], 'wolf':[2,10,40,59]}], 100, 100)
        self.assertEqual((height, margin),(.5,5))

    def test_audio_offset(self):
        import numpy as np
        from scripts.review import sync
        wave = np.sin(np.arange(8000)*.27)
        self.assertAlmostEqual(sync(wave,wave),1)
        self.assertLess(sync(wave,wave[::-1]),.98)

    @unittest.skipUnless(__import__('shutil').which('blender'), 'Blender unavailable')
    def test_portrait_midpoints(self):
        script = """
import json,runpy
worker=runpy.run_path('blender/animatic.py')
job=json.load(open('builds/pendulum/portrait_job.json'))
for scene in job['scenes']:
    t=(scene['frame']+scene['end_frame'])//2
    image=worker['frame'](job,scene,t,270,480)
    l,t,r,b=image.bounds['head']
    assert 0<l<r<269 and 0<t<b<479, scene['id']
"""
        subprocess.run(['blender','-b','--python-exit-code','1','--python-expr',script],
                       check=True,cwd=ROOT,capture_output=True)

    def test_cache_probe_does_not_render(self):
        import tempfile
        from unittest.mock import patch
        from scripts import film
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)/'unbuilt'
            args = ['film',str(PACK/'blender_job.json'),str(out),'--check-cache']
            with patch('sys.argv',args), patch.object(film,'run') as run, \
                    patch('subprocess.check_output',return_value='Blender test'), \
                    patch('builtins.print'), self.assertRaises(SystemExit) as result:
                film.main()
            self.assertEqual(result.exception.code,1)
            run.assert_not_called()
            self.assertFalse(out.exists())
