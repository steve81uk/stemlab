"""Mechanical cues. Keep all time in master seconds, including the bridge."""
from dataclasses import dataclass
from math import cos, pi
from app.reactions import ease, hold


@dataclass(frozen=True)
class Score:
    clock: float
    bass: float
    drums: float
    melody: float
    instrument: float
    harmony: float
    step: int
    pulse: float


def score(env, t):
    frozen=149<=t<160
    clock=149 if frozen else t
    sample=round(clock*env['rate'])

    def smoothed(stem):
        samples=env['stems'][stem]
        # Prevent post-rest energy leaking into the held image.
        a=max(0,sample-3)
        values=samples[a:sample+1]
        return sum(values)/len(values)

    beat=clock*138/60
    pulse=(.5+.5*cos(beat*2*pi))**3
    amount=ease((clock-40.6)/25)
    # First, a lopsided photocopy of the rhythm. Then a return in unison.
    harmony=ease((clock-160)/8)
    if 173.6<=clock<202.4:
        amount=.12+.88*ease((clock-197.73)/4.67)
    return Score(clock,smoothed('bass'),smoothed('drums'),smoothed('melodic'),
                 amount,harmony,int(beat+.5),pulse)


def key_level(cue, index):
    # Related voices resolve to a reflected pair in the last act.
    j=(cue.step*3+1)%13
    answer=(cue.step*5+2)%13
    drive=.21+.38*cue.pulse+.41*cue.drums
    if index==j:
        return drive
    if index==12-j:
        return drive*cue.harmony
    if index==answer:
        return drive*(1-cue.harmony)*.74
    return 0


def courtesy(t):
    # Paired bows in the last vocal gap. The second actor answers a beat later.
    return hold(t,216.46,218.13,.52),hold(t,216.46+60/138,218.13+60/138,.52)
