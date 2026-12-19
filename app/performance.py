"""Verb-directed pose targets, in local coat coordinates. No transcription."""
from math import sin, pi

# Left paw, right paw and head tilt.
POSES = {
    'count': (-96,-112,119,-175,-.06), 'conduct':(-130,-47,98,-165,.12),
    'walk':(-89,-92,79,-12,.04), 'salute':(-68,-25,102,-212,-.11),
    'hush':(-62,-25,46,-163,.025), 'sink':(-90,2,98,17,.16),
    'nod':(-58,-23,73,-55,.16), 'echo':(-98,-139,73,-19,-.11),
    'deny':(-133,-75,129,-80,-.06), 'boast':(-89,-41,18,-110,-.13),
    'grin':(-80,-42,73,-152,.08), 'lean':(-94,-93,88,-19,.17),
    'slip':(-143,-146,151,-59,-.15), 'shrug':(-117,-143,115,-152,.06),
    'point':(-78,-17,175,-123,.04), 'clap':(2,-98,28,-98,-.06),
    'stop':(-69,-32,129,-185,-.05), 'fold':(43,-85,-26,-67,.04),
    'stomp':(-111,-54,67,-64,.12), 'sing':(-85,-21,30,-83,-.09),
    'scratch':(-89,-124,78,-191,.1), 'drum':(-123,-31,121,-44,.03),
    'cut':(-68,-11,148,-63,-.085), 'show':(-141,-175,148,-161,.025),
    'swing':(-147,-73,130,-144,.13), 'ask':(-78,-53,112,-104,-.09),
    'wait':(-44,-25,53,-39,-.04), 'catch':(-25,-91,147,-86,.09),
}
VERBS = {
    'moved':'conduct','walks':'walk','wearing':'salute','keep':'hush','winds':'sink',
    'nods':'nod','says':'boast','grins':'grin','leans':'lean','slips':'slip',
    'counts':'count','goes':'slip','go':'deny','trips':'stomp','claps':'clap',
    'take':'stop','took':'fold','stomps':'stomp','hums':'sing','scratch':'scratch',
    'drop':'drum','cut':'cut','shut':'sink','talk':'point','showed':'show',
    'seen':'salute','swings':'swing','asked':'ask','waits':'wait','sings':'sing',
    'comes':'catch','caught':'catch','was':'deny','am':'shrug','tick':'count',
    'rest':'fold','impressed':'deny','baritone':'boast','has':'echo','wins':'shrug',
}
ALTERNATES = {
    'conduct':['count','swing','echo'], 'nod':['echo','lean'], 'sing':['echo','boast'],
    'count':['point','drum','salute'], 'boast':['point','ask'], 'deny':['shrug','stop']
}


def choose(words, start, last):
    keys = [w['word'].strip(".,!?") for w in words]
    key = next((v for v in VERBS if v in keys),keys[0])
    primary = VERBS.get(key,'shrug')
    for name in [primary,*ALTERNATES.get(primary,[]),*POSES]:
        if start-last.get(name,-100) >= 8:
            last[name] = start
            return key,name,words[keys.index(key)]['start']
    raise ValueError('no gesture free within cooldown')


def shape(phone):
    if phone in ('M','P','B'): return 'seal'
    if phone in ('F','V'): return 'bite'
    if phone in ('OW','UW','W','UH','OY','AO'): return 'round'
    if phone in ('AA','AH','AE','AW','AY'): return 'open'
    if phone in ('IY','EH','EY','IH'): return 'smile'
    return 'teeth'


def performance(lines,t):
    for line in lines:
        if line['start'] <= t < line['end']:
            peak = min(line['end']-.08, max(line['start']+.12,line['accent']+.12))
            weight = max(0,min(1,(t-line['start'])/.15,(line['end']-t)/.19))
            weight *= .55+.45*max(0,1-abs(t-peak)/.41)
            for word in line['words']:
                if word['start']<=t<word['end']:
                    fraction = (t-word['start'])/(word['end']-word['start'])
                    return line['gesture'],weight,articulation(word['mouth'], fraction)
            return line['gesture'],weight,'seal'
    return 'wait',0,'seal'


def articulation(shapes, fraction):
    """Prefer sustained vowel shapes to consonant transients within each Suno word."""
    weights = {'seal': .85, 'bite': .75, 'teeth': .6, 'open': 2, 'round': 1.85, 'smile': 1.6}
    durations = [weights[s] for s in shapes]
    remaining = fraction * sum(durations)
    for shape_name, duration in zip(shapes, durations):
        remaining -= duration
        if remaining < 0:
            return shape_name
    return shapes[-1]
