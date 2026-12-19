import json
from pathlib import Path
import unittest
import yaml

from app.performance import performance, POSES
from scripts.typeplan import PACK


def contrast(a,b):
    def lum(c):
        linear = [v/3294.6 if v<=10 else ((v/255+.055)/1.055)**2.4 for v in bytes.fromhex(c)]
        return sum(x*y for x,y in zip(linear,(.2126,.7152,.0722)))+.05
    return lum(a)/lum(b)


class TypeTests(unittest.TestCase):
    def setUp(self):
        self.lines=json.loads((PACK/'typography.json').read_text())['lines']

    def test_suno_words(self):
        src=json.loads((PACK/'lyrics.json').read_text())['lines']
        for line,orig in zip(self.lines,src,strict=True):
            for w,inword in zip(line['words'],orig['words'],strict=True):
                for k in ('start','end','word'):
                    self.assertEqual(w[k],inword[k])
                self.assertTrue(w['mouth'])
                self.assertLessEqual(len(w['effects']),2)
                self.assertGreater(contrast(w['colour'],'121422'),4.5)
                self.assertEqual(w['word'],w['word'].lower())
        for c in ('b5babd','fff3cd'):
            self.assertGreater(contrast(c,'121422'),4.5)

    def test_cooldown(self):
        played={}
        for line in self.lines:
            key=line['gesture']
            self.assertIn(key,POSES)
            self.assertGreaterEqual(line['start']-played.get(key,-100),8)
            played[key]=line['start']
            self.assertEqual(performance(self.lines,line['start'])[0],key)
        self.assertGreaterEqual(len(played),15)

    def test_safe_zones(self):
        profiles=yaml.safe_load((PACK/'delivery/profiles.yaml').read_text())['profiles']
        for name,p in profiles.items():
            ass=(PACK/f"lyrics-{name.replace(':','x')}.ass").read_text()
            self.assertEqual(ass.count(r'\kf'),356)
            m=p['safe_zone_percent']
            for line in self.lines:
                x,y,w,h=line['position'][name]
                self.assertGreaterEqual(x,p['width']*m['left']/100)
                self.assertLessEqual(x+w,p['width']*(100-m['right'])/100)
                self.assertGreaterEqual(y,p['height']*m['top']/100)
                self.assertLessEqual(y+h,p['height']*(100-m['bottom'])/100)
                for word in line['words']:
                    a,b,size=word['position'][name]
                    self.assertTrue(x<a<x+w and y<b<y+h and size>0)

    def test_edit(self):
        from app.storyboard import validate_storyboard,lint_storyboard
        from scripts.rebuild import read
        b,l=read('storyboard'),read('lyrics')
        self.assertFalse(validate_storyboard(b,l))
        self.assertEqual(sum(len(s.get('shots',[s])) for s in b['scenes']),41)
        self.assertEqual(len(lint_storyboard(b,l)),2)
        self.assertFalse(any(s.get('shots') for s in b['scenes'][14:16]))
        b['scenes'][1]['shots'][0]['end']+=.1
        self.assertTrue(validate_storyboard(b,l))

    def test_cairo_golden_frames(self):
        import subprocess
        import sys
        exe=Path('/usr/bin/python3')
        if not exe.exists() or subprocess.call([str(exe),'-c','import cairo,numpy']):
            self.skipTest('requires system Pycairo and numpy')
        subprocess.run([str(exe),'-m','scripts.golden'],check=True)

    def test_exact_durations(self):
        from scripts.mux import playlist
        from scripts.rebuild import read
        scenes=read('blender_job')['scenes']
        entries=playlist(scenes).splitlines()
        self.assertEqual(entries[1],'duration 10.500000')
        self.assertAlmostEqual(sum(float(row.split()[1]) for row in entries[1::2]),226)

    def test_vowel_hold_and_closure(self):
        from app.performance import articulation
        sequence=['seal','open','teeth']
        self.assertEqual([articulation(sequence,t) for t in (0,.3,.78,.99)],
                         ['seal','open','open','teeth'])

    def test_all_cuts_inside_original_scene_ranges(self):
        from scripts.rebuild import read
        scenes=read('blender_job')['scenes']
        for s in scenes:
            rows=s.get('shots') or [s]
            self.assertEqual(rows[0]['start'],s['start'])
            self.assertEqual(rows[-1]['end'],s['end'])
            for a,b in zip(rows,rows[1:]):
                self.assertEqual(a['end'],b['start'])
                self.assertAlmostEqual(round(30*b['start']),30*b['start'])
        self.assertEqual([s['id'] for s in scenes if not s.get('shots')],['S015','S016'])

    def test_caption_occlusion(self):
        from scripts.sightlines import crosses
        card=[300,900,1320,90]
        self.assertTrue(crosses([99,40,101,300],card,1/3))
        self.assertFalse(crosses([99,40,101,299],card,1/3))
        self.assertFalse(crosses([10,40,99,340],card,1/3))
