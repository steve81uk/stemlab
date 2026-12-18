"""Blender background worker for the illustrated camera pass."""
import json
import sys
from math import cos, sin, pi
from pathlib import Path

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here), str(here.parent)]
from app.art import palette
from app.camera import camera_at
from ink import Ink, INK, BONE
from wolf import wolf
from room import GOLD, king, room, chair, streaks, crown


def frame(job, shot, number, width, height):
    d=Ink(width,height)
    if number == job.get('black_frame'):
        d.box('000000',0,0,1280,720)
        return d
    s=int(shot['id'][1:])
    t=(number-1)/job['fps']
    u=(number-shot['frame'])/max(1,shot['end_frame']-1-shot['frame'])
    beat=pi*t*138/60
    env=job['envelopes']
    k=int(t*env['rate'])
    values=[env['stems'][key][k] for key in ('vocals','drums','bass','melodic')]
    rap=shot['director_id']=='kinetic-maximalist'
    paper='papercraft' in shot['look']
    colors=palette(shot)
    dark,wall,rim,lamp=colors
    cam=camera_at(shot,u)
    pan=cam['x']/cam['frame_height']
    scale=720/(250*cam['frame_height'])
    x=436-pan*720
    y=360+cam['aim_z']*250*scale
    # The illustrated head centre sits at 1.5 m rather than the box rig's 1.8 m.
    # Compensate for the longer ears, stem-driven bow and foreshortened muzzle.
    if shot['shot_type']=='extreme close':
        scale*=.78
        x=372-pan*720
        y=331+(375+(cam['aim_z']-1.77)*250)*scale
    elif shot['shot_type']=='close':
        x=365-pan*720
        y=349+(375+(cam['aim_z']-1.64)*250)*scale
    elif shot['shot_type']=='medium':
        y-=35
    room(d,s,t,u,beat,colors,pan)
    if rap:
        d.box(wall,0,0,1280,720,.68)
        streaks(d,t,colors)
    # The two actors are staged on different depth planes in the tight two-shots.
    wide=shot['shot_type']=='wide'
    if wide:
        x=440-pan*720
        if s==13:
            x+=100*sin(beat/2)
        if s==2:
            with d.at(x+125,y,0,scale):
                chair(d,min(1,2*u))
    if s==3:
        with d.at(x-10,y,0,scale):
            chair(d)
    portrait=width<height
    if portrait:
        x=588
        if not wide:
            scale*=.55
            y=254+373*scale
    d.oval(INK,x,y,132*scale,18*scale,.72)
    if s==13:
        for i in (3,2,1):
            with d.at(x-i*96,y,0,scale):
                d.c.push_group()
                wolf(d,s,t-.13*i,u,beat-i*.8,values,rim,False)
                ghost=d.c.pop_group()
                d.color(rim,.15*(4-i))
                d.c.mask(ghost)
    if paper:
        with d.at(x+12,y+15,0,scale):
            d.c.push_group()
            wolf(d,s,t,u,beat,values,rim,True)
            pattern=d.c.pop_group()
            d.color(INK,.6)
            d.c.mask(pattern)
    with d.measure("wolf"), d.at(x,y,0,scale):
        wolf(d,s,t,u,beat,values,rim,paper)
    mx=925-230*pan
    if s in (4,7,12,18):
        mx=990-220*pan
    if s in (1,10):
        mx=1000-220*pan
    if s==5:
        with d.at(x+235,y-120,0,scale):
            d.poly('555462',-35,-46,34,-46,23,8,-24,8,edge=3)
            d.oval(INK,0,-46,34,6)
            for i in range(6):
                d.box(BONE,-16+3*i,-75-(i+u*7)%6*26,18,21,edge=1)
    if s==8:
        with d.at(x+210,y,0,scale):
            chair(d)
            d.poly(BONE,-190+127*u,0,-168+127*u,-9,-150+127*u,0)
    if s==1:
        with d.at(645,685,.11*(1-min(1,u*3))):
            d.box('804530',-161,-20,356,40,edge=5)
            d.line(GOLD,2,-156,-16,192,-16)
    if s==16:
        # Folding ramp and theatrical cut-paper wings, revealed without cutting.
        for side in (0,1280):
            with d.at(side,0,0,1 if side==0 else -1,1):
                for i in range(5):
                    w=(205+50*sin(u*2*pi)-i*28)
                    d.poly([wall,dark,rim,'cf9666',BONE][i],0,0,w,0,w*.55,420,w,720,0,720,edge=2)
                    d.line('ffdfa7',2,w,0,w*.55,420,w,720)

    if s==3:
        mx-=90*min(1,3*u)
    if s==16:
        mx-=180*max(0,(u-.42)/.58)
    my=y if wide else 564
    ms=1.03*scale if wide else min(1.27,scale*.88)
    if portrait:
        mx=740
        ms=min(.49,ms)
    if wide:
        with d.at((925-180*min(1,u*2.3) if paper and not portrait else mx),my,0,scale):
            chair(d)
            if paper:
                d.poly(BONE,45,-90,80,-90,350,0,270,0,edge=2)
        my-=109*scale if not paper else 109*scale*min(1,max(0,(u-.4)/.5))
    else:
        d.box(INK,mx-168,my+9,338,270)
        d.box('77402f',mx-178,my+6,355,22,edge=4)
        d.line(lamp,3,mx-173,my+11,mx+170,my+11)
    with d.at(mx,my,.13*sin(beat) if s>=17 else 0,ms):
        king(d,s,t,u,beat,lamp)
    if s==4:
        with d.at(mx-33-120*u,215+440*u,5*u):
            d.box(BONE,-18,-23,36,46,edge=3)
            d.line('bc4333',5,-6,15,7,-13)
    if s==9 and u>.5:
        # A paper lasso follows the sliding weight and catches its crown.
        target=mx-11*ms+204*ms*sin(.44*sin(beat))
        d.line(BONE,9,675,145,818,175+40*sin(t*4),target,my-250*ms)
    if s==15 and u>.44:
        # The unpaid tallies fall as drums return. No cut in the wide.
        for i in range(28):
            phase=(u-.44)*2.2-i*.021
            if 0<phase<1:
                with d.at(524+i%8*34+70*sin(phase*5),111+phase*520,phase*10):
                    d.box(BONE,-10,-15,20,30)
                    d.line(wall,3,-6,8,4,-9)
    if s in (5,6,9,11,13):
        for i in range(14):
            phase=(i/14+t*.16)%1
            px=1340-1450*phase
            py=114+61*sin(phase*8+beat*.5)+phase*223
            if abs(px-x)<148*scale:
                py-=185*scale
            with d.at(px,py,phase*13):
                d.box(BONE,-12,-19,24,38,edge=2)
                d.line('cc3636',4,-5,11,5,-11)
    if s>=14:
        if s==14:
            cx,cy,angle=mx+100*u,239-430*u,8*u
        elif s==15:
            v=min(1,u*2.35)
            cx,cy,angle=1040-270*v+45*sin(9*v),y-12-abs(cos(14*v))*270*(1-v)**3,18*v
        elif s==16:
            cx,cy,angle=803,y-9,0
        else:
            cx,cy,angle=mx+124,my+38,.16
        with d.at(cx,cy,angle,.75 if wide else 1):
            crown(d)
    if rap and number-shot['frame']<2 and s in (10,14):
        d.box(BONE,0,0,1280,720,.42)
    # Darken the frame corners without closing down the actors.
    import cairo
    g=cairo.RadialGradient(640,345,265,640,345,752)
    g.add_color_stop_rgba(0,0,0,0,0)
    g.add_color_stop_rgba(1,0,0,.04,.76)
    d.box(g,0,0,1280,720)
    return d


if __name__=='__main__':
    job_path,scene_id,start,end,w,h,out=sys.argv[sys.argv.index('--')+1:]
    job=json.loads(Path(job_path).read_text())
    scene=next(s for s in job['scenes'] if s['id']==scene_id)
    bounds=[]
    for n in range(int(start),int(end)+1):
        picture=frame(job,scene,n,int(w),int(h))
        picture.surface.write_to_png(str(Path(out)/f'{n:06d}.png'))
        bounds.append(picture.bounds)
    (Path(out)/'bounds.json').write_text(json.dumps(bounds))
