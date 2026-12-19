"""Acting beats in master seconds. Eyes lead, then ears, then the delayed take."""
from math import exp, sin


def ease(x):
    x=max(0,min(1,x))
    return x*x*(3-2*x)


def hold(t,start,end,ramp=.13):
    return ease((t-start)/ramp)*ease((end-t)/ramp)


# Each hold has space to read before the next cut.
TAKES=((7.24,9.88),(31.62,32.33),(46.85,48.02),(53.11,54.45),
       (84.4,87.6),(94.46,96.99),(106.64,107.54),(138.28,139.76),
       (148.07,148.98),(195.29,197.1),(222.02,223.3))


def reaction(t):
    eye=brow=turn=0
    ears=[0.,0.]
    for start,end in TAKES:
        if start-.1<=t<=end:
            eye=hold(t,start,end,.08)
            brow=hold(t,start+.1,end,.16)
            turn=hold(t,start+.18,end,.21)
            for i in range(2):
                delay=t-start-.06-i*.12
                if delay>0:
                    ears[i]=sin(17*delay)*exp(-4*delay)*ease((end-t)/.13)
    return eye,brow,turn,ears


def clap(t):
    return max(hold(t,c-.17,c+.23,.15) for c in (100.735,101.65))
