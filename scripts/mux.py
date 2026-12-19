"""Join closed GOPs on explicit editorial boundaries, not inferred MP4 durations."""
import json
import subprocess as sp


def playlist(scenes):
    return ''.join(f"file '{s['id']}.mp4'\nduration {(s['end_frame']-s['frame'])/30:.6f}\n"
                   for s in scenes)


def mux(scenes,out,audio,preview=False):
    files = out/'list.txt'
    files.write_text(playlist(scenes))
    start = (scenes[0]['frame']-1)/30
    frames = scenes[-1]['end_frame']-scenes[0]['frame']
    dur = frames/30
    target = out/('preview.mp4' if preview else 'Pendulum.mp4')
    temp = target.with_suffix('.partial.mp4')
    sp.run(['ffmpeg','-v','error','-y','-f','concat','-i',str(files),'-ss',str(start),
            '-i',str(audio),'-t',str(dur),'-c:v','copy','-c:a','aac','-b:a','192k',
            '-af',f'afade=t=out:st={dur-.2}:d=0.2','-movflags','+faststart',str(temp)],check=True)
    data = json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v',
                      '-show_entries','packet=pts:stream=time_base','-of','json',str(temp)]))
    num,den = map(int,data['streams'][0]['time_base'].split('/'))
    pts = sorted(p['pts'] for p in data['packets'])
    if len(pts)!=frames or any(p*num*30!=i*den for i,p in enumerate(pts)):
        raise ValueError('Video timestamps are not contiguous at 30fps')
    temp.replace(target)
    print(target.name,len(pts),'timestamps verified at 30fps')
