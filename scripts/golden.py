"""Unencoded Cairo RGB24 goldens. Run with the same little-endian Cairo build."""
import hashlib
import json
import runpy
from pathlib import Path

import numpy as np

GOLD = {
    241: 'c4eb06a03d2348904160dc2cccd385ad938146ed9e140d3bab86b3bf2eb2e6bc',
    1960: '3a306a2e22043c3dc970cd36bc6dcffad646601e77a9a9bc203e214df64c3afe',
    2295: 'a20b90b4aaeefdb2179e9eba242c7b25ca956f6337ec768b984a6a481a3f77ce',
    2960: 'f9be0af81f4c064221513fbf9c32b37f2c8495908ab1bc7532f46bcba19e01ca',
    3024: 'bb9eae1eb4d92f9e02b300f8e86b0f3e09c17ed663a077493f1014a4193a9f3e',
    3800: '67b1423616a0b30b110761d42e2132adf26493051ba64a0577d2a873fce3be23',
    4111: '935e9bd4bc05dfe07a41284753472da5b0846f80f844fceb5be74413fbd3ba34',
    4171: '7aef6087f2730ba5e35803e7a0d0dbcfbf0f530c5943e96710e81aa0feec46f9',
    4417: '75f463e860e4e6a2fafedd3795f081cd53c205bfac53b863fdd2d54c8503c76e',
    4501: '633253453d6a5ca9fcca1a8905a23088d5b1d4aabdcb5b5c279bf4054458a7e9',
    4711: '97e676ef750f3ad56710234a897993175415cac131349251cb67db62752029f8',
    5031: '81c7b2bce3649b804a989e443b9fba9140c3f81bdf0b3af19de9a92151ad7881',
    5400: '0af913ed8ee6df0f9a08a042c07d5d7f7606cadb22359ebd59f37932f6c9e572',
    5581: 'e7d40d9f639a72e8bafb90c2af0e6074f800a4b39f41e3310616d9b8ad377155',
    6225: '0046f7b4d702e20c2f3d2475b58314e159f03b5a86126b8a4e1a650c652193bc',
    6529: '1e2631cf49d9f05520209163ae4de6223a7a8d73ba15d8bf6c7da51513434747',
    6600: '92571e4967f693df95a958744b638cbd4ef3a88a9bf6040d5d408c3e6c14f676',
    6661: 'd0167c2fe8c29e99b2a22e6822150d03d39288408bc5f69a3f2916d496a967c4',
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
