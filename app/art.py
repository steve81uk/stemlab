"""Shared shadow, pool of light, bounce and key colours by dramatic beat."""
PALETTES = [
    ('101528','304457','58d4dc','ffbd65'), ('10192a','35575a','7de2d4','f9b259'),
    ('15172c','544361','b9bcfa','ff9269'), ('0d1e2b','246073','4ff6f0','ffc56c'),
    ('241724','73454b','ff9192','ffdf83'), ('231b30','804347','ff6570','ffd783'),
    ('192335','435273','9acaf8','ffc988'), ('10262a','42655a','76d5a1','ffe891'),
    ('301522','903541','f99472','ffe999'), ('070f20','005c77','18faff','ff4168'),
    ('130f27','682273','ff589c','29eefa'), ('171224','8e263a','ffb930','5dffff'),
    ('101536','2e3892','56dfff','ff4b61'), ('250e21','b32c46','ff5339','fff596'),
    ('101929','344967','6c9cce','fbd67c'), ('3b2631','ad7055','82c6b4','ffe6a4'),
    ('331a24','9a5537','ff9e50','ffe29d'), ('301921','814335','f4b467','fff1bb'),
]


def palette(shot):
    try:
        index = int(shot['id'].lstrip('S')) - 1
    except ValueError:
        index = 0
    look = shot.get('look') or ''
    if shot.get('director_id') == 'kinetic-maximalist' and not 9 <= index <= 13:
        index = 9 + index % 5
    if 'papercraft' in look:
        index = 15
    return PALETTES[index % len(PALETTES)]


def rgb(value):
    return tuple(n / 255 for n in bytes.fromhex(value))
