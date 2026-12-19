"""Audit the actual Pendulum MP4 for mobile delivery and unexpected blank frames."""
import argparse
import json
from pathlib import Path
import struct
import subprocess

import numpy as np

from scripts.cut_sync import audit as check_music
from scripts.sightlines import audit as check_type


def atoms(stream,length):
    """Walk top-level MP4 box headers without loading the media payload."""
    order=[]
    while stream.tell()<length:
        pos=stream.tell()
        header=stream.read(8)
        if len(header)!=8:
            raise ValueError('Truncated MP4 header')
        size,name=struct.unpack('>I4s',header)
        if size==1:
            extended=stream.read(8)
            if len(extended)!=8:
                raise ValueError('Missing extended size')
            size=struct.unpack('>Q',extended)[0]
        elif size==0:
            size=length-pos
        if not stream.tell()<=pos+size<=length:
            raise ValueError('Invalid MP4 box length')
        order.append(name)
        stream.seek(pos+size)
    return order


def mobile(video):
    with video.open('rb') as f:
        boxes=atoms(f,video.stat().st_size)
    if boxes.index(b'moov')>boxes.index(b'mdat'):
        raise ValueError('Move the MP4 index ahead of media for progressive playback')
    data=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams',
                                            '-of','json',str(video)]))
    video_info,audio_info=data['streams']
    if (video_info['codec_name'],video_info['pix_fmt'],audio_info['codec_name'])!=('h264','yuv420p','aac'):
        raise ValueError('Expected H.264 yuv420p and AAC')
    print(video.name,'faststart H.264 yuv420p AAC')
    return video_info['width']


def check_frames(video):
    # One small luma plane per frame. Preserve presentation order without resampling time.
    cmd=['ffmpeg','-v','error','-xerror','-threads','2','-i',str(video),'-an',
         '-vf','scale=96:54:flags=area','-fps_mode','passthrough','-pix_fmt','gray',
         '-f','rawvideo','-']
    luma=np.frombuffer(subprocess.check_output(cmd),dtype=np.uint8).reshape(-1,96*54)
    blank=(np.flatnonzero(luma.max(axis=1)<=8)+1).tolist()
    if len(luma)!=6780 or blank!=[6780]:
        raise ValueError(f'{len(luma)} frames, black frames {blank[:15]}')
    print(len(luma),'decoded frames, black only on frame',blank[0])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('master',type=Path)
    args=parser.parse_args()
    video=args.folder/'Pendulum.mp4'
    width=mobile(video)
    check_frames(video)
    check_music(video,args.master)
    check_type(args.folder,width)
