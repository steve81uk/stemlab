"""Scissor alphabet. Five-bit rows, x-height five cells, two extra cells for ascenders."""
from math import sin,pi
from ink import INK,BONE

GLYPHS = dict(zip('abcdefghijklmnopqrstuvwxyz',[
    [0,0,14,1,15,17,15],[16,16,30,17,17,17,30],[0,0,15,16,16,16,15],
    [1,1,15,17,17,17,15],[0,0,14,17,31,16,15],[6,8,30,8,8,8,8],
    [0,0,15,17,17,15,1,14],[16,16,30,17,17,17,17],[4,0,12,4,4,4,14],
    [2,0,6,2,2,2,18,12],[16,16,18,20,24,20,18],[12,4,4,4,4,4,6],
    [0,0,26,21,21,21,21],[0,0,30,17,17,17,17],[0,0,14,17,17,17,14],
    [0,0,30,17,17,30,16,16],[0,0,15,17,17,15,1,1],[0,0,23,24,16,16,16],
    [0,0,15,16,14,1,30],[0,8,30,8,8,8,6],[0,0,17,17,17,17,15],
    [0,0,17,17,17,10,4],[0,0,17,17,21,21,10],[0,0,17,10,4,10,17],
    [0,0,17,17,17,15,1,14],[0,0,31,2,4,8,31]
],strict=True))


def reveal(elapsed,duration,index,count):
    # One frame of advance guarantees visible ink on entry and a settled short word.
    travel=min(.17,.48*duration)
    progress=(elapsed+1/30)/travel
    return min(1,max(0,(progress-.38*index/max(1,count-1))/.62))


def cut_letters(d,word,elapsed,duration,rim,fan=False):
    letters=[c for c in word if c in GLYPHS]
    size=min(8,425/(6*max(1,len(letters))))
    span=size*(len(letters)*6+4)
    d.box(INK,640-span/2,49,span,90,.94)
    d.box('ffcc72',640-span/2,49,4,90)
    with d.at(640,63,0,size):
        for i,ch in enumerate(letters):
            rise=reveal(elapsed,duration,i,len(letters))
            if not rise:
                continue
            x=(i-len(letters)/2)*6
            angle=.08*sin(i*21)
            if fan:
                angle+=(1-rise)*(i-len(letters)/2)*.21
            with d.at(x,(1-rise)*(34 if fan else 2),angle,1,rise):
                for offset,col in ((.42,INK),(0,BONE if i%2 else 'ffce7b')):
                    for j,row in enumerate(GLYPHS[ch]):
                        for k in range(5):
                            if row & (16>>k):
                                a,b=k+offset,j+offset
                                skew=.17*sin(j*19+i*5+k)
                                d.poly(col,a-.11,b+skew,a+1.1,b-.1,a+1.13,b+1.08,a+skew,b+1.17)


def closing(d,t):
    d.box('101524',0,0,1280,720)
    for j in range(-10,11):
        with d.at(640,715,j*.105):
            d.poly('e8ac60',0,0,-24,-620,24,-620,a=.08)
    d.box(BONE,240,195,800,308)
    d.box('d3b588',257,213,766,273)
    d.box(BONE,261,217,758,265)
    d.text('the absurdity bureau',INK,442,283,34)
    d.text('the pendulum leans',INK,301,385,62)
    for j in range(6):
        for x in (240,1040):
            d.oval(INK,x,226+j*49,11,11)
    if t>=224.55:
        with d.at(853,475,-.15,1+.34*max(0,1-(t-224.55)*9)):
            d.box('af342b',-189,-43,378,86)
            d.box(BONE,-183,-37,366,74)
            d.box('af342b',-178,-32,356,64)
            d.text('nobody wins','fff2d9',-147,16,41)
