"""Create motion studies with optional new footage. Python 3.10+, Pillow 10+, FFmpeg."""
from __future__ import annotations
import argparse, math, shutil, subprocess, sys
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageColor

GROUPS = {
    'iris': [1, 13, 18, 24, 25, 31, 42, 44, 57],
    'lock': [3, 8, 23, 27, 28, 53, 63, 67],
    'guide': [4, 11, 16, 17, 39, 49, 65, 66],
    'metric': [5, 21, 41],
    'depth': [6, 30, 32, 40, 62],
    'fan': [7, 20, 22, 43, 45, 52, 58, 61, 70],
    'focus': [2, 9, 10, 14, 19, 33, 34, 51, 55, 60, 68],
    'type': [12, 15, 26, 36, 46, 64],
    'trace': [29, 37, 38, 47, 48, 50, 59, 69],
}
ALIASES = {35:12,54:5,56:16}
KINDS = {i:k for k,ids in GROUPS.items() for i in ids}
INK, PAPER, RED = '#101116', '#F6F4EC', '#FF5B32'
PI = math.pi
sin, cos = math.sin, math.cos

def clip(x):
    return min(1.,max(0.,x))

def phase(x,a,b):
    return clip((x-a)/(b-a))

def smooth(x,a=0.,b=1.):
    v = phase(x,a,b)
    return v*v*(3-2*v)

def arrive(x,a=0.,b=1.):
    return 1-(1-phase(x,a,b))**4

def font_path(path,mono=False):
    if path:
        if not Path(path).is_file():
            raise ValueError(f'Font missing: {path}')
        return path
    options = (['DejaVuSansMono.ttf','consola.ttf','Menlo.ttc'] if mono else
               ['Arial Bold.ttf','arialbd.ttf','LiberationSans-Bold.ttf','DejaVuSans-Bold.ttf'])
    for item in options:
        try:
            ImageFont.truetype(item,20)
            return item
        except OSError:
            pass
    return None

@lru_cache(300)
def face(path,size):
    return ImageFont.truetype(path,size) if path else ImageFont.load_default(size=size)

@lru_cache(100)
def card(i,w):
    h=round(1.32*w)
    tone=[BLUE,PAPER,RED,'#ACED72',INK,'#FFE075','#ADAEFF',PAPER,BLUE,RED][i%10]
    ink=PAPER if tone in (BLUE,INK) else INK
    c=Image.new('RGBA',(w,h))
    d=ImageDraw.Draw(c)
    d.rounded_rectangle((0,0,w-1,h-1),w*.067,tone,outline=ink,width=max(1,w//120))
    # Each small poster is a fresh vector composition.
    d.text((.09*w,.10*w),f'{i+1:02}',font=face(MONO,max(9,w//9)),fill=ink)
    if i%5==0:
        for k in range(12):
            a=k*PI/6
            d.line((w*.5,h*.56,w*(.5+.38*cos(a)),h*.56+w*.38*sin(a)),ink,max(2,w//18))
    elif i%5==1:
        for k in range(5):
            r=w*(.41-k*.067)
            x=w*(.5+k*.04)
            d.ellipse((x-r,.56*h-r,x+r,.56*h+r),outline=ink,width=max(1,w//35))
    elif i%5==2:
        for k in range(4):
            x,y=(.33+.34*(k%2))*w,(.54+.34*(k//2))*w
            d.ellipse((x-w*.17,y-w*.17,x+w*.17,y+w*.17),ink)
    elif i%5==3:
        for k in range(7):
            d.line((.1*w,(.66+.08*k)*w,.9*w,(.32+.08*k)*w),ink,max(1,w//25))
    else:
        d.text((w/2,.55*h),'Aa',anchor='mm',font=face(FONT,round(.59*w)),fill=ink)
    return c

def frame(i,word,t):
    """Draw one scene at normalized time t. All positions use a 1000-unit short side."""
    kind=KINDS[i]
    image=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(image)
    s=min(W,H)/1000
    X,Y=W/2,H/2
    wide,tall=W/s,H/s
    dark=kind in ('depth','trace','lock') or (kind=='type' and i!=15)
    bg,fg=(INK,PAPER) if dark else (PAPER,INK)
    def xy(x,y):
        return (round(X+x*s),round(Y+y*s))
    def rect(x,y,w,h,fill,r=0,edge=None):
        if min(w,h)>0:
            d.rounded_rectangle((*xy(x-w/2,y-h/2),*xy(x+w/2,y+h/2)),r*s,fill=fill,outline=edge,width=max(1,round(2*s)))
    def disc(x,y,r,fill,edge=None,px=2):
        if r>0:
            d.ellipse((*xy(x-r,y-r),*xy(x+r,y+r)),fill,outline=edge,width=max(1,round(px*s)))
    def stroke(points,ink,b=2):
        d.line([xy(*p) for p in points],ink,width=max(1,round(b*s)),joint='curve')
    def fit(text,h,cap=854,mono=False):
        path=MONO if mono else FONT
        ff=face(path,max(1,round(h*s)))
        return face(path,max(1,round(h*s*min(1,cap*s/max(1,ff.getlength(text))))))
    def label(msg,x,y,h,c,width=854,mono=False):
        if h<1:return
        ff=fit(msg,h,width,mono)
        d.text(xy(x,y),msg,fill=c,font=ff,anchor='mm')
    def base(ink,opacity=98):
        col=(*ImageColor.getrgb(ink),opacity) if OVER else ink
        image.paste(col,(0,0,W,H))
    def place(tile,x,y,angle=0):
        if angle:
            tile=tile.rotate(angle,Image.Resampling.BICUBIC,expand=True)
        pos=xy(x,y)
        image.alpha_composite(tile,(pos[0]-tile.width//2,pos[1]-tile.height//2))
    def star(x,y,r,ink,angle=0,n=12):
        for j in range(n):
            a=angle+j*PI*2/n
            stroke([(x,y),(x+r*cos(a),y+r*sin(a))],ink,round(r*.145))
        disc(x,y,.11*r,ink)
    base(bg)
    if kind=='iris':
        # Resolve one counter, then let the matte take its place.
        ff=fit(word,250,810)
        j=next((k for k,v in enumerate(word) if v in 'oO0'),None)
        x=0 if j is None else (ff.getlength(word[:j])+ff.getlength(word[j])/2-ff.getlength(word)/2)/s
        y=0 if j is None else (ff.getbbox(word[j],anchor='mm')[1]+ff.getbbox(word[j],anchor='mm')[3])/(2*s)
        start=arrive(t,0,.24)
        expand=smooth(t,.37,.67)
        leave=smooth(t,.72,1.)
        if expand<1:
            d.text(xy(0,95*(1-start)),word,font=ff,fill=fg,anchor='mm')
        r=ff.size/s*.31*arrive(t,.18,.37)
        if i in (13,25,31,42):
            rect(0,0,wide*arrive(t,.24,.52),tall*expand,INK,40*(1-expand))
        elif i==44:
            d.polygon([xy(-.6*wide,-tall),xy(-.6*wide+wide*2.8*expand,-tall),xy(-.6*wide,tall)],INK)
        else:
            disc(x,y,expand*math.hypot(wide,tall),INK)
        if OVER and expand>=.5:
            base(INK,round(255-180*smooth(t,.54,.7)))
        if t>.17:
            x,y=x*(1-leave),y*(1-leave)
            radius=r+(92-r)*smooth(t,.48,.93)
            disc(x,y,radius,BLUE)
            if t>.49:
                star(x,y,radius*.53*arrive(t,.49,.83),PAPER,t*PI)
    elif kind=='fan':
        base(INK,72)
        spread=arrive(t,0,.52)
        spin=1.14*(1-spread)-.36*t
        for k in range(10):
            enter=arrive(t,.012*k,.36+.012*k)*(1-smooth(t,.72+k*.007,.97+k*.003))
            if enter<.02:continue
            a=2*PI*k/10-PI/2+spin
            rad=min(.36*wide,.361*tall)*enter
            x,y=rad*cos(a),rad*sin(a)
            tilt=-math.degrees(a)-90
            if i==52:
                x,y=(k-4.5)*76*enter,-(k-4.5)*56*enter
                tilt=0
            elif i in (20,22,43,58,61,70):
                x,y=((k%5-2)*181+45*sin(3*t+k))*enter,(-1 if k<5 else 1)*(235+52*cos(k+t*3))*enter
                tilt=0
            tile=card(k,max(12,round(s*153*(.5+.5*enter))))
            place(tile,x,y,tilt)
        rr=92-42*smooth(t,.05,.35)+48*smooth(t,.76,1)
        hh=smooth(t,.15,.39)*(1-smooth(t,.68,.85))
        disc(0,-75*hh,rr,BLUE)
        star(0,-75*hh,rr*.54,PAPER,t*PI)
        label(word,0,55,133*hh,PAPER,438)
        if i==7 and t>.89:
            disc(0,0,math.hypot(wide,tall)*smooth(t,.89,1),BLUE)
    elif kind=='type':
        if i==15:
            base(BLUE,132)
            fg=PAPER
        ff=fit(word,190,830)
        left=-ff.getlength(word)/2
        for k,ch in enumerate(word):
            u=k/max(1,len(word)-1)
            goal=(left+ff.getlength(word[:k])+ff.getlength(ch)*.5)/s
            p=arrive(t,.03+u*.20,.58+u*.19)
            end=smooth(t,.81+u*.04,1.)
            theta=(u-.5)*2.5
            x=(1-p)*sin(theta)*405+goal*p
            y=(1-p)*(110-385*cos(theta))+16*sin((u+t)*PI*2)*(1-p)-end*100
            if ch.isspace():continue
            size=ff.size*2
            tile=Image.new('RGBA',(size,size))
            ImageDraw.Draw(tile).text((size/2,size/2),ch,font=ff,anchor='mm',fill=fg)
            if end:tile.putalpha(tile.getchannel('A').point(lambda a: round(a*(1-end))))
            place(tile,x,y,-math.degrees(theta)*(1-p))
        if i==15:disc(0,0,math.hypot(wide,tall)*smooth(t,.84,1.),INK)
    elif kind=='trace':
        base(INK,92)
        p=arrive(t,.01,.64)
        y=-125*smooth(t,.22,.57)
        for j in range(3):
            r=133-j*18
            end=2*PI*arrive(t,.035*j,.5+.035*j)
            if end>.01:
                d.arc((*xy(-r,y-r),*xy(r,y+r)),-90,math.degrees(end)-90,BLUE,max(1,round(3*s)))
        star(0,y,78*p,PAPER,(p-1)*1.6)
        label(word,0,119-16*p,148*arrive(t,.42,.68),PAPER,790)
    elif kind=='lock':
        n=min(int(t*9),6)
        tone=[BLUE,INK,PAPER,RED,INK,BLUE,INK][n]
        base(tone,120)
        if n<6:
            for k in range(7):
                r=155+k*78
                if n%2:rect(0,0,r*1.5,r*1.5,None,35,PAPER if n!=3 else INK)
                else:disc(0,0,r,None,INK if n!=4 else BLUE,5)
        rect(0,0,740,212,INK,8)
        label(word,0,0,145,PAPER,670)
    elif kind=='focus':
        p=arrive(t,.18,.66)
        rect(0,0,210+584*p,110+380*p,INK,55-25*p)
        if t<.23:label('+',0,0,66,PAPER)
        else:
            label(word,0,-138*p,71*p,PAPER,675)
            for k in range(3):
                v=arrive(t,.31+.07*k,.6+.07*k)
                rect(-312+312*v,-29+81*k,624*v,53,BLUE if k==1 else '#363740',16)
        x=316*(1-arrive(t,0,.19))+225*smooth(t,.26,.63)
        y=285*(1-arrive(t,0,.19))+54*smooth(t,.26,.63)
        d.polygon([xy(x,y),xy(x+53,y+32),xy(x+22,y+37),xy(x+14,y+63)],PAPER,outline=INK)
    elif kind=='guide':
        if not OVER:
            rect(0,34,835,502,INK,28)
            for k in range(5):rect(0,-100+68*k,678,41,BLUE if k==2 else '#373842',11)
        rect(0,-tall*.32,840*arrive(t,0,.2),116,INK,58)
        if t>.13:label(word,0,-tall*.32,65,PAPER,745)
        r=204*(1-smooth(t,.33,.7))+68
        disc(0,34,r,None,RED,9)
        disc(0,34,13*smooth(t,.43,.63),RED)
    elif kind=='metric':
        label(word,0,-275,126,INK,792)
        for k in range(10):
            h=(72+275*(k/9)**2)*arrive(t,.09+k*.046,.46+k*.049)
            rect((k-4.5)*80,217-h/2,58,h,BLUE if k>=7 else INK,12)
        stroke([(-405,245),(405,245)],INK,2)
    elif kind=='depth':
        for j in range(5):
            z=1.05+j-2.85*arrive(t,0,.75)
            if z<.22:continue
            size=round(450*s/z)
            for sign in (-1,1):
                x=sign*(330+235/z)
                place(card(j+(5 if sign>0 else 0),size),x,0,sign*9)
        label(word,0,0,120*arrive(t,.13,.58),PAPER,605)
    return image

def render():
    global W,H,FONT,MONO,OVER,BLUE
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ids',default='01,07,15,47',help='Comma-separated study IDs. One template per family.')
    p.add_argument('--words',default='Motion|in|sync.|5zoo',help='One short phrase per scene, separated by |')
    p.add_argument('--seconds',type=float,default=2.5,help='Seconds per scene')
    p.add_argument('--size',default='720x1280')
    p.add_argument('--fps',type=int,default=30)
    p.add_argument('--input',type=Path,help='Optional footage. Centre-cropped to fill. Short sources end the render.')
    p.add_argument('--audio',type=Path,help='Optional replacement soundtrack')
    p.add_argument('--font',help='Path to a TTF or OTF file')
    p.add_argument('--accent',default='#254EFF',help='Hex colour')
    p.add_argument('--output',type=Path,default=Path('motion.mp4'))
    args=p.parse_args()
    try:
        ids=[int(z) for z in args.ids.split(',')]
        ids=[ALIASES.get(k,k) for k in ids]
        W,H=map(int,args.size.lower().split('x'))
        BLUE=args.accent
        if not BLUE.startswith('#') or len(BLUE)!=7:raise ValueError('Use #RRGGBB')
        ImageColor.getrgb(BLUE)
        FONT=font_path(args.font)
        MONO=font_path(None,True)
    except (ValueError,OSError) as e:p.error(str(e))
    words=[s.strip() for s in args.words.split('|')]
    if any(k not in KINDS for k in ids):p.error('IDs must be between 01 and 70')
    if len(words)!=len(ids) or any(not z or len(z)>60 for z in words):
        p.error('Provide one nonempty short phrase per ID, up to 60 characters')
    if min(W,H)<240 or max(W,H)>4096 or W%2 or H%2:p.error('Use even dimensions from 240 to 4096')
    if not 8<=args.fps<=60 or not .4<=args.seconds<=120:p.error('Use 8 to 60 fps and 0.4 to 120 seconds per scene')
    if args.output.suffix.lower()!='.mp4':p.error('Choose an MP4 output')
    if args.output.exists():p.error('Output already exists. Choose a new filename.')
    for path in (args.input,args.audio):
        if path and not path.is_file():p.error(f'Missing input {path}')
    if not shutil.which('ffmpeg'):p.error('Install FFmpeg and add it to PATH')
    OVER=bool(args.input)
    n=round(args.fps*args.seconds)
    duration=n*len(ids)/args.fps
    args.output.parent.mkdir(parents=True,exist_ok=True)
    cmd=['ffmpeg','-nostdin','-loglevel','error','-n','-f','rawvideo','-pix_fmt','rgba',
         '-s',f'{W}x{H}','-r',str(args.fps),'-i','pipe:0']
    if OVER:
        cmd+=['-i',str(args.input.resolve())]
    if args.audio:
        cmd+=['-i',str(args.audio.resolve())]
    if OVER:
        filt=(f'[1:v:0]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},'
              f'setsar=1,fps={args.fps},setpts=PTS-STARTPTS[base];'
              '[base][0:v]overlay=shortest=1:format=auto,format=yuv420p[out]')
        cmd+=['-filter_complex',filt,'-map','[out]']
    else:
        cmd+=['-map','0:v']
    if args.audio or OVER:
        cmd+=['-map',f'{int(OVER)+1 if args.audio else 1}:a:0?','-c:a','aac','-b:a','192k',
              '-af','apad','-shortest']
    cmd+=['-t',str(duration),'-r',str(args.fps),'-c:v','libx264','-crf','16','-preset','veryfast','-pix_fmt','yuv420p',
          '-map_metadata','-1','-movflags','+faststart',str(args.output.resolve())]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        with proc.stdin:
            for k,word in zip(ids,words):
                print(f'{k:02} / {KINDS[k]} / {word}',flush=True)
                for j in range(n):
                    proc.stdin.write(frame(k,word,j/(n-1)).tobytes())
    except BrokenPipeError:
        if proc.wait():sys.exit('FFmpeg did not complete the render.')
        print('Source video ended before the last scene.',file=sys.stderr)
    finally:
        proc.wait()
    if proc.returncode:sys.exit(f'FFmpeg exited with {proc.returncode}')
    print(args.output)

if __name__=='__main__':
    render()
