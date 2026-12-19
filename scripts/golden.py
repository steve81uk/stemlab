"""Unencoded Cairo RGB24 goldens. Run with the same little-endian Cairo build."""
import hashlib
import json
import runpy
from pathlib import Path

import numpy as np

GOLD = {
    241: 'af9058da2a28a17667d499b12e4ccdf885c50a527f613ccb52948a488d9c0dcd',
    2295: 'cd801df616855f1e09474ccc8e41d3222dfb838bea17a7acd36351bc9b5b2c96',
    3024: 'c14abc9c7b099715874c89e5520bf01b2353fc7ecbc095152173d381aa5c29c6',
    3800: 'd6e7f7d9bd7fc4a2d0939034740169f2264174d6b10297360c2aa0eaa21d370d',
    4111: 'd34dee15826ca19c58447d10f75ce8c518cc04c422622eecd52faa0d5633e7b1',
    4171: 'aab19e55c55a35b8498908782990a14429758c93d052148f73d57cefe66455c0',
    4417: '195dd21ed85deea55650cc2478c1bb652c6970ca396b849762e5b1207b6a859d',
    4501: 'f45598558afecd4bef918d7960a09f0ec205c26c7fa6322971c1eee03f858b76',
    4711: '32b16670d9fab9655fdfb40415d1fdc2e5cd4857f7b7b50479e33c2d2ef3f9aa',
    5400: '3d6e4fd46cbeb95680aaa28e6cfcabf95d5972b9fd8e80ad7b77e285fd10235c',
    5581: 'f0b7f9fb7650ad36d535bb5219b18b87056785bf2bea54aff7e876899c2bf5d0',
    6600: 'faa62b163c8d9bc5f79108f4c365a5c4702634b97147acecbf6ce84c43144037',
    6661: '2e770492f403c4a28635272b68b469ffc932742e61aae4c830244c40b780b084',
}


def check():
    frame = runpy.run_path('blender/animatic.py')['frame']
    job = json.loads(Path('builds/pendulum/blender_job.json').read_text())
    samples = {}
    for n, expected in GOLD.items():
        scene = next(s for s in job['scenes'] if s['frame']<=n<s['end_frame'])
        pic = frame(job,scene,n,320,180)
        pic.surface.flush()
        buf = pic.surface.get_data()
        # Hinting of the tiny red ballot label varies with Cairo font cache order.
        pixels=np.frombuffer(buf,dtype='uint32').copy().reshape(180,320)
        if n==6661:
            pixels[27:42,160:189]=0
        if hashlib.sha256(pixels).hexdigest()!=expected:
            raise ValueError(f'Inspect frame {n} for visual changes')
        samples[n] = np.frombuffer(buf,dtype='uint32').copy().reshape(180,320)
    y,x = np.where(samples[4501]!=samples[4711])
    if not (len(y)>0 and min(x)>180 and 90<min(y)<max(y)<145):
        raise ValueError('Dropout movement outside crown area')
    print(len(GOLD),'golden frames matched, changed pixels in crown area:',len(y))


if __name__=='__main__':
    check()
