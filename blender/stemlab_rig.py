# Run inside Blender (not tested in Blender yet; written against the documented bpy API):
#   blender -b -P blender/stemlab_rig.py -- blender_job.json --save out.blend [--render out.mp4] [--stride 2]
# Builds the Marionette rig, animates it from stem envelopes, adds cameras bound to timeline markers.
import json
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.rigspec import BONES, DEFAULT_RADIUS, RADIUS, REACTIVE_MAP  # noqa: E402


def parse_args():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if not args:
        raise SystemExit('Usage: blender -b -P stemlab_rig.py -- job.json [--save f.blend] [--render f.mp4] [--stride N]')
    opts = {'job': args[0], 'save': None, 'render': None, 'stride': 2}
    i = 1
    while i < len(args):
        if args[i] in ('--save', '--render') and i + 1 < len(args):
            opts[args[i][2:]] = args[i + 1]
            i += 2
        elif args[i] == '--stride' and i + 1 < len(args):
            opts['stride'] = max(1, int(args[i + 1]))
            i += 2
        else:
            i += 1
    return opts


def build_armature(scene):
    data = bpy.data.armatures.new('Marionette')
    obj = bpy.data.objects.new('Marionette', data)
    scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    edit = data.edit_bones
    for name, parent, head, tail in BONES:
        bone = edit.new(name)
        bone.head, bone.tail = Vector(head), Vector(tail)
        if parent:
            bone.parent = edit[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    obj.show_in_front = True
    return obj


def build_body(scene, arm_obj):
    bm = bmesh.new()
    groups = {}
    for name, _parent, head, tail in BONES:
        if name == 'root':
            continue
        h, t = Vector(head), Vector(tail)
        direction = t - h
        length = max(direction.length, 0.05)
        radius = RADIUS.get(name.split('.')[0], DEFAULT_RADIUS)
        rotation = direction.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
        matrix = Matrix.Translation((h + t) / 2) @ rotation @ Matrix.Diagonal((radius * 2, radius * 2, length, 1.0))
        verts = bmesh.ops.create_cube(bm, size=1.0)['verts']
        bmesh.ops.transform(bm, matrix=matrix, verts=verts)
        bm.verts.index_update()
        groups[name] = [v.index for v in verts]
    mesh = bpy.data.meshes.new('MarionetteBody')
    bm.to_mesh(mesh)
    bm.free()
    body = bpy.data.objects.new('MarionetteBody', mesh)
    scene.collection.objects.link(body)
    for name, indices in groups.items():
        body.vertex_groups.new(name=name).add(indices, 1.0, 'REPLACE')
    modifier = body.modifiers.new('Armature', 'ARMATURE')
    modifier.object = arm_obj
    body.parent = arm_obj
    return body


def animate(arm_obj, job, stride):
    fps, frames, env = job['fps'], job['frames'], job['envelopes']
    rate = env['rate']
    for pose_bone in arm_obj.pose.bones:
        pose_bone.rotation_mode = 'XYZ'
    for frame in range(1, frames + 1, stride):
        index = int((frame - 1) / fps * rate)
        acc = {}
        for bone, stem, prop, axis, gain in REACTIVE_MAP:
            series = env['stems'].get(stem) or []
            value = series[min(index, len(series) - 1)] if series else 0.0
            acc.setdefault((bone, prop), [0.0, 0.0, 0.0])[axis] += value * gain
        for (bone, prop), vector in acc.items():
            pose_bone = arm_obj.pose.bones[bone]
            setattr(pose_bone, prop, vector)
            pose_bone.keyframe_insert(data_path=prop, frame=frame)


def build_cameras(scene, job):
    target = bpy.data.objects.new('FocusTarget', None)
    target.location = (0, 0, 1.2)
    scene.collection.objects.link(target)
    first = None
    for shot in job['scenes']:
        cam_data = bpy.data.cameras.new(shot['id'])
        cam_data.lens = shot['focal']
        cam = bpy.data.objects.new(shot['id'], cam_data)
        cam.location = (0, -shot['distance'], 1.4)
        scene.collection.objects.link(cam)
        track = cam.constraints.new('TRACK_TO')
        track.target = target
        track.track_axis = 'TRACK_NEGATIVE_Z'
        track.up_axis = 'UP_Y'
        marker = scene.timeline_markers.new(shot['id'], frame=shot['frame'])
        marker.camera = cam
        first = first or cam
    scene.camera = first


def add_lyric_markers(scene, job):
    for line in job['lyrics']:
        scene.timeline_markers.new(f"{line['id']}: {line['text'][:40]}", frame=line['frame'])


def add_audio(scene, path):
    if not path or not Path(path).exists():
        return
    editor = scene.sequence_editor_create()
    strips = getattr(editor, 'strips', None) or editor.sequences
    strips.new_sound('song', path, 1, 1)


def add_light_and_world(scene):
    light = bpy.data.lights.new('Key', 'SUN')
    light.energy = 3.0
    obj = bpy.data.objects.new('Key', light)
    obj.rotation_euler = (0.9, 0.2, 0.6)
    scene.collection.objects.link(obj)
    world = bpy.data.worlds.new('World')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (0.02, 0.02, 0.03, 1.0)
    scene.world = world


def configure_render(scene, job, output):
    render = scene.render
    render.fps = job['fps']
    render.resolution_x, render.resolution_y = job['resolution']
    render.resolution_percentage = 100
    scene.frame_start, scene.frame_end = 1, job['frames']
    for engine in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try:
            render.engine = engine
            break
        except TypeError:
            continue
    render.image_settings.file_format = 'FFMPEG'
    render.ffmpeg.format = 'MPEG4'
    render.ffmpeg.codec = 'H264'
    render.ffmpeg.audio_codec = 'AAC'
    if output:
        render.filepath = output


def main():
    opts = parse_args()
    job = json.loads(Path(opts['job']).read_text(encoding='utf-8'))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    arm_obj = build_armature(scene)
    build_body(scene, arm_obj)
    animate(arm_obj, job, opts['stride'])
    build_cameras(scene, job)
    add_lyric_markers(scene, job)
    add_audio(scene, job.get('audio_path'))
    add_light_and_world(scene)
    configure_render(scene, job, opts['render'])
    if opts['save']:
        bpy.ops.wm.save_as_mainfile(filepath=opts['save'])
    if opts['render']:
        bpy.ops.render.render(animation=True)


if __name__ == '__main__':
    main()
