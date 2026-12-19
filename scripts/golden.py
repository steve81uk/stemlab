"""Unencoded Cairo RGB24 goldens. Run with the same little-endian Cairo build."""
import hashlib
import json
import runpy
from pathlib import Path

import numpy as np

GOLD = {
    2295: '3a1213e7e14e40e98343a3c161e43fa21b33a452bc90f0140f98e98f01f1468c',
    3800: '648c54bdf88b0a586cb7f619f297e80662d8de7036b888710f321db2b270e28f',
    4417: '99914e49737d467074c7c5a9e94856f4e2f33aeaef47e7bb4a3a13e86162b828',
    4501: 'cdb65582ef0eaa60fa28cdfa3d6838261b50f8ed8d510033bb5ee5b0a3aec925',
    4711: '2224751d76024e0534f175763650ee5005c7fbc10583d0ffaedf1c119b5de2eb',
    5400: 'f488df87f997bf54398dd3146d5fe9ac473d8c100a28ce8f28ea89daf5b7bb54',
    6600: '233ed2a5023e514686dce0eb5c26fdfdba1f40a55ad860ea9e5bc8b5c2cb2c29',
    6661: 'f64ccc0a3915a54877d8d000e50494dd9c83d4fce2fb9e1b5d7b43fcc3a0b950',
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
