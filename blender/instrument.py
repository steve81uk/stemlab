"""Rehearsal room as instrument. Rear resonators, sequencer windows and key stage."""
from math import sin,cos,pi
from app.score import key_level
from ink import BONE, INK


def resonators(d,c,rim,lamp):
    if c.instrument<=0:
        return
    for i in range(15):
        x=42+86*i
        width=(9+17*c.bass)*c.instrument
        height=110+110*(1+sin(i*.94+c.clock*1.8))*c.melody+69*c.bass
        d.box(INK,x-width,467-height,width*2,height,.27)
        d.line(rim,2,x-width,467,x-width,467-height,x+width,467-height,a=.39*c.instrument)
        d.line(lamp,4,x-width,467-height,x+width,467-height,a=.56*c.instrument)
        d.line(lamp,1,x,467-height,x,467,a=.27*c.instrument)


def window(d,x,c,rim,lamp):
    if not c.instrument:
        return
    for row in range(4):
        for col in range(2):
            index=row*2+col
            if x>640:
                index=7-index if c.harmony>.5 else (index+3)%8
            hit=index==c.step%8
            glow=.12*c.melody+(.34+.42*c.pulse if hit else .035)
            d.box(lamp if hit else rim,x+4+col*74,49+row*60,65,55,glow*c.instrument)


def keyboard(d,c,rim,lamp):
    if not c.instrument:
        return
    # Converging key edges, each anchored to the same vanishing point.
    for j in range(-6,7):
        k=key_level(c,j+6)
        a=640+(j-.5)*77
        b=640+(j-.5)*151
        top=502+9*k
        d.poly(BONE,a,top,a+76,top,b+149,724,b,724,a=c.instrument*.21)
        d.line(INK,3,a,top,b,724,a=c.instrument*.9)
        if k:
            d.poly(lamp if c.harmony>.5 else rim,a,top,a+76,top,b+149,724,b,724,a=k*.76*c.instrument)
            d.line(BONE,4,a,top,a+76,top,a=c.instrument)
    for j in range(-5,7):
        if (j+6)%7 in (0,3):
            continue
        a=640+(j-.5)*77
        b=640+(j-.5)*107
        d.poly(INK,a-19,499,a+19,499,b+28,594,b-28,594,a=.92*c.instrument)
        d.line(lamp,2,b-26,590,b+25,590,a=.47*c.instrument)


def tether(d,start,end,t,amount):
    # A single vibrating brass string catches the paw, then slackens.
    if amount<=0:
        return
    pts=[]
    for i in range(33):
        u=i/32
        sag=sin(pi*u)*(64*(1-amount)+sin(t*15+u*4*pi)*6*amount)
        pts.extend((start[0]+(end[0]-start[0])*u,start[1]+(end[1]-start[1])*u+sag))
    d.line(INK,9,*pts,a=.72*amount)
    d.line('ffd484',4,*pts,a=amount)
    for x,y in (start,end):
        d.oval('ffe094',x,y,12,12,.38*amount)
        d.oval(BONE,x,y,6,6,amount)


def cadence(d, t, lamp):
    """A suspended five-line stave gathers into one point at the shared bow."""
    from app.reactions import hold
    amount=hold(t,216.31,219.52,.47)
    if not amount:
        return
    for line in range(-2,3):
        pts=[]
        for i in range(33):
            u=i/32
            height=sin(pi*u)*(110-33*line)*amount
            pts.extend((567+352*u,425-height+line*9))
        d.line(lamp,2,*pts,a=.43*amount)
    # Two notes leave their respective instruments and resolve as a chord.
    for sign in (-1,1):
        u=.5+sign*(.46-.42*amount)
        y=425-sin(pi*u)*(110-16*sign)*amount
        with d.at(567+352*u,y,-.21,amount):
            d.oval('100f19',0,0,14,10)
            d.oval(BONE,0,0,12,8)
            d.line(BONE,4,10,0,10,-38)


def slip(t):
    from app.reactions import hold
    return (.104*hold(t,61.51,68.99,.87)
            -.082*hold(t,97.21,100.47,.43)
            +.052*hold(t,132.78,133.15,.12)
            -.046*hold(t,133.25,133.64,.14))
