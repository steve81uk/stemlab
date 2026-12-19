"""Stream Cairo into libass and H.264. Run from repo root using Python with pycairo."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import signal
import subprocess as sp
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

from scripts.film import scene_key
from scripts.mux import mux

PACK = Path('builds/pendulum')
RATIOS = {'16x9': (16,9), '9x16': (9,16), '1x1': (1,1), '4x5': (4,5)}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_cancel(fonts):
    if (Path(fonts)/'cancel').exists():
        raise InterruptedError('Render cancelled')


def render(job, s, out, w, h, ass, fonts, version):
    check_cancel(fonts)
    sid = s['id']
    path = out/f'{sid}.mp4'
    meta = out/f'{sid}.json'
    sheet = out/f'{sid}.jpg'
    version = scene_key(job,s,w,h,version)
    measurements = out/f'{sid}.bounds'
    if meta.exists() and path.exists() and sheet.exists() and measurements.exists():
        try:
            record = json.loads(meta.read_text())
        except ValueError:
            record = {}
        if (isinstance(record,dict) and record.get('version')==version
                and record.get('digest')==digest(path) and record.get('bounds')==digest(measurements)
                and record.get('sheet')==digest(sheet)):
            print('skip', sid, flush=True)
            return record
    begin = time.monotonic()
    frame = runpy.run_path('blender/animatic.py')['frame']
    count = s['end_frame']-s['frame']
    # Hide cards in the rest using a lyric-free ASS time, then restore output PTS.
    vf = (f"setpts=PTS+{s['frame']-1},setpts='if(between(T,149,159.999),160/TB,PTS)',ass={ass}:fontsdir={fonts},"
          f"setpts=N,noise=alls=3:allf=u:enable='lt(n,{count-1})'")
    cmd = ['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pixel_format','bgr0',
           '-video_size',f'{w}x{h}','-framerate','30','-i','pipe:0','-filter_threads','1',
           '-vf',vf,'-c:v','libx264','-threads','1','-pix_fmt','yuv420p','-preset','veryfast',
           '-crf','20','-maxrate','3050k','-bufsize','4500k','-g','60',str(path)]
    bounds = []
    with sp.Popen(cmd,stdin=sp.PIPE) as enc:
        for n in range(s['frame'],s['end_frame']):
            check_cancel(fonts)
            pic = frame(job,s,n,w,h)
            pic.surface.flush()
            enc.stdin.write(pic.surface.get_data())
            bounds.append(pic.bounds)
    if enc.returncode:
        raise RuntimeError(sid)
    measurements.write_text(json.dumps(bounds))
    samples = [int(count*x) for x in (.09,.33,.61,.93)]
    select = '+'.join(f'eq(n\\,{i})' for i in samples)
    sp.run(['ffmpeg','-loglevel','error','-y','-threads','1','-i',str(path),'-filter_threads','1',
            '-vf',f'select={select},scale=320:-2,tile=2x2','-frames:v','1',str(sheet)],check=True)
    record = dict(scene=sid,frames=count,seconds=round(time.monotonic()-begin,3),
                  digest=digest(path),bounds=digest(measurements),sheet=digest(sheet),version=version)
    meta.write_text(json.dumps(record))
    print(sid,count,record['seconds'],flush=True)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--audio',required=True,type=Path)
    parser.add_argument('--width',type=int,default=640)
    parser.add_argument('--scene',nargs='+')
    parser.add_argument('--profile',choices=RATIOS,default='16x9')
    parser.add_argument('--workers',type=int,default=2)
    args = parser.parse_args()
    start = time.monotonic()
    out = args.out.resolve()
    if out.is_relative_to(Path.cwd()) or not args.audio.is_file():
        parser.error('Use an output outside the repo and an existing master WAV')
    out.mkdir(parents=True,exist_ok=True)
    w = args.width
    x,y = RATIOS[args.profile]
    h = round(w*y/x/2)*2
    if w<=0 or w%2 or h<=0 or args.workers<1:
        parser.error('positive workers and even width required')
    ass = PACK/f'lyrics-{args.profile}.ass'
    source = PACK/('portrait_job.json' if x<y else 'blender_job.json')
    job = json.loads(source.read_text())
    scenes = [s for s in job['scenes'] if not args.scene or s['id'] in args.scene]
    if not scenes or (args.scene and len(scenes)!=len(args.scene)):
        parser.error('Unknown or duplicate scene')
    inputs = [Path(__file__),ass,PACK/'typography.json',*Path('blender').glob('*.py'),
              *Path('app').glob('*.py'),*Path('assets/fonts').glob('*/*.ttf')]
    def fingerprint():
        return hashlib.sha256((f'{w}x{h}'+''.join(map(digest,sorted(inputs)))).encode()).hexdigest()
    version = fingerprint()
    progress = dict(status='rendering',total=len(scenes),completed=[])
    def save(status):
        progress.update(status=status,seconds=round(time.monotonic()-start,3))
        tmp = out/'progress.tmp'
        tmp.write_text(json.dumps(progress,indent=2))
        tmp.replace(out/'progress.json')
    save('rendering')
    try:
        with tempfile.TemporaryDirectory() as fonts, ProcessPoolExecutor(args.workers) as pool:
            for font in Path('assets/fonts').glob('*/*.ttf'):
                (Path(fonts)/font.name).symlink_to(font.resolve())
            pending = [pool.submit(render,job,s,out,w,h,ass,fonts,version) for s in scenes]
            try:
                for future in as_completed(pending):
                    progress['completed'].append(future.result())
                    save('rendering')
                    if fingerprint()!=version:
                        raise InterruptedError('Renderer changed during production. Restart to avoid mixed frames.')
            except BaseException:
                # Signal active workers before the executor waits for them on exit.
                (Path(fonts)/'cancel').touch()
                for future in pending:
                    future.cancel()
                raise
        if len(scenes)==1 or not args.scene:
            mux(scenes,out,args.audio,preview=bool(args.scene))
        save('complete')
        print('wall',progress['seconds'],flush=True)
    except BaseException:
        save('interrupted')
        raise


if __name__=='__main__':
    def interrupt(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupt)
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit('Render cancelled')
