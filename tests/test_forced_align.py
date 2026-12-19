from __future__ import annotations

import unittest

from app.forced_align import build_transcript, normalise, parse_lyric_text

SHEET = """[Verse 1: low, dry]
Two thirty.
Wet streetlights slide across the leather.

[Chorus \u2013 lift]
TAKE THE COIN,
NOT THE NAME!
"""


class ForcedAlignTextTests(unittest.TestCase):
    def test_normalise_keeps_letters_and_apostrophes(self):
        self.assertEqual(normalise("They\u2019re"), "they're")
        self.assertEqual(normalise('NAME!'), 'name')
        self.assertEqual(normalise('--'), '')

    def test_sections_and_lines(self):
        lines = parse_lyric_text(SHEET)
        self.assertEqual([x['text'] for x in lines],
                         ['Two thirty.', 'Wet streetlights slide across the leather.', 'TAKE THE COIN,', 'NOT THE NAME!'])
        self.assertEqual([x['section'] for x in lines], ['Verse 1', 'Verse 1', 'Chorus', 'Chorus'])

    def test_transcript_has_star_between_lines_and_maps_words(self):
        tokens, index = build_transcript(parse_lyric_text(SHEET))
        self.assertEqual(tokens[:4], ['*', 'two', 'thirty', '*'])
        self.assertEqual(tokens[-1], '*')
        self.assertEqual(len(tokens), len(index))
        words = [i for i in index if i is not None]
        self.assertEqual(len(words), 2 + 6 + 3 + 3)
        self.assertEqual(words[-1], (3, 'NAME!'))


if __name__ == '__main__':
    unittest.main()
