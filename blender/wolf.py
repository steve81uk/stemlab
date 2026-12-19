"""Wolfgang. Head and hand coordinates are local to individual articulated pivots."""
from math import sin, cos, pi, atan2
from app.performance import POSES
from app.reactions import clap, hold, reaction
from ink import INK, BONE

FUR = '65748a'
WHITE = 'e8dfcc'
CYAN = '46f8fe'
SUIT = '202737'


def face(d, t, s, vocal, beat, gaze, rim, paper):
    eye,brow,turn,ears=d.take
    gaze=gaze*(1-eye)-5*eye
    # asymmetric ears, swept locks, pale ruff
    for sign in (-1,1):
        with d.at(43*sign,-39,sign*(.06+.11*max(0,cos(t*4+sign))**15+.42*ears[int(sign>0)]+.12*turn),sign,1):
            d.poly(FUR,-27,15,13,-63,23,-38,26,3,edge=4)
            d.poly('38293b',-13,3,12,-47,18,-5)
            d.poly('be8778',-6,-6,11,-31,8,-13,16,-17,15,-1)
            d.line(rim,2,14,-57,21,-30,21,-14)
    d.poly(FUR,-63,-28,-47,-56,-24,-63,-37,-75,-4,-68,-11,-83,21,-70,47,-63,64,-35,
           82,-15,72,-15,93,8,72,6,85,31,55,28,64,49,21,65,-9,71,-52,53,-48,44,-82,38,-73,25,
           -99,24,-77,2,-90,2,-63,-21,edge=4)
    d.poly('39465e',-55,-43,-9,-61,8,-49,-27,-37,-7,-32,-41,-17,-62,21,-78,20,-62,2,-73,4)
    d.poly('93a5b3',-3,-59,41,-59,64,-27,40,-37,47,-28,16,-43,19,-33)
    d.line(rim,3,33,-65,49,-61,64,-36,77,-20)
    d.poly(WHITE,-76,20,-37,4,-19,10,14,24,45,13,69,0,61,14,76,23,51,22,56,36,
           17,62,-35,42,-29,32,-65,32,-51,22)
    d.poly('969caa',-65,24,-33,22,-11,33,10,56,-32,39,-26,30,-56,31)
    blink = max(.04, min(1, abs((t+.31)%3.13-1.565)*14))
    blink=max(blink,eye*.96)*(1-.94*d.bow)
    if s==10 and t<125.4:
        blink = .07
    for i,x in enumerate((-16,43)):
        if d.reverse:
            i=1-i
        with d.at(x-10*turn,-10+2*turn,0,1+.09*turn,1+.23*brow):
            if i:
                d.poly(INK,-18,-8,2,-21,20,-12,17,8,0,16,-17,7)
                d.oval(CYAN,0,0,15,15,.32)
                d.oval(INK,0,0,12,12)
                d.line(CYAN,1.6,12,5,18,12,28,8)
            with d.at(0,0,0,1,blink):
                d.poly(INK,-21,-7,15,-9,19,0,8,9,-9,8)
                d.poly(CYAN if i else 'fff0c7',-16,-3,15,-5,10,4,-2,6,-11,4)
                d.oval('07616b' if i else 'd77a26',4+gaze,0,6,6)
                d.oval(INK,5+gaze,0,3,5)
                d.oval('ffffff',7+gaze,-2,2,2)
            lift = -10 if not i and s in (7,14,15,18) else 0
            lift+=(-11 if not i else 4)*brow+1.7*sin(t*3+i)
            d.poly(INK,-23,-17+lift,-10,-20+lift,18,-12,21,-6,-18,-12+lift)
    # Foreshorten the snout and bring the nose under the eyes for a camera take.
    with d.at(-19*turn,1*turn,0,1-.27*turn,1):
        muzzle(d,paper,vocal)


def muzzle(d,paper,vocal):
    # elongated muzzle with independently opening lower jaw
    mouth=getattr(d,'mouth','seal')
    gap={'open':15+7*vocal,'round':14,'smile':6,'seal':0,'bite':3,'teeth':5}[mouth]
    d.poly(WHITE,-9,30,64,30,57,42+gap,23,46+gap,1,39+gap,edge=3)
    d.poly(INK,-8,30,63,28,54,37+gap,24,39+gap,0,35)
    if gap>6:
        d.oval('bb5a56',34,35+gap,15,gap*.24)
        d.poly(BONE,43,33,51,32,47,40)
    d.poly('faf0d6',-12,22,9,10,19,-4,34,0,51,10,78,13,72,28,57,35,17,34,-10,30,-19,22)
    d.line(INK,2.7,-15,27,13,33,42,35,65,32,73,26)
    d.poly(INK,51,11,72,7,83,11,77,22,65,26,54,21)
    if mouth=='seal':
        d.poly(WHITE,-8,32,61,34,53,41,19,42,edge=1)
    elif mouth=='round':
        d.oval(WHITE,31,40,32,10)
        d.oval(INK,39,40,11,10)
        d.oval('b35857',40,46,6,2)
    elif mouth in ('teeth','bite','smile'):
        d.line('fffbec',4 if mouth!='bite' else 2,14,35,43,38,53,36)
    d.line('768599',2,59,13,72,11,77,13)
    for x,y in [(27,21),(40,23),(33,27)]:
        d.oval(FUR,x,y,1.3,1.3)
    if not paper:
        for k in range(6):
            d.line(WHITE,1,-41,19+k*2,-93-k*3,9+k*6,a=.57)


def arm(d, shoulder, elbow, hand, rim, point):
    # The upper arm follows the wrist with a smaller arc at the shoulder.
    side=1 if shoulder[0]>0 else -1
    lift=max(-24,min(29,(-hand[1]-72)*.32))
    shoulder=(shoulder[0]+side*lift*.16,shoulder[1]-lift*.41)
    elbow=(elbow[0]+.28*(hand[0]-elbow[0]),elbow[1]-lift)
    d.line(INK,41,*shoulder,*elbow)
    d.line(SUIT,33,*shoulder,*elbow)
    d.line(INK,34,*elbow,*hand)
    d.line('303b51',28,*elbow,*hand)
    d.line(rim,2,elbow[0]+10,elbow[1],hand[0]+10,hand[1],a=.8)
    d.oval(INK,hand[0]+3,hand[1]+7,17,11,.48)
    roll=atan2(hand[1]-elbow[1],side*(hand[0]-elbow[0]))*.23*side
    with d.at(*hand,roll):
        d.box(WHITE,-13,6,26,8,edge=2)
        d.oval(WHITE,0,0,15,13,edge=3)
        if point:
            d.line(INK,13,1,-4,36,-12)
            d.line(WHITE,8,1,-4,36,-12)
        for j in range(3):
            d.line(FUR,2,5*j-5,4,5*j-6,10)


def wolf(d,s,t,u,beat,env,rim,paper=False):
    voice,drums,bass,melody=env
    rap=10<=s<=14
    name,strength=getattr(d,'pose',('wait',0))
    lx,ly,rx,ry,tilt=POSES[name]
    shared=sin(beat)*.13 if s>=17 else 0
    lean=.08*sin(t*2)+.08*bass+shared
    crouch=28*max(0,sin(beat)) if rap else 6*drums
    lean+=.16*d.catch+.12*d.bow
    if paper:
        lean=.015*sin(beat)
        crouch*=.15
        strength*=.35
    if name=='stomp':
        crouch+=10*strength
    if s==3:
        crouch+=28*min(1,u*5)
    # Transfer the weight through the knees before the shoulder follows the beat.
    shift=(6*sin(beat-.32)*drums+9*d.catch) if not paper else 0
    if s==15:
        shift=0
    # Tail, pressed trousers and shoes remain rooted to the floor.
    with d.at(-28+shift,-166,.2*sin(t*3-.31)-.4*lean):
        d.poly(FUR,0,-7,-61,11,-99,6,-130,-8,-121,13,-151,9,-134,36,-91,56,-44,52,0,21,edge=4)
        d.poly(WHITE,-90,10,-122,-1,-112,19,-142,13,-126,35,-87,49,-101,35,-77,34)
    for side in (-1,1):
        x=side*30
        lift=0
        if side==1:
            lift=39*hold(t,107.36,107.631,.125)
        d.oval(INK,x+6,1,36,6,.72-lift*.013)
        knee=x+.6*shift+side*(crouch*.27+lift*.31)
        d.poly(SUIT,x-23+shift,-166,x+19+shift,-161,knee+17,-86,x+17,-17-lift,
               x-16,-15-lift,knee-17,-86,edge=5)
        d.line('424d62',3,x+shift,-124,knee,-86,x-2,-23-lift)
        with d.at(x,-lift,-lift*.006):
            d.poly('151825',-18,-27,11,-27,37,-15,40,-2,-21,-2,edge=4)
    with d.at(shift,-160+crouch,lean):
        d.poly(SUIT,-64,-144,0,-170,65,-145,50,-42,72,54,10,37,0,20,-12,41,-76,53,-49,-38,edge=5)
        d.poly(WHITE,-29,-155,0,-92,32,-157)
        d.poly('0a121e',-9,-146,9,-146,4,-137,12,-85,0,-63,-11,-86,-4,-137)
        d.poly('434e63',-57,-132,-30,-158,0,-67,-48,-116,-32,-117,edge=2)
        d.poly('36465c',55,-136,31,-157,0,-67,45,-112,30,-115,edge=2)
        d.line(rim,3,31,-158,64,-143,49,-40,65,29)
        d.line('8796a0',2,19,-76,43,-80)
        for y in (-50,-26,0):
            d.oval('dfa24f',0,y,3,3)
        # Section beats: presenting, pocketing a ticket, conducting, offering a seat.
        f=sin(pi*u)
        reach=f if s in (1,2,5,8,16,18) else 0
        if s==16:
            reach=min(1, u*4, (1-u)*5)
        right=(76+reach*75,-14-105*reach-10*melody)
        left=(-66,-5-8*drums)
        if s==1:
            right=(83+32*f,-69-36*f)
        if s==3:
            right=(65+58*f,-14-53*f)
        if s in (4,6,9):
            left=(-106+35*sin(beat),-83-55*drums)
            right=(114,-89+38*cos(beat))
        if s==15:
            right=(72+33*f,-12-134*f**4)
        if s==7:
            right=(78-51*f,-62-67*f)
        if rap:
            right=(120+22*cos(beat),-132-74*sin(beat)-40*voice)
            left=(-95+40*cos(beat),-72+71*sin(beat))
        if paper:
            d.poly('ac9788',-10,-65,40,-98,2,11,-24,32,a=.65)
            d.line(BONE,2,-47,-117,-7,-68,4,22)
            d.poly('e3b175',-44,-86,-8,-68,-42,26,a=.42)
        if s>=17:
            right=(122,-105+42*sin(beat))
            left=(-85,-88-44*sin(beat))
        if paper:
            right=(118,-83)
            left=(-67,-5)
        left=(left[0]+(lx-left[0])*strength,left[1]+(ly-left[1])*strength)
        right=(right[0]+(rx-right[0])*strength,right[1]+(ry-right[1])*strength)
        if s==2 and u<.55:
            right=(134,-38)
        if s==8 and .25<u<.6:
            right=(134,-67)
        prep=d.prep*(.28 if paper else 1)
        if s not in (2,8,15):
            left=(left[0]+8*prep,left[1]+10*prep)
            right=(right[0]-18*prep,right[1]+16*prep)
        if s==14:
            catch=min(1,max(0,(t-145.6)*1.12))
            right=(right[0]*(1-catch)+121*catch,right[1]*(1-catch)-98*catch)
        contact=clap(t)
        if contact:
            left=tuple(a+(b-a)*contact for a,b in zip(left,(-12,-88)))
            right=tuple(a+(b-a)*contact for a,b in zip(right,(13,-88)))
            if contact>.94:
                for ray in (-.58,0,.58):
                    with d.at(0,-88,ray):
                        d.line(BONE,4,0,-23,0,-40)
        if d.catch:
            right=(right[0]+(146-right[0])*d.catch,right[1]+(-95-right[1])*d.catch)
        if d.bow:
            right=(right[0]+(18-right[0])*d.bow,right[1]+(-112-right[1])*d.bow)
        d.paw=d.c.user_to_device(*right)
        arm(d,(-54,-124),(-81,-66),left,rim,False)
        arm(d,(55,-122),(87+32*reach,-65-23*reach),right,rim,name in ('point','count','conduct','cut') or s in (5,16))
        if s==7 and u<.63:
            d.oval(INK,right[0]+3,right[1]-8,17,15,.6)
            d.box(BONE,right[0]-12,right[1]-26,25,23,edge=2)
            d.line('c04732',3,right[0],right[1]-24,right[0],right[1]-8)
        with d.at(0,-215+voice*6,shared+.055*sin(beat)+.09*voice-lean*.5):
            d.c.rotate(tilt*strength-.065*d.take[2]+.14*d.bow)
            with d.measure('head'):
                face(d,t,s,voice,beat,5*sin(beat) if s==4 else 2*sin(t*2),rim,paper)
