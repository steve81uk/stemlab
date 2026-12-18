from __future__ import annotations

# Marionette rig definition. Pure data so it can be tested without Blender.
# Blender convention: Z up, character faces -Y. Units are metres.

_CENTRE = [
    ('root', None, (0, 0, 0), (0, 0, 0.15)),
    ('hips', 'root', (0, 0, 0.95), (0, 0, 1.10)),
    ('spine', 'hips', (0, 0, 1.10), (0, 0, 1.30)),
    ('chest', 'spine', (0, 0, 1.30), (0, 0, 1.55)),
    ('neck', 'chest', (0, 0, 1.55), (0, 0, 1.68)),
    ('head', 'neck', (0, 0, 1.68), (0, 0, 1.92)),
    ('jaw', 'head', (0, -0.02, 1.74), (0, -0.10, 1.72)),
]

_SIDE = [
    ('upper_arm', 'chest', (0.18, 0, 1.50), (0.45, 0, 1.50)),
    ('forearm', 'upper_arm', (0.45, 0, 1.50), (0.70, 0, 1.50)),
    ('hand', 'forearm', (0.70, 0, 1.50), (0.82, 0, 1.50)),
    ('thigh', 'hips', (0.10, 0, 0.95), (0.10, 0, 0.52)),
    ('shin', 'thigh', (0.10, 0, 0.52), (0.10, 0, 0.08)),
    ('foot', 'shin', (0.10, 0, 0.08), (0.10, -0.18, 0.02)),
]


def _mirror(point, sign):
    return (point[0] * sign, point[1], point[2])


def _build():
    bones = list(_CENTRE)
    for suffix, sign in (('.L', 1), ('.R', -1)):
        for name, parent, head, tail in _SIDE:
            bones.append((name + suffix, (parent + suffix) if parent in {b[0] for b in _SIDE} else parent,
                          _mirror(head, sign), _mirror(tail, sign)))
    return bones


BONES = _build()
RADIUS = {'hips': 0.12, 'spine': 0.10, 'chest': 0.13, 'neck': 0.05, 'head': 0.10, 'jaw': 0.04}
DEFAULT_RADIUS = 0.045

# (bone, stem channel, property, axis index, gain). Channels: vocals, drums, bass, melodic.
REACTIVE_MAP = [
    ('hips', 'drums', 'location', 2, 0.06),
    ('hips', 'bass', 'rotation_euler', 1, 0.10),
    ('spine', 'bass', 'rotation_euler', 1, 0.08),
    ('chest', 'drums', 'rotation_euler', 0, -0.10),
    ('head', 'vocals', 'rotation_euler', 0, 0.18),
    ('jaw', 'vocals', 'rotation_euler', 0, 0.40),
    ('upper_arm.L', 'melodic', 'rotation_euler', 1, 0.60),
    ('upper_arm.R', 'melodic', 'rotation_euler', 1, -0.60),
    ('forearm.L', 'melodic', 'rotation_euler', 2, 0.40),
    ('forearm.R', 'melodic', 'rotation_euler', 2, -0.40),
    ('foot.L', 'drums', 'rotation_euler', 0, 0.20),
    ('foot.R', 'drums', 'rotation_euler', 0, 0.20),
]

CHANNELS = ('vocals', 'drums', 'bass', 'melodic')
