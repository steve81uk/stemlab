import io
import struct
import unittest
from scripts.delivery_check import atoms


class MobileCheck(unittest.TestCase):
    def test_extended_and_final_boxes(self):
        buf=struct.pack('>I4sQ4sI4s',1,b'moov',20,b'data',0,b'mdat')
        self.assertEqual(atoms(io.BytesIO(buf),len(buf)),[b'moov',b'mdat'])

    def test_truncated_or_backwards_boxes(self):
        for raw in (b'abc',struct.pack('>I4s',1,b'mdat'),struct.pack('>I4s',5,b'mdat'),
                    struct.pack('>I4s',999,b'mdat')):
            with self.assertRaises(ValueError):
                atoms(io.BytesIO(raw),len(raw))

    def test_cancel_is_private_to_one_render(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from scripts.v2 import check_cancel
        with TemporaryDirectory() as a, TemporaryDirectory() as b:
            (Path(a)/'cancel').touch()
            with self.assertRaises(InterruptedError):
                check_cancel(a)
            self.assertIsNone(check_cancel(b))
