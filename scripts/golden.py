"""Unencoded Cairo RGB24 goldens. Run with the same little-endian Cairo build."""
import hashlib
import json
import runpy
from pathlib import Path

import numpy as np

GOLD = {
    3800: '330ccdfcb0c0115d630401720bfabb9987c188c43dc8334c7a64b00281b376b0',
    4501: 'a00faada6cec7630f4bc988399560ab565dc07bb332ebdb1cc7fe4fd5b81596e',
    4711: '6ebe754dcbcb4a3a6764826cf5e4017a0ddd1dfecb81e55afa2c547850bd5462',
    5400: '31f7eb0eb8a756f8853bf487ad6a76ef10a19555485bcf264b796dbea1131606',
    6600: '64821806382a6a1c95797f595e59797268f7006117e5d3ebdd8606f79ebd14c3',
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
    print('5 golden frames matched, changed pixels in crown area:',len(y))


if __name__=='__main__':
    check()
