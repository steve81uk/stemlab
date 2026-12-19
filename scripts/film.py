"""Resume a film outside the repository. One isolated Blender process per scene."""
import argparse
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
RIG = ROOT/'blender'
SOURCES = [RIG/f'{name}.py' for name in ('animatic','wolf','room','ink','lettering','verdict','instrument','stemlab_rig')]
SOURCES += [ROOT/'app'/f'{name}.py' for name in ('art','camera','rigspec','performance','reactions','score')]
SOURCES.append(ROOT/'builds/pendulum/typography.json')
CLIPS = {'S001':0, 'S010':125.2, 'S016':173.6}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def scene_key(job, shot, width, height, version):
    env = job['envelopes']
    first = int((shot['frame']-1)/job['fps']*env['rate'])
    last = int((shot['end_frame']-2)/job['fps']*env['rate'])+1
    inputs = [shot,width,height,job['fps'],job.get('black_frame'),version,env['rate'],
              {k:v[first:last] for k,v in env['stems'].items()}]
    return digest(json.dumps(inputs,sort_keys=True).encode())


def manifest(directory, shot, w, h):
    rows = []
    for n in range(shot['frame'],shot['end_frame']):
        data = (directory/f'{n:06d}.png').read_bytes()
        if (not data.startswith(b'\x89PNG\r\n\x1a\n') or data[-8:] != b'IEND\xaeB`\x82'
                or data[16:24] != w.to_bytes(4,'big') + h.to_bytes(4,'big')):
            raise ValueError(f'invalid PNG at {n}')
        rows.append(digest(data))
    rows.append(digest((directory/'bounds.json').read_bytes()))
    return rows


def valid(directory, shot, w, h):
    try:
        return json.loads((directory/'done.json').read_text())['hashes'] == manifest(directory,shot,w,h)
    except (OSError, ValueError, KeyError, TypeError):
        return False


def run(command, stop):
    if stop.is_set():
        raise InterruptedError('cancelled')
    with subprocess.Popen(command, stdout=subprocess.DEVNULL) as proc:
        while proc.poll() is None:
            if stop.wait(.1):
                proc.terminate()
                try:
                    proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    proc.kill()
                raise InterruptedError('cancelled')
        if proc.returncode:
            raise subprocess.CalledProcessError(proc.returncode, command)


def encode(seq, audio, output, fps, start, duration, fade, stop):
    partial = output.with_suffix('.partial.mp4')
    cmd = ['ffmpeg','-nostdin','-v','error','-xerror','-y','-framerate',str(fps),
           '-start_number',str(round(start*fps)+1),'-i',str(seq/'%06d.png'),
           '-ss',str(start),'-i',str(audio),'-t',str(duration),'-map','0:v','-map','1:a',
           '-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p',
           '-c:a','aac','-b:a','192k','-movflags','+faststart']
    if fade:
        cmd += ['-af', f'afade=t=out:st={duration-fade}:d={fade}']
    run(cmd+[str(partial)],stop)
    partial.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--workers',type=int,default=2)
    parser.add_argument('--width',type=int,default=640)
    parser.add_argument('--audio',type=Path)
    parser.add_argument('--clips',action='store_true')
    parser.add_argument('--frames-only',action='store_true')
    parser.add_argument('--check-cache',action='store_true',
                        help='Validate every chunk without rendering or encoding. Exit 1 on a miss.')
    args = parser.parse_args()
    start = time.monotonic()
    job = json.loads(args.job.read_text())
    out = args.out.resolve()
    if out.is_relative_to(ROOT):
        parser.error('choose a directory outside the checkout')
    audio = args.audio or ROOT/job['audio_path']
    if not args.check_cache and not audio.is_file():
        parser.error(f'missing audio: {audio}')
    w=args.width
    h=2*round(w*job['resolution'][1]/job['resolution'][0]/2)
    if w<=0 or w%2 or h<=0 or args.workers<1:
        parser.error('positive workers and even width required')
    stop=threading.Event()
    for sig in (signal.SIGINT,signal.SIGTERM):
        signal.signal(sig, lambda *_: stop.set())
    version=[subprocess.check_output(['blender','-v'],text=True).splitlines()[0],
             *[digest(p.read_bytes()) for p in SOURCES]]
    if not args.check_cache:
        out.mkdir(parents=True,exist_ok=True)
    scenes=job['scenes']
    cursor=1
    for shot in scenes:
        if shot['frame']!=cursor or shot['end_frame']<=cursor:
            parser.error('invalid frame sequence')
        cursor=shot['end_frame']
    if cursor!=job['frames']+1:
        parser.error('wrong end frame')

    def chunk(shot):
        if stop.is_set():
            raise InterruptedError('cancelled')
        directory=out/'cache'/scene_key(job,shot,w,h,version)
        sid=shot['id']
        if valid(directory,shot,w,h):
            print('skip',sid,flush=True)
            return directory
        if args.check_cache:
            print('miss',sid,flush=True)
            return None
        directory.mkdir(parents=True,exist_ok=True)
        (directory/'done.json').unlink(missing_ok=True)
        begin=time.monotonic()
        first,last=shot['frame'],shot['end_frame']-1
        run(['blender','-b','--factory-startup','-t','1','--python-exit-code','1','-P',str(RIG/'animatic.py'),
             '--',str(args.job),sid,str(first),str(last),str(w),str(h),str(directory)],stop)
        elapsed=time.monotonic()-begin
        result=dict(seconds=elapsed,hashes=manifest(directory,shot,w,h))
        (directory/'done.json').write_text(json.dumps(result))
        print(f'{sid} {last-first+1} frames {elapsed:.3f}s {elapsed/(last-first+1):.5f}s/frame',flush=True)
        return directory

    with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        try:
            dirs=list(pool.map(chunk,scenes))
        except BaseException:
            stop.set()
            raise
    if stop.is_set():
        raise InterruptedError('cancelled')
    if args.check_cache:
        print(f'cache hits {sum(d is not None for d in dirs)}/{len(dirs)}')
        raise SystemExit(int(None in dirs))
    (out/'chunks.json').write_text(json.dumps(dict(zip([s['id'] for s in scenes],map(str,dirs))),indent=2))
    print(f'render wall {time.monotonic()-start:.3f}s',flush=True)
    if args.frames_only:
        return
    with tempfile.TemporaryDirectory(dir=out) as temp:
        seq=Path(temp)
        for shot,folder in zip(scenes,dirs):
            for n in range(shot['frame'],shot['end_frame']):
                name=f'{n:06d}.png'
                os.link(folder/name,seq/name)
        encode(seq,audio,out/'Pendulum.mp4',job['fps'],0,job['duration'],job.get('audio_fade_seconds'),stop)
        if args.clips:
            for sid,t in CLIPS.items():
                encode(seq,audio,out/(sid+'.mp4'),job['fps'],t,8,0,stop)
    print(f'including encode {time.monotonic()-start:.3f}s')


if __name__=='__main__':
    try:
        main()
    except InterruptedError:
        print('cancelled. Completed scenes retained.')
        raise SystemExit(130)
