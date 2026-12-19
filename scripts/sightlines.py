"""Compare every measured head with visible ASS card rectangles in the 16:9 master."""
import json
from argparse import ArgumentParser
from pathlib import Path

from scripts.rebuild import read


def crosses(head, card, scale):
    left,top,right,bottom=head
    x,y,w,h=(v*scale for v in card)
    return left<x+w and right>=x and top<y+h and bottom>=y


def audit(folder,width):
    lines=read('typography')['lines']
    conflicts=[]
    checked=0
    for scene in read('blender_job')['scenes']:
        bounds=json.loads((folder/(scene['id']+'.bounds')).read_text())
        if len(bounds)!=scene['end_frame']-scene['frame']:
            raise ValueError(scene['id'])
        for i,record in enumerate(bounds,scene['frame']-1):
            t=i/30
            if t>=223.3 or 149<=t<160:
                continue
            for line in lines:
                if round(line['start'],2)<=t<round(line['end'],2) and line['effect']!='vanish':
                    checked+=1
                    if crosses(record['head'],line['position']['16:9'],width/1920):
                        conflicts.append((scene['id'],i+1,line['id']))
    print(width,checked,'head/card checks,',len(conflicts),'intersections')
    if conflicts:
        raise ValueError(conflicts[:10])


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('width',type=int)
    args=parser.parse_args()
    audit(args.folder,args.width)
