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
