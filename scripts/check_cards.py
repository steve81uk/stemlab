"""Sample real libass pixels at 3 Hz for every delivery card."""
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
import yaml

from scripts.typeplan import FONTS, PACK


def check(profile,p,fonts):
    w,h=p['width']//3,p['height']//3
    key=profile.replace(':','x')
    vf=f'ass={PACK}/lyrics-{key}.ass:fontsdir={fonts}'
    cmd=['ffmpeg','-v','error','-filter_threads','1','-f','lavfi','-i',
         f'color=s={w}x{h}:r=3:d=226','-vf',vf,'-pix_fmt','gray','-f','rawvideo','-']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        hits=[]
        for i in range(678):
            pixels=np.frombuffer(proc.stdout.read(w*h),np.uint8).reshape(h,w)
            y,x=np.where(pixels>45)
            if len(x):
                hits.append([x.min()/w,1-(x.max()+1)/w,y.min()/h,1-(y.max()+1)/h])
    if proc.returncode or not hits:
        raise RuntimeError(key)
    limits=p['safe_zone_percent']
    margins=np.min(hits,axis=0)*100
    print(key,len(hits),'visible samples. Minimum left/right/top/bottom %',margins.round(2))
    if any(a<limits[b] for a,b in zip(margins,['left','right','top','bottom'])):
        raise ValueError(f'Unsafe glyph in {key}')


if __name__=='__main__':
    with TemporaryDirectory() as fonts:
        from pathlib import Path
        for font in FONTS.glob('*/*.ttf'):
            (Path(fonts)/font.name).symlink_to(font)
        for key,p in yaml.safe_load((PACK/'delivery/profiles.yaml').read_text())['profiles'].items():
            check(key,p,fonts)
