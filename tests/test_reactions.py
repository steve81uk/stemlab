import unittest
from app.reactions import TAKES, reaction, clap
from scripts.rebuild import read


class TimingTests(unittest.TestCase):
    def test_eyes_lead_turn_and_ears_are_independent(self):
        for start,end in TAKES:
            eye,brow,turn,ears=reaction(start+.13)
            self.assertGreater(eye,brow)
            self.assertGreater(brow,turn)
            self.assertNotEqual(*ears)
            self.assertEqual(reaction(end),(0,0,0,[0,0]))
            self.assertGreater(reaction((start+end)/2)[2],.3)

    def test_pause_between_claps(self):
        words=read('lyrics')['lines'][20]['words']
        claps=[w['start'] for w in words if w['word'] in ('claps','clap')]
        self.assertEqual(len(claps),2)
        for t in claps:
            self.assertEqual(clap(t),1)
        self.assertEqual(clap(sum(claps)/2),0)

    def test_audio_lag_sign_and_silence(self):
        import numpy as np
        from scripts.cut_sync import lag_samples
        original=np.random.default_rng(13).normal(size=48000)
        for shift in (-1600,0,1600):
            self.assertEqual(lag_samples(original,np.roll(original,shift),4800),shift)
        with self.assertRaises(ValueError):
            lag_samples(original,np.zeros_like(original),4800)
