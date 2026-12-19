"""Check for audio drift at every shot using a local waveform cross-correlation."""
import argparse
from pathlib import Path

import numpy as np

from scripts.review import decode
from scripts.rebuild import read

RATE = 48000


def lag_samples(reference, heard, radius):
    """Find offset in samples. Positive means the output sound came late."""
    if len(reference)!=len(heard) or len(reference)<=2*radius:
        raise ValueError('Expected equal windows longer than twice the search radius')
    if min(np.std(reference),np.std(heard))<1e-6:
        raise ValueError('Silent window has no reliable timing')
    length=len(reference)*2
    spectrum=np.fft.rfft(heard,length)*np.conj(np.fft.rfft(reference,length))
    corr=np.fft.irfft(spectrum,length)
    candidates=np.arange(-radius,radius+1)
    return int(candidates[np.argmax(corr[candidates])])


def audit(video, master):
    original,output=decode(master),decode(video)
    offsets=[]
    for scene in read('blender_job')['scenes']:
        for shot in scene.get('shots') or [scene]:
            # Compare a full second around the cut, including both sides of joins.
            start=max(0,round((shot['start']-.5)*RATE))
            window=slice(start,start+RATE)
            offset=lag_samples(original[window],output[window],RATE//10)
            offsets.append(offset)
            if abs(offset)>RATE//1000:
                print(scene['id'],shot['start'],'offset samples',offset)
    print(video.name,len(offsets),'shot windows, min/max lag in samples',min(offsets),max(offsets))
    if max(map(abs,offsets))>RATE//1000:
        raise ValueError('Over 1ms drift')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video',type=Path)
    parser.add_argument('master',type=Path)
    args=parser.parse_args()
    audit(args.video,args.master)
