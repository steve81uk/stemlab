from math import sin,cos,pi
from ink import INK,BONE
from instrument import keyboard, window, resonators

GOLD='f8b34a'


def crown(d):
    d.poly(GOLD,-32,10,-41,-24,-14,-8,0,-36,16,-9,41,-25,31,10,edge=4)
    d.box('ffe895',-34,6,68,9,edge=2)
    d.oval('ec4347',0,-4,5,7,edge=2)
    for x,y in [(-40,-25),(0,-37),(41,-25)]:
        d.oval('fff19a',x,y,4,4)


def king(d,s,t,u,beat,lamp):
    hands(d,t)
    swing=cos(beat)*(1-.78*d.calm) if s!=16 else .08*cos(beat)
    d.poly('502632',-88,0,-28,-212,33,-212,91,0,edge=5)
    d.poly('ac5031',-88,0,-28,-212,7,-212,60,0,edge=4)
    for j in range(7):
        d.line('f6a34d',1.5,-80+21*j,-6,-21+4*j,-200,a=.65)
    d.poly('351c28',-54,-38,-22,-196,1,-196,39,-38,edge=3)
    d.box(INK,-96,-11,192,21,edge=3)
    d.box(lamp,-93,-9,183,4)
    for j in range(9):
        d.line(GOLD,2,-16-j*2,-184+j*14,-9-j*2,-184+j*14)
    for x in (-39,15):
        if d.calm>.7:
            d.line(BONE,4,x-12,-89,x,-84,x+12,-89)
        else:
            d.oval(BONE,x,-89,18,13,edge=3)
            d.oval(INK,x-6,-88,5,9)
        sign=1 if x<0 else -1
        d.line(INK,7,x-21,-105-sign*6,x+17,-105+sign*6)
    from app.reactions import hold
    grin=hold(t,55.32,60,.35)+hold(t,138.16,140.6,.3)+hold(t,202.35,223.45,.25)
    d.line(INK,5,-35,-21-grin*15,-12,-29+grin*12,12,-25-grin*17)
    if grin>.6:
        d.line(BONE,2,-30,-32,-12,-21,9,-36)
    with d.at(-11,-54,.44*swing):
        d.line(INK,12,0,0,0,-214)
        d.line('ffe7ae',6,0,0,0,-214)
        d.box(GOLD,-21,-183,42,27,edge=4)
        d.line('fff0c4',3,-16,-178,10,-178)
        d.oval(GOLD,0,0,12,12,edge=3)
        if s<14:
            d.oval(INK,0,-190,30,7,.55)
            with d.at(0,-204,.14*sin(3*t)+(.32*u if s==9 else 0)):
                crown(d)


def chair(d,fold=1):
    for x in (50,-61*fold):
        d.oval(INK,x,2,23,6,.6)
    d.oval(INK,0,-95,58,8,.36)
    d.line('100f19',14,-60,-206,-24,-90,50,0)
    d.line('a96842',8,-60,-206,-24,-90,50,0)
    d.line(INK,14,55*fold,-100,-61*fold,0)
    d.box('904128',-62,-206,104,46,edge=6)
    d.box('c17b43',-54,-198,85,5)
    d.box('a85834',-55,-103,118,15,edge=5)


def room(d,s,t,u,beat,palette,pan):
    dark,wall,rim,lamp=palette
    paper=s==16
    d.box(d.grad([dark,wall,dark],720),0,0,1280,720)
    with d.at(-pan*100,0):
        # Acoustic panelling, arched practice room window and amber light shafts
        for x in range(-200,1550,90):
            x+=6*d.music.instrument*d.music.bass*sin(x*.03)
            d.box(INK,x,0,8,500,.26)
            d.box(rim,x+9,0,2,500,.18)
            d.box(dark,x+17,295,65,178,.37)
        resonators(d,d.music,rim,lamp)
        d.box(INK,-160,474,1650,25)
        d.box(lamp,-160,476,1650,3,.55)
        for x in (109,1050):
            d.box(dark,x-12,35,175,273,edge=6)
            d.box(d.grad([wall,rim],244,46),x,46,150,244)
            for j in range(8):
                d.box(dark,x+j*18,290,16,-23-61*abs(sin(x+j)),.6)
            window(d,x,d.music,rim,lamp)
            d.box(INK,x+68,40,9,252)
            for y in (91,175,228):
                d.box(dark,x,y,153,7)
            d.poly(rim,x,180,x+148,180,x+310,530,x+63,530,a=.083)
        # Upright piano, keys and brass pedals
        d.box(INK,3,313,329,221,edge=4)
        d.box(wall,10,322,312,74)
        d.box('171725',18,330,297,56)
        d.line(GOLD,2,32,352,287,352)
        d.box('352432',-6,300,346,14)
        for j in range(35):
            d.box(BONE,14+9*j,400,8,22,.83)
            if j%7 not in (2,6):
                d.box(INK,20+9*j,398,5,15)
        for x in (142,169,196):
            d.box(GOLD,x,502,12,17)
    d.box(d.grad([wall,dark,INK],224,496),0,496,1280,224)
    for i in range(-15,16):
        d.line(INK,2,640+i*47,496,640+i*200,720,a=.55)
    for y in (505,520,547,595,675):
        d.line(INK,3,0,y,1280,y,a=.5)
        d.line(lamp,1,0,y+3,1280,y+3,a=.17)
    keyboard(d,d.music,rim,lamp)
    for x in (430,850):
        d.poly(lamp,x-52,70,x+52,70,x+341,596,x-341,596,a=.075)
        d.oval(lamp,x,561,289,56,.082)
        d.line(INK,6,x,0,x,48)
        d.oval(lamp,x,69,47,14)
        d.poly(dark,x-62,71,x-21,32,x+21,32,x+62,71,edge=5)
    # Ticks materialise in packets of eight.
    if 4<=s<=9 or s>=15:
        count=min(48,int(max(0,t-41.6)*.88))
        if s in (6,9):
            count=8+int(u*40)
        if s>=17:
            count=int(24*max(0,1-u*2.45)) if s==17 else 0
        if s==16:
            count=max(0,48-int(u*76))
        for k in range(count):
            x=517+(k%8)*34+(7 if k%8>=3 else 0)+(7 if k%8>=6 else 0)
            y=100+(k//8)*49
            if s==17:
                x=167+(k%6)*29
                y=103+(k//6)*41
            with d.at(x,y,(.24 if k%8==7 else -.06)+.05*sin(beat+k),.8 if s==17 else 1):
                d.box(INK,4,6,25,37,.68)
                d.box(BONE,0,0,24,36)
                if s in (6,9,17):
                    # One juror casts a vote for each sung tick.
                    yes=(k+d.tick)%3!=0
                    d.box('214254' if yes else '9b302d',1,1,22,34)
                    for eye in (7,17):
                        d.oval(BONE,eye,10,3,4)
                    if yes:
                        d.line(BONE,3,5,23,10,29,19,17)
                    else:
                        d.line(BONE,3,6,19,18,30)
                        d.line(BONE,3,6,30,18,19)
                else:
                    d.line('bc4333',4,8,28,15,7)
    if paper:
        for j in range(16):
            x=j*86
            d.poly('ffe9ac',x,0,x+27,720,x+84,720,a=.08)
            d.line('ffeac7',2,x,0,x+27,720,a=.35)
    for k in range(56):
        d.oval(lamp,(k*331+10*t)%1280,(k*147-11*t)%680,1.6,1.6,.36)


def streaks(d,t,palette):
    for k in range(64):
        a=k*2.4
        r=180+140*(1+sin(k*121+t*15))
        with d.at(480,315,a):
            d.poly(palette[k%4],r,0,1100,-3-k%13,1100,12,a=.7)


def wings(d,pan,t,lamp):
    """Near music stands pass faster than the window mullions."""
    for side in (1,-1):
        shift=side*(pan*370+12*sin(t*.48))
        with d.at(0 if side==1 else 1280,0,0,side,1):
            with d.at(-27+shift,594,.17):
                d.line(INK,21,27,12,27,197)
                d.oval(INK,27,81,29,14)
                d.box('080d19',-148,-88,287,147,edge=4)
                d.line(lamp,3,-110,-85,136,-85,a=.36)
                d.box('202436',-82,-75,193,111)
                for row in range(3):
                    for k in range(5):
                        y=-61+row*31+k*3
                        d.line(BONE,1,0,y,101,y,a=.28)
                    for j in range(6):
                        x=j*17+5
                        y=-54+row*31+6*sin(j*3+row)
                        d.oval(BONE,x,y,4,2,.4)
                        d.line(BONE,1,x+3,y,x+3,y-10,a=.42)
                d.box('090b14',-156,28,301,24)
                d.line(lamp,3,-103,29,145,29,a=.21)


def hands(d,t):
    from app.reactions import hold
    reveal=hold(t,136.33,138.06,.24)
    if not reveal:
        return
    for side in (-1,1):
        with d.at(side*48,-65,0,side,1):
            x=16+86*reveal
            y=-55*reveal+sin(19*t)*6
            d.line(INK,17,0,0,x*.64,12,x,y)
            d.line(GOLD,9,0,0,x*.64,12,x,y)
            with d.at(x,y,.2*sin(t*16),reveal):
                for k in range(4):
                    d.line(INK,15,-12+8*k,-3,-18+13*k,-28+abs(1.5-k)*6)
                    d.line(BONE,9,-12+8*k,-3,-18+13*k,-28+abs(1.5-k)*6)
                d.oval(BONE,0,1,19,18,edge=3)
                d.line(INK,4,-8,4,0,-5,9,1)
