"""Audit the encoded master against the WAV and shot silhouettes. No inference."""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np

from scripts.film import CLIPS


def probe(video, expected, fps):
    raw = subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(video)])
    streams = json.loads(raw)['streams']
    v, a = streams
    print(video.name, video.stat().st_size, 'bytes', v['width'], v['height'], v['nb_frames'],
          v['r_frame_rate'], a['codec_name'], a['duration'])
    if (int(v['nb_frames']) != expected or v['r_frame_rate'] != f'{fps}/1'
            or abs(float(a['duration']) - expected / fps) > .002):
        raise ValueError('duration or rate mismatch')
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(video),'-f','null','-'], check=True)
    return v['width'], v['height']


def decode(audio):
    pcm = subprocess.check_output(['ffmpeg','-v','error','-i',str(audio),'-vn','-ac','1',
                                   '-ar','48000','-f','f32le','-'])
    return np.frombuffer(pcm,dtype='<f4')


def sync(master, audio):
    if len(master) != len(audio):
        raise ValueError('sample count mismatch')
    return np.corrcoef(master,audio)[0,1]


def margins(bounds, w, h):
    heads = np.asarray([row['head'] for row in bounds])
    actor = np.asarray([row['wolf'] for row in bounds])
    margin = min(heads[:,0].min(), heads[:,1].min(), w-1-heads[:,2].max(), h-1-heads[:,3].max())
    height = np.mean(actor[:,3]-actor[:,1]+1)/h
    return height,margin


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--audio',type=Path)
    parser.add_argument('--clips',action='store_true')
    args = parser.parse_args()
    job = json.loads(args.job.read_text())
    index = args.out/'chunks.json'
    chunks = json.loads(index.read_text()) if index.exists() else {}
    video = args.out/'Pendulum.mp4'
    w,h = probe(video,job['frames'],job['fps'])
    audio = decode(video)
    master = decode(args.audio or job['audio_path'])
    failed = []
    print('shot | visible height | min head margin | audio r | process seconds/frame')
    for s in job['scenes']:
        name = s['id']
        folder = Path(chunks[name]) if chunks else args.out
        bounds = json.loads((folder/('bounds.json' if chunks else name+'.bounds')).read_text())
        frames = s['end_frame'] - s['frame']
        if len(bounds) != frames:
            raise ValueError(name)
        if job['black_frame'] == s['end_frame']-1:
            bounds.pop()
        height,margin = margins([b for b in bounds if 'head' in b],w,h)
        start,end = [round((n-1)*48000/job['fps']) for n in (s['frame'],s['end_frame'])]
        correlation = sync(master[start:end],audio[start:end])
        spf = json.loads((folder/('done.json' if chunks else name+'.json')).read_text())['seconds']/frames
        print(f'{name} {height:.1%} {margin}px {correlation:.5f} {spf:.5f}')
        if margin <= 0 or not correlation > .98:
            failed.append(name)
    last = subprocess.check_output(['ffmpeg','-v','error','-i',str(video),'-vf',
                                    f"select=eq(n\\,{job['frames']-1})",'-frames:v','1',
                                    '-pix_fmt','gray','-f','rawvideo','-'])
    if len(last)!=w*h or max(last)>8:
        failed.append('black frame')
    print('last frame max gray', max(last))
    if args.clips:
        for name,t in CLIPS.items():
            clip = args.out/(name+'.mp4')
            probe(clip,8*job['fps'],job['fps'])
            start = round(t*48000)
            score = sync(master[start:start+384000],decode(clip)[:384000])
            print(name,'audio r',round(score,5))
            if not score>.98:
                failed.append(name)
    if failed:
        raise SystemExit('Review required: '+str(failed))


if __name__ == '__main__':
    main()
