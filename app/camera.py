"""Level cameras, horizontal 36 mm film gate. Dimensions in metres."""
from math import sin, pi

# lens, vertical field, optical centre
SHOTS = {
    'extreme wide': (18, 4.75, 1.0), 'extreme close': (135, .86, 1.77),
    'medium close': (50, 1.68, 1.44), 'close': (85, 1.15, 1.64),
    'medium': (35, 2.55, 1.14), 'wide': (24, 4.55, 1.0),
}
# distance multiplier, horizontal offset in frame heights, aim shift, lens multiplier
MOVES = {
    'push-in': (.925, 0, .02, 1),
    'pull-out': (1.05, 0, -.02, 1),
    'pan': (1, .055, 0, 1),
    'dolly': (.94, -.035, .025, 1),
    'lateral sway': (1, .028, 0, 1),
    'snap zoom': (1, 0, .015, 1.065),
    'locked': (1, 0, 0, 1),
}


def shot_camera(shot_type, aspect=16/9):
    name = next((k for k in SHOTS if k in (shot_type or '').lower()), 'medium')
    lens, height, aim = SHOTS[name]
    distance = height * lens * (16/9) / 36
    return dict(focal=lens * (16/9) / aspect, distance=distance, aim_z=aim,
                frame_height=height, x=0)


def camera_plan(shot_type, note, index, aspect):
    base = shot_camera(shot_type, aspect)
    move = next((k for k in MOVES if k in (note or '').lower()),
                ('push-in', 'pan', 'pull-out')[index % 3])
    dist, x, z, lens = MOVES[move]
    end = dict(distance=base['distance'] * dist, x=x * base['frame_height'],
               aim_z=base['aim_z'] + z, focal=base['focal'] * lens,
               frame_height=base['frame_height'] * dist / lens)
    return dict(**base, move=move, end_camera=end)


def camera_at(shot, u):
    if shot['move'] == 'lateral sway':
        u = sin(5 * pi * u)
    elif shot['move'] == 'snap zoom':
        u = min(1, u * 10)
    else:
        u = u*u*(3-2*u)
    return {k: shot[k]+(v-shot[k])*u for k,v in shot['end_camera'].items()}
