"""Generate timed cards and libass karaoke tracks from read-only Suno alignment."""
import json
import re
from functools import lru_cache
from pathlib import Path

import yaml
from PIL import ImageFont
from app.performance import choose,shape

ROOT=Path(__file__).resolve().parents[1]
PACK=ROOT/'builds/pendulum'
FONTS=ROOT/'assets/fonts'
PAPER='fff3cd'
DARK='121422'
ACCENT='ffca53'
CYAN='69f9ff'
FAMILIES={'Special Elite':'specialelite','Bowlby One':'bowlbyone','Caveat':'caveat'}


def plan():
    dictionary={}
    for line in (ROOT/'assets/pronunciation/pendulum.dict').read_text().splitlines():
        key,*phones=line.split('#')[0].split()
        dictionary[key]=[shape(p.rstrip('012')) for p in phones]
    result=[]
    last={}
    for i,src in enumerate(json.loads((PACK/'lyrics.json').read_text())['lines'],1):
        font,effect,colour='Special Elite','type',ACCENT
        if 34<=i<=43: font,effect,colour='Bowlby One','stutter',CYAN
        if 44<=i<=50: font,effect='Caveat','paper'
        if i>=51: font,effect='Bowlby One','unfold'
        if i==25: effect='vanish'
        verb,gesture,accent=choose(src['words'],src['start'],last)
        row=dict(id=src['id'],start=src['start'],end=src['end'],font=font,effect=effect,
                 colour=colour,verb=verb,gesture=gesture,accent=accent,position={},words=[])
        for w in src['words']:
            key=w['word'].strip(".,!?")
            fx={'tick':'stamp','leans':'lean','down':'drop','crooked':'crooked','thin':'thin'}.get(key,effect)
            effects=[fx]
            if effect=='stutter': effects.append('speed')
            row['words'].append(dict(word=w['word'].lower(),start=w['start'],end=w['end'],
                font='Bowlby One' if key=='tick' else font,colour=colour,effects=effects,
                position={},mouth=dictionary[key]))
        result.append(row)
    return result


@lru_cache(None)
def font_metrics(name):
    name=FAMILIES[name]
    return ImageFont.truetype(str(FONTS/name/(name+'.ttf')),100)


def layout(line,profile,p):
    w,h=p['width'],p['height']
    safe=p['safe_zone_percent']
    maxw=w*(.96-(safe['left']+safe['right'])/100)
    bottom=h*(.99-safe['bottom']/100)
    words=line['words']
    # Match libass nominal em to ascent plus descent; reserve a side bearing.
    widths=[font_metrics(x['font']).getlength(x['word'])/100+.35 for x in words]
    size=min(h*.054,w*.055)
    if line['font']=='Caveat': size*=1.27
    split=min(range(1,len(words)),key=lambda n:max(sum(widths[:n]),sum(widths[n:]))) if len(words)>1 else 1
    groups=[range(len(words))]
    if size*sum(widths)>maxw*1.22:
        groups=[range(split),range(split,len(words))]
    size=min(size,(maxw-40)/max(sum(widths[k] for k in g) for g in groups))
    height=size*1.56
    top=bottom-height*len(groups)
    span=max(sum(widths[k] for k in g) for g in groups)*size+36
    line['position'][profile]=[round((w-span)/2),round(top),round(span),round(bottom-top)]
    for j,g in enumerate(groups):
        x=(w-size*sum(widths[k] for k in g))/2
        for k in g:
            word=words[k]
            em=sum(font_metrics(word['font']).getmetrics())/100
            word['position'][profile]=[round(x+size*widths[k]/2),round(top+(j+.53)*height),round(size*em)]
            x+=size*widths[k]


def stamp(t):
    cs=round(t*100)
    return f'{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}'


def bgr(colour):
    return '&H'+bytes.fromhex(colour)[::-1].hex().upper()+'&'


def event(level,start,end,tags,text):
    return f'Dialogue: {level},{stamp(start)},{stamp(end)},ink,,0,0,0,,{{{tags}}}{text}'


def track(lines,profile,p):
    w,h=p['width'],p['height']
    out=[f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: ink,Special Elite,50,&H00FFFFFF,&H00CDF3FF,&H00221412,&H00221412,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"""]
    for line in lines:
        layout(line,profile,p)
        x,y,width,height=line['position'][profile]
        start,end=line['start'],line['end']
        hidden=line['effect']=='vanish'
        if not hidden:
            for offset,col,dx in [(0,DARK,width),(0,line['colour'],6),(width-6,line['colour'],6)]:
                tags=rf'\an7\pos({x+offset},{y})\p1\1c{bgr(col)}'
                out.append(event(0,start,end,tags,f'm 0 0 l {dx} 0 {dx} {height} 0 {height}'))
        for word in line['words']:
            x,y,fs=word['position'][profile]
            fx=word['effects'][0]
            a=word['start']
            duration=max(1,round(word['end']*100)-round(a*100))
            style=rf"\fn{word['font']}\fs{fs}\an5"
            pos=rf'\pos({x},{y})'
            if a>start+.01 and not hidden:
                out.append(event(1,start,a,style+pos+r'\1c&HBDBAB5&',word['word']))
            motion={
                'stamp':r'\fscx120\fscy128\frz-8\t(0,90,\fscx100\fscy100\frz0)',
                'stutter':r'\fscx75\t(0,40,\fscx110)\t(40,90,\fscx100)',
                'lean':r'\t(0,230,\fax-0.28)',
                'crooked':r'\frz5\t(0,160,\frz-5)',
                'thin':r'\t(0,220,\fscx55)',
                'unfold':r'\fscy18\t(0,120,\fscy100)',
                'type':r'\fad(35,0)',
                'paper':r'\frz2\t(0,110,\frz0)',
                'vanish':r'\alpha&HFF&',
            }.get(fx,'')
            if fx=='drop':
                pos=rf'\move({x},{y-fs//5},{x},{y+fs//8},0,190)'
            tags=style+pos+motion+rf"\1c{bgr(word['colour'])}\2c{bgr(PAPER)}\kf{duration}"
            out.append(event(2,a,end,tags,word['word']))
    return '\n'.join(out)+'\n'


def main():
    rows=plan()
    for profile,p in yaml.safe_load((PACK/'delivery/profiles.yaml').read_text())['profiles'].items():
        content=track(rows,profile,p)
        (PACK/f"lyrics-{profile.replace(':','x')}.ass").write_text(content)
    (PACK/'typography.json').write_text(json.dumps({'lines':rows},indent=2)+'\n')
    print(len(rows),'lines',sum(len(l['words']) for l in rows),'words',len(set(l['gesture'] for l in rows)),'gestures')


if __name__=='__main__':
    main()
