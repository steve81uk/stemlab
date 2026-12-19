import unittest
from app.score import courtesy, key_level, score
from scripts.rebuild import read


class ScoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env=read('blender_job')['envelopes']

    def test_drop_is_a_hold_and_not_a_slowdown(self):
        first=score(self.env,149)
        for n in range(330):
            self.assertEqual(first,score(self.env,149+n/30))
        self.assertNotEqual(first,score(self.env,160))

    def test_keys_resolve_in_mirror_pairs(self):
        for n in range(202*30,223*30):
            cue=score(self.env,n/30)
            levels=[key_level(cue,j) for j in range(13)]
            self.assertEqual(levels,levels[::-1])
            self.assertGreater(max(levels),0)
            self.assertLessEqual(max(levels),1)

    def test_bass_and_windows_wait_for_the_verse(self):
        self.assertEqual(score(self.env,27.8).instrument,0)
        self.assertEqual(score(self.env,70).instrument,1)
        self.assertLess(score(self.env,180).instrument,.15)
        self.assertEqual(score(self.env,203).instrument,1)

    def test_one_beat_answer_in_the_vocal_gap(self):
        lines=read('lyrics')['lines']
        first,second=lines[-2]['end'],lines[-1]['start']
        self.assertEqual(courtesy(first),(0,0))
        self.assertEqual(courtesy(second),(0,0))
        for n in range(216*30,219*30):
            self.assertAlmostEqual(courtesy(n/30)[0],courtesy(n/30+60/138)[1])

    def test_drum_and_bass_envelopes_are_independent(self):
        stems={name:[0.,0.,0.,1.] for name in ('bass','drums','melodic')}
        stems['bass']=[1.]*4
        cue=score({'rate':30,'stems':stems},.1)
        self.assertEqual((cue.bass,cue.drums),(1.,.25))
