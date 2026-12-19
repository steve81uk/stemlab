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
