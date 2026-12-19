"""blender -b --python-exit-code 1 -P blender/compare_motion.py -- /tmp/old.py"""
import json
import runpy
import sys
import time
from pathlib import Path

import bpy

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
job = json.loads((root / 'builds/pendulum/blender_job.json').read_text())


def sample(script):
    rig = runpy.run_path(str(script))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arm = rig['build_armature'](bpy.context.scene)
    start = time.perf_counter()
    rig['animate'](arm, job, 2)
    print(script, time.perf_counter() - start)
    return {(c.data_path, c.array_index): [c.evaluate(t) for t in range(1, job['frames'] + 1, 7)]
            for c in arm.animation_data.action.fcurves}


old = sample(sys.argv[-1])
new = sample(root / 'blender/stemlab_rig.py')
assert old and old == new
print(sum(map(len, old.values())), 'identical samples')
