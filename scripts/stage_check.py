"""Check the held background and moving upper lettering before video compression."""
import json
import runpy
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import numpy as np


def alpha(ctx):
    surface=ctx.get_group_target()
    surface.flush()
    return np.frombuffer(surface.get_data(),dtype=np.uint8).reshape(180,-1)[:,3::4].copy()


def main():
    stage=runpy.run_path('blender/animatic.py')
    job=json.loads(Path('builds/pendulum/blender_job.json').read_text())
    frame=stage['frame']
    hold=job['scenes'][14]
    # Compare every held frame outside the crown path and its projected shadow.
    base=None
    for i in range(149*30,160*30):
        pic=frame(job,hold,i+1,320,180)
        pic.surface.flush()
        pixels=np.frombuffer(pic.surface.get_data(),dtype=np.uint32).copy().reshape(180,320)
        pixels[48:146,173:287]=0
        if base is None:
            base=pixels
        elif not np.array_equal(base,pixels):
            raise ValueError(f'Background shifted at frame {i+1}')
    print('330 dropout frames stationary outside crown corridor',flush=True)

    masks={}
    original=stage['Ink'].measure

    @contextmanager
    def capture(d,name):
        with original(d,name):
            yield
            if name=='head':
                masks[name]=alpha(d.c)

    def letters(d,*args):
        d.c.push_group()
        stage['cut_letters'](d,*args)
        masks['type']=alpha(d.c)
        d.c.pop_group_to_source()
        d.c.paint()

    collisions=[]
    checked=0
    with patch.object(stage['Ink'],'measure',capture),patch.dict(frame.__globals__,cut_letters=letters):
        for shot in job['scenes'][15:]:
            for n in range(shot['frame'],shot['end_frame']):
                masks.clear()
                frame(job,shot,n,320,180)
                if 'type' in masks:
                    checked+=1
                    area=np.count_nonzero((masks['head']>127)&(masks['type']>127))
                    if area:
                        collisions.append((int(area),n))
    print(checked,'upper lettering frames,',len(collisions),'head overlaps')
    if not checked or collisions:
        raise ValueError(sorted(collisions,reverse=True)[:10])


if __name__=='__main__':
    main()
