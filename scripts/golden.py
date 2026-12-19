"""Unencoded Cairo RGB24 goldens. Run with the same little-endian Cairo build."""
import hashlib
import json
import runpy
from pathlib import Path

import numpy as np

GOLD = {
    2295: '3a1213e7e14e40e98343a3c161e43fa21b33a452bc90f0140f98e98f01f1468c',
    3800: '2c526949ff010625e281d7d1df053151b7a2602c6fdd97d566d0b96cdf61b681',
    4417: '99914e49737d467074c7c5a9e94856f4e2f33aeaef47e7bb4a3a13e86162b828',
    4501: 'cdb65582ef0eaa60fa28cdfa3d6838261b50f8ed8d510033bb5ee5b0a3aec925',
    4711: '2224751d76024e0534f175763650ee5005c7fbc10583d0ffaedf1c119b5de2eb',
    5400: 'f488df87f997bf54398dd3146d5fe9ac473d8c100a28ce8f28ea89daf5b7bb54',
    6600: '9d10c691323a062a32bd7499e35e595024ea1bf3eda2cb7f9bd64191c7526a87',
    6661: '63934f87001fb9e443e738eaa83e541a7f6b564fee56e1bf6c1b09dc4fbdc350',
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
        if hashlib.sha256(buf).hexdigest()!=expected:
            raise ValueError(f'Inspect frame {n} for visual changes')
        samples[n] = np.frombuffer(buf,dtype='uint32').copy().reshape(180,320)
    y,x = np.where(samples[4501]!=samples[4711])
    if not (len(y)>0 and min(x)>180 and 90<min(y)<max(y)<145):
        raise ValueError('Dropout movement outside crown area')
    print(len(GOLD),'golden frames matched, changed pixels in crown area:',len(y))


if __name__=='__main__':
    check()
