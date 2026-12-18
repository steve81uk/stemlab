# Run inside Blender 4.3:
#   blender -b -P blender/stemlab_rig.py -- blender_job.json --save out.blend [--render out.mp4] [--stride 2]
# Builds the Marionette rig, animates it from stem envelopes, adds cameras bound to timeline markers.
import json
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.art import palette, rgb
from app.camera import camera_at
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
    tracks = {}
    for frame in range(1, frames + 1, stride):
        index = int((frame - 1) / fps * rate)
        acc = {}
        for bone, stem, prop, axis, gain in REACTIVE_MAP:
            series = env['stems'].get(stem) or []
            value = series[min(index, len(series) - 1)] if series else 0.0
            acc.setdefault((bone, prop), [0.0, 0.0, 0.0])[axis] += value * gain
        for (bone, prop), vector in acc.items():
            for axis, value in enumerate(vector):
                tracks.setdefault((bone, prop, axis), []).extend((frame, value))
    action = bpy.data.actions.new('Stem performance')
    arm_obj.animation_data_create().action = action
    for (bone, prop, axis), coords in tracks.items():
        path = arm_obj.pose.bones[bone].path_from_id(prop)
        curve = action.fcurves.new(path, index=axis, action_group=bone)
        curve.keyframe_points.add(len(coords) // 2)
        curve.keyframe_points.foreach_set('co', coords)
        curve.update()


def build_cameras(scene, job):
    first = None
    for shot in job['scenes']:
        cam_data = bpy.data.cameras.new(shot['id'])
        cam_data.sensor_fit = 'HORIZONTAL'
        cam_data.sensor_width = 36
        cam_data.lens = shot['focal']
        cam = bpy.data.objects.new(shot['id'], cam_data)
        cam.location = (0, -shot['distance'], shot.get('aim_z', 1.2))
        scene.collection.objects.link(cam)
        # Level optical axis along +Y keeps the head plane perpendicular to the lens.
        cam.rotation_euler = (1.5707963267948966, 0, 0)
        if 'end_camera' in shot:
            span = max(1, shot['end_frame'] - shot['frame'] - 1)
            for i in range(21):
                pose = camera_at(shot, i / 20)
                frame = shot['frame'] + span * i / 20
                cam.location = (pose['x'], -pose['distance'], pose['aim_z'])
                cam_data.lens = pose['focal']
                cam.keyframe_insert(data_path='location', frame=frame)
                cam_data.keyframe_insert(data_path='lens', frame=frame)
        marker = scene.timeline_markers.new(shot['id'], frame=shot['frame'])
        marker.camera = cam
        first = first or cam
    scene.camera = first


def add_lyric_markers(scene, job):
    for line in job['lyrics']:
        scene.timeline_markers.new(f"{line['id']}: {line['text'][:40]}", frame=line['frame'])


def add_audio(scene, job):
    path = job.get('audio_path')
    if not path or not Path(path).exists():
        return
    editor = scene.sequence_editor_create()
    strips = getattr(editor, 'strips', None) or editor.sequences
    sound = strips.new_sound('song', path, 1, 1)
    fade = round(job.get('audio_fade_seconds', 0) * job['fps'])
    if fade:
        end = job['frames']
        sound.frame_final_end = end + 1
        sound.keyframe_insert(data_path='volume', frame=max(1, end - fade))
        sound.volume = 0
        sound.keyframe_insert(data_path='volume', frame=end)


def add_black_frame(scene, frame):
    if not frame:
        return
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()
    source = tree.nodes.new('CompositorNodeRLayers')
    mix = tree.nodes.new('CompositorNodeMixRGB')
    output = tree.nodes.new('CompositorNodeComposite')
    tree.links.new(source.outputs['Image'], mix.inputs[1])
    tree.links.new(mix.outputs[0], output.inputs['Image'])
    mix.inputs[2].default_value = (0, 0, 0, 1)
    for number, value in ((frame - 1, 0), (frame, 1)):
        mix.inputs[0].default_value = value
        mix.inputs[0].keyframe_insert(data_path='default_value', frame=number)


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
    if job.get('audio_path'):
        audio = Path(job['audio_path']).resolve()
        if not audio.is_file() and '--allow-silent' not in sys.argv[sys.argv.index('--') + 1:]:
            print(f'Missing audio: {audio}', file=sys.stderr)
            raise SystemExit(2)
        job['audio_path'] = str(audio) if audio.is_file() else None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    arm_obj = build_armature(scene)
    build_body(scene, arm_obj)
    animate(arm_obj, job, opts['stride'])
    build_cameras(scene, job)
    add_lyric_markers(scene, job)
    add_audio(scene, job)
    add_black_frame(scene, job.get('black_frame'))
    add_light_and_world(scene)
    configure_render(scene, job, opts['render'])
    for location, rotation in [((0, 0, -.03), 0), ((0, 3, 4), 1.57079632679)]:
        bpy.ops.mesh.primitive_plane_add(size=30, location=location, rotation=(rotation, 0, 0))
        bpy.context.object.name = 'Backdrop' if rotation else 'Floor'
    tint = bpy.data.materials.new('Coat')
    tint.use_nodes = True
    bpy.data.objects['MarionetteBody'].data.materials.append(tint)
    base = tint.node_tree.nodes.get('Principled BSDF').inputs['Base Color']
    sky = scene.world.node_tree.nodes['Background'].inputs[0]
    key = bpy.data.lights['Key']
    for shot in job['scenes']:
        dark, wall, accent, lamp = palette(shot)
        for frame in (shot['frame'], shot['end_frame'] - 1):
            key.color = rgb(lamp)
            key.energy = 5 if shot.get('director_id') == 'kinetic-maximalist' else 3
            key.keyframe_insert(data_path='color', frame=frame)
            key.keyframe_insert(data_path='energy', frame=frame)
            for socket, value in ((base, wall), (sky, dark)):
                socket.default_value = (*rgb(value), 1)
                socket.keyframe_insert(data_path='default_value', frame=frame)
    if opts['save']:
        bpy.ops.wm.save_as_mainfile(filepath=opts['save'])
    if opts['render']:
        bpy.ops.render.render(animation=True)


if __name__ == '__main__':
    main()
