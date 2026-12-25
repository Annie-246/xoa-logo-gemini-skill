"""Remove the visible Gemini star from one constant-rate clip. Always use a new output path."""
import argparse, json, subprocess as sp, tempfile
from fractions import Fraction
from pathlib import Path
import cv2 as cv
import numpy as np

def probe(f):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(f)]))['streams']

def video(streams):
    return next(s for s in streams if s['codec_type']=='video')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--center',type=int,nargs=2,metavar=('X','Y'))
    p.add_argument('--width',type=int,help='Visible star width in pixels')
    p.add_argument('--texture',type=int,nargs=2,metavar=('DX','DY'),help='Track a second star and borrow texture at this offset')
    p.add_argument('--fixed-second',action='store_true')
    p.add_argument('--confirmed',action='store_true',help='Manually confirmed mark on low contrast footage')
    a=p.parse_args()
    out=a.output
    qa=out.with_suffix('.qa.jpg')
    if out.suffix.lower()!='.mp4' or out.exists() or qa.exists():
        p.error('Use a fresh .mp4 name')
    streams=probe(a.source)
    v=video(streams)
    w,h=v['width'],v['height']
    rate=v['avg_frame_rate']
    if Fraction(rate)!=Fraction(v['r_frame_rate']) or w%2 or h%2 or any(int(d.get('rotation',0)) for d in v.get('side_data_list',[])):
        p.error('Normalize orientation and constant frame rate first')
    # Flow places the star 1/6 of the short side from both edges, 1/15 of it wide.
    short=min(w,h)
    x,y=a.center or (round(w-short/6),round(h-short/6))
    r=round((a.width or short/15)*40/48)
    if r<8 or min(x,y,w-x,h-y)<r:
        p.error('Invalid mark region')
    alpha=cv.resize(np.load(Path(__file__).resolve().parents[1]/'assets/alpha-video.npy'),(2*r,2*r))
    template=np.uint8(alpha*600)
    mask=(alpha>.04).astype('uint8')
    ring=cv.morphologyEx(mask,cv.MORPH_GRADIENT,np.ones((3,3),'uint8'))>0
    mix=cv.GaussianBlur(cv.dilate(mask.astype('f'),np.ones((13,13),'uint8')),(0,0),2.4)[:,:,None]
    def patch(frame,u,v):
        if min(u,v,w-u,h-v)<r:
            raise ValueError('Texture offset outside image')
        return frame[v-r:v+r,u-r:u+r]
    def match(b):
        return cv.matchTemplate(cv.cvtColor(b,cv.COLOR_BGR2GRAY),template,cv.TM_CCOEFF_NORMED)
    def restore(frame):
        b=patch(frame,x,y)
        m=alpha[:,:,None]
        b[:]=np.clip(np.rint((b.astype('f')-255*m)/(1-m)),0,255)
        channels=cv.cvtColor(b,cv.COLOR_BGR2YCrCb)
        channels[:,:,1:]=cv.GaussianBlur(channels[:,:,1:],(0,0),1.65)
        lum=channels[:,:,0].copy()
        lum[ring]=cv.medianBlur(lum,5)[ring]
        channels[:,:,0]=lum
        b[:]=cv.cvtColor(channels,cv.COLOR_YCrCb2BGR)
        if a.texture:
            u,t=x,y
            if not a.fixed_second:
                d=min(round(.8*r),min(x,y,w-x,h-y)-r)
                scores=match(frame[y-r-d:y+r+d,x-r-d:x+r+d])
                _,peak,_,(i,j)=cv.minMaxLoc(scores)
                if peak<.23:
                    return
                u,t=x+i-d,y+j-d
            dx,dy=a.texture
            dest=patch(frame,u,t)
            src=patch(frame,u+dx,t+dy).astype('f')
            edge=1-mix
            blur=lambda z:cv.GaussianBlur(z,(0,0),r/4)
            correction=blur((dest-src)*edge)/np.maximum(blur(edge[:,:,0])[:,:,None],.001)
            dest[:]=np.clip((src+correction)*mix+dest*edge,0,255)
    import os
    cap=cv.VideoCapture(os.path.relpath(a.source) if a.source.resolve().drive==Path.cwd().drive else str(a.source))
    count=int(cap.get(cv.CAP_PROP_FRAME_COUNT))
    samples=set(np.linspace(0,count-1,6,dtype=int))
    rows=[]
    before=[]
    after=[]
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        file=Path(tmp)/'render.mp4'
        cmd=['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r',rate,'-i','-','-i',str(a.source),'-map','0:v','-map','1:a?','-c:a','copy','-c:v','libx264','-crf','15','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart',str(file)]
        with sp.Popen(cmd,stdin=sp.PIPE) as proc:
            while True:
                ok,f=cap.read()
                if not ok:break
                n=len(before)
                area=np.s_[max(0,y-2*r):y+2*r,max(0,x-2*r):x+2*r]
                if n in samples: original=f[area].copy()
                before.append(float(match(patch(f,x,y))[0,0]))
                restore(f)
                after.append(float(match(patch(f,x,y))[0,0]))
                if n in samples:rows.append(np.vstack([original,f[area]]))
                proc.stdin.write(f.tobytes())
        cap.release()
        if proc.returncode or len(before)!=count or not rows:
            raise RuntimeError('Encoding or input frame count problem')
        result=probe(file)
        if int(video(result)['nb_frames'])!=count or sum(s['codec_type']=='audio' for s in result)!=sum(s['codec_type']=='audio' for s in streams):
            raise RuntimeError('Frame or audio stream count changed')
        print('frames',count,'median correlation before/after',np.median(before),np.median(after))
        if not a.confirmed and (np.median(before)<.28 or np.median(after)>=np.median(before)):
            p.error('Weak evidence. Check source, center, width and shot boundaries.')
        qa.write_bytes(cv.imencode('.jpg',np.hstack(rows))[1].tobytes())
        file.rename(out)

if __name__=='__main__':
    main()

