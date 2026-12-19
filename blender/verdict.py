"""A single red ballot travels from the metronome to the closing verdict."""
from math import sin, pi
from ink import INK, BONE

RED = 'ae3032'


def ease(t):
    v = max(0,min(1,t))
    return v*v*(3-2*v)


def bird(d,x,y,t,size,fold=1):
    with d.at(x,y,.14*sin(t*6),size):
        wing = (35+25*sin(t*6))*fold
        d.poly(INK,-52,8,12,30,48,1,8,13,a=.57)
        d.poly(BONE,-58,-16,2,4,34,-20,52,-12,33,-10,10,23,edge=2)
        d.poly('d5a569',-44,1,-23,-wing,13,19,edge=2)
        d.poly(BONE,-12,17,14,-wing,23,4,edge=2)
        d.line(RED,4,-7,8,13,-wing*.65)
        d.oval(INK,34,-15,2,2)


def ballot(d,x,y,angle,size,caption):
    with d.at(x,y,angle,size):
        d.box(INK,-95,-26,204,79,.52)
        d.box(BONE,-102,-38,204,76,edge=3)
        d.box(RED,-94,-30,188,60)
        d.box(BONE,-90,-26,180,52)
        d.text(caption,RED,-74,10,29)
        for side in (-102,102):
            d.oval(INK,side,0,8,8)


def penalty(d,t,source,paw):
    # Both anchors have been transformed out of the reverse camera.
    flight = ease((t-145.66)/1.02)
    crush = ease((t-147.3)/.54)
    x = source[0]*(1-flight)+paw[0]*flight
    y = source[1]*(1-flight)+paw[1]*flight-162*sin(pi*flight)
    if t<145.66:
        return
    if crush<.96:
        ballot(d,x,y,-.16+flight*.32+crush,.96-.8*crush,'penalty' if t<146.78 else 'pause')
    if crush>.55:
        with d.at(x,y,t*3,.88):
            d.poly(BONE,-23,-5,-8,-22,7,-12,21,-17,15,10,-4,23,-15,13,edge=3)
            d.line(RED,4,-14,-5,8,3,1,14)
            for i in range(7):
                with d.at(0,0,i*2*pi/7):
                    r=26+ease((t-147.6)/.46)*58
                    if r<84:
                        d.line(BONE,4,r,0,r+17,0)


def appeal(d,t):
    if 220.5<=t<224.55:
        take=ease((t-220.5)/1.45)
        fly=ease((t-221.95)/2.6)
        x=900-260*take+468*ease(fly/.49)-255*ease((fly-.81)/.19)
        y=204-65*take+336*ease((fly-.38)/.43)
        if take<1:
            ballot(d,640,142,.08,.72,'last vote')
        bird(d,x,y,t,1.1+.48*fly)
        if take>=1:
            ballot(d,x+53*(1-fly),y+4,-.15,.38+.57*fly,'last vote')


def origami(d,x,y,t,phase,scale):
    """Fold corners around a spine before releasing the wings."""
    crease=ease(phase*2)
    lift=ease((phase-.42)/.58)
    if lift>=1:
        bird(d,x,y,t,scale)
        return
    with d.at(x,y,.14*sin(t*6)*lift,scale):
        tip=19*(1-crease)
        d.poly(INK,-54,21,0,29,54,21,0,-6,a=.5)
        d.poly(BONE,-58,-tip,0,-21,56,-tip,56,tip,1,22,-58,tip,edge=2)
        d.line(RED,3,-49,0,48,0)
        for side in (-1,1):
            with d.at(0,0,0,side,1):
                d.poly('e7b878',0,-20,55,-tip,9,18*crease,edge=1)
                d.line(BONE,2,0,-19,8,18*crease)
        if lift:
            wing=(35+25*sin(t*6))*lift
            d.poly('d5a569',-44,1,-23,-wing,13,19,edge=2)
            d.poly(BONE,-12,17,14,-wing,23,4,edge=2)
            d.line(RED,4,-7,8,13,-wing*.65)
            d.poly(BONE,12,8,34,-20*lift,52,-12*lift,33,-10*lift,edge=1)
            d.oval(INK,34,-15*lift,2,2)
