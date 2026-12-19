"""Blender background worker for the illustrated camera pass."""
import json
import sys
from math import cos, sin, pi
from pathlib import Path

here=Path(__file__).resolve().parent
sys.path[:0]=[str(here), str(here.parent)]
from app.performance import performance
from app.reactions import reaction, hold
from app.score import score, courtesy
from instrument import cadence, slip, tether
from verdict import appeal, penalty, origami, ease
from lettering import cut_letters, closing
LINES=json.loads((here.parent/'builds/pendulum/typography.json').read_text())['lines']
from app.art import palette
from app.camera import camera_at
from ink import Ink, INK, BONE
from wolf import wolf
from room import GOLD, king, room, chair, streaks, crown, wings


def frame(job, shot, number, width, height):
    d=Ink(width,height)
    if number == job.get('black_frame'):
        d.box('000000',0,0,1280,720)
        return d
    s=int(shot['id'][1:])
    t=(number-1)/job['fps']
    u=(number-shot['frame'])/max(1,shot['end_frame']-1-shot['frame'])
    actual=t
    if actual>=223.3 and width>=height:
        closing(d,actual)
        appeal(d,actual)
        return d
    if 149<=t<160:
        t=149
    if s==16:
        # Miniature theatre: the bridge's pulse only moves the folds.
        t=173.6+(actual-173.6)*.09
    d.c.translate(sin(int(t*12)*9.1)*.68,cos(int(t*12)*5.1)*.55)
    beat=pi*t*138/60
    act,weight,d.mouth=performance(LINES,149 if t==149 else actual)
    d.take=reaction(149 if t==149 else actual)
    d.pose=act,weight
    # A small counter-move precedes each accent. Keep the rest locked.
    d.prep = max((1-abs(t-line['accent']+.11)/.14 for line in LINES
                  if abs(t-line['accent']+.11)<.14),default=0)
    d.tick = sum(w['start']<=t for line in LINES for w in line['words']
                 if w['word'].strip('.,!?')=='tick')
    env=job['envelopes']
    d.music=score(env,actual)
    d.bow,reply=courtesy(actual)
    d.catch=hold(actual,205.64,208.98,.57)
    d.calm=hold(actual,216.37,219.51,.56)
    k=int(t*env['rate'])
    if s==16:
        k=int(actual*env['rate'])
    values=[env['stems'][key][k] for key in ('vocals','drums','bass','melodic')]
    rap=shot['director_id']=='kinetic-maximalist'
    paper='papercraft' in shot['look']
    colors=palette(shot)
    dark,wall,rim,lamp=colors
    cam=camera_at(shot,0 if s==15 else .3*u if s==16 else u)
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
    # Reframe on cut boundaries without retiming the parent or changing the actor's line.
    children=shot.get('shots',[])
    cut=next((n for n,child in enumerate(children) if child['start']<=actual<child['end']),0)
    if children and width>=height:
        if shot['shot_type']=='wide':
            scale*=[1,1.12,1.03][cut]
            y=360+250*scale
        elif shot['shot_type']=='medium':
            scale*=[1,1.14,.88][cut]
            y=590+50*cut if cut else y
        elif cut:
            scale*=.83 if cut==1 else .96
            y=350+375*scale
    # Preserve room under the muzzle for the ticket even on the deepest bow.
    if width>=height:
        factor={10:.85,12:.85,18:.96}.get(s,1)
        scale*=factor
        y=60+(y-60)*factor
        if cut and s in (11,17):
            y+=48
    # Background parallax and a reverse axis during the cross-examination.
    reverse=s in (5,8,12)
    if cut==1 and s not in (1,14,18):
        reverse=not reverse
    d.reverse=reverse
    if reverse:
        d.c.translate(1280,0)
        d.c.scale(-1,1)
    depth=1 if shot['shot_type']=='wide' else 1.23 if shot['shot_type']=='medium' else 1.56
    roll=slip(t)
    # The walls lose their plumb line. Overscan prevents unpainted corners.
    with d.at(640,360,roll,depth*(1+.16*cut)*(1+1.83*abs(roll))):
        with d.at(-640,-360):
            room(d,s,t,u,beat,colors,pan)
    if s==1 and u<.53 and width>=height:
        with d.at(742,67):
            d.c.push_group()
            d.box(INK,-12,-30,464,113,.86)
            d.box(lamp,-12,-30,4,113)
            d.text('the absurdity bureau',rim,8,0,18)
            d.text('the pendulum leans',BONE,6,52,36)
            d.c.pop_group_to_source()
            d.c.paint_with_alpha(min(1,10*u,10*(.53-u)))
    if s in (6,9):
        # Paper dial turns a full revolution every eight eighth-notes.
        with d.at(1012,147,beat/4):
            for j in range(8):
                with d.at(0,0,j*pi/4):
                    d.box(lamp if j in (0,3,6) else BONE,-8,-92,16,33,edge=2)
        d.oval(INK,1012,147,49,49)
        d.text(f'{int(beat/pi*2)%8+1}',BONE,996,165,48)
    if s>=17:
        for j in range(23):
            with d.at(804,652,(j-11)*.095*(.2+min(1,u*4) if s==17 else 1.2)):
                d.poly(lamp if j%2 else wall,0,0,-28,-416,28,-416,a=.49)
                d.line(BONE,1,0,0,-28,-416,a=.4)
    with d.at(189,-85,0,.87):
        cadence(d,actual,lamp)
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
            with d.at(x+135*scale,y,0,scale):
                chair(d,min(1,2*u))
    if s==2:
        d.line('ff4339',4,938,y-82,938-418*min(1,u*3),y-86+3*sin(beat))
    if s==3:
        with d.at(x-50,y,0,scale):
            chair(d)
    portrait=width<height
    if portrait:
        x=573 if wide else 603
        if not wide:
            scale=min(1.13,scale*.48)
            y=248+369*scale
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
        wolf(d,s,t,max(0,(t-160)/13.6) if s==15 else u,beat,values,rim,paper)
    mx=925-230*pan+(-75 if cut==1 else 48 if cut==2 else 0)
    if s in (4,7,12,18):
        mx=990-220*pan-65*cut
    if s in (1,10):
        mx=1000-220*pan
    if s==5:
        with d.at(x+231,674,0,scale):
            d.poly('555462',-35,-46,34,-46,23,8,-24,8,edge=3)
            d.oval(INK,0,-46,34,6)
            for i in range(6):
                d.box(BONE,-16+3*i+46*sin(t*3+i),-75-(i+u*7)%6*26,18,21,edge=1)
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

        # Fold a flight of paper birds from the wall tally, one at a time.
        for j in range(7):
            v=(u*1.5-j*.09)
            if 0<v<1:
                drift=sin(j*2.4)
                bx=570+480*v+52*drift
                by=242+66*v-69*sin(pi*v)+53*drift+21*sin(9*v+j)
                size=(.76+.24*drift)*(1-ease((v-.85)/.15))
                if size>.001:
                    origami(d,bx,by,actual*.44+j,min(1,v*5),size)
    if s==3:
        mx-=150*min(1,3*u)
    if s==16:
        mx-=36*max(0,(u-.42)/.58)
    my=y if wide else 564
    ms=1.03*scale if wide else min(1.27,scale*.88)
    if portrait:
        mx=753
        ms=min(.49,ms)
    if wide:
        with d.at((925-36*min(1,u*2.3) if paper and not portrait else mx),my,0,scale):
            chair(d)
            if paper:
                d.poly(BONE,45,-90,80,-90,350,0,270,0,edge=2)
        seat=1 if not paper else ease((u-.4)/.5)
        my-=103*scale*seat
        d.oval(INK,mx,my+2,57*scale,7*scale,.79*seat)
    else:
        d.box(INK,mx-168,my+9,338,270)
        d.box('77402f',mx-178,my+6,355,22,edge=4)
        d.line(lamp,3,mx-173,my+11,mx+170,my+11)
    d.oval(INK,mx,my+8,99*ms,10*ms,.72)
    sway=.13*sin(beat) if s>=17 else 0
    with d.at(mx,my,sway-.27*reply,ms):
        pivot=d.c.user_to_device(-11,-54)
        king(d,s,t,u,beat,lamp)
    tether(d,d.c.device_to_user(*d.paw),d.c.device_to_user(*pivot),actual,d.catch)
    if s==14:
        issuer=d.c.user_to_device(mx,my-98*ms)
    if s==7 and cut==0:
        with d.at(760-116*u,439+260*u, .22-.51*u, .85):
            d.box(BONE,-67,-40,137,82,edge=4)
            d.line('a12e34',3,-59,-28,61,-28)
            d.text('fine', 'a12e34',-43,12,33)
            d.line('a12e34',3,-59,26,61,26)
    if s==4:
        with d.at(mx-33-120*u,215+440*u,5*u):
            d.box(BONE,-18,-23,36,46,edge=3)
            d.line('bc4333',5,-6,15,7,-13)
    if s==9 and u>.5:
        # A paper lasso follows the sliding weight and catches its crown.
        target=mx-11*ms+204*ms*sin(.44*sin(beat))
        d.line(BONE,9,675,145,818,175+40*sin(t*4),target,my-250*ms)
    if s==15 and actual>=160:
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
            v=min(1,(actual-149)/11)
            cx,cy,angle=1040-270*v+45*sin(9*v),y-12-abs(cos(14*v))*270*(1-v)**3,18*v
        elif s==16:
            cx,cy,angle=803,y-9,0
        else:
            cx,cy,angle=mx+124,my+38,.16
        if s==15:
            # At the end of the rest, a final hop carries it under a chair foot.
            travel=max(0,min(1,(u-.47)*2.5))
            cx+=travel*83
            cy-=44*abs(sin(travel*pi*3))*(1-travel)
            angle+=travel*1.2
        if s>=17:
            cx,cy=mx+109,my+70
            d.box('4e2634',cx-11,my+27,22,26,edge=3)
        altitude=max(0,y-cy-12) if wide else 0
        d.oval(INK,cx,y if wide else cy+18,35+altitude*.13,7,.68/(1+altitude*.028))
        with d.at(cx,cy,angle,.75 if wide else 1):
            crown(d)
    if s>=17:
        # Let the stage light catch the reunited pair.
        d.box('ffad4d',0,0,1280,720,.055)
    if rap and number-shot['frame']<2 and s in (10,14):
        d.box(BONE,0,0,1280,720,.42)
    if reverse:
        d.c.scale(-1,1)
        d.c.translate(-1280,0)
    if wide and not portrait and not paper:
        wings(d,pan,t,lamp)
    if s==14:
        penalty(d,t,d.c.device_to_user(*issuer),d.c.device_to_user(*d.paw))
    if s==18:
        appeal(d,actual)
    if s>=16 and actual<220.5:
        for line in LINES:
            if line['start']<=actual<line['end']:
                for w in line['words']:
                    if w['start']<=actual<w['end']:
                        # Keep the paper strip on the opposite side of the face.
                        shift=0 if portrait or s==16 else (-179 if reverse else 229 if s==18 else 179)
                        with d.at(shift,0):
                            cut_letters(d,w['word'],actual-w['start'],w['end']-w['start'],rim,s>=17)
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
