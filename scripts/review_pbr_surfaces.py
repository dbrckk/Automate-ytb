"""Reproducible mapped-material review, using original 3D height-field geometry.

This produces source maps, a flat/relit comparison and a short lighting-motion
proof. It is not a finished scientific video or a claim of photorealism.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
try:
    from automate_ytb.pbr_surface import shade_maps, render_surface, VERSION
except ImportError:
    from pbr_surface import shade_maps, render_surface, VERSION


def smooth_noise(n, k, rng):
    v = rng.random((k,k), dtype=np.float32)
    im = Image.fromarray(v,mode='F').resize((n,n),Image.Resampling.BICUBIC)
    return np.asarray(im,dtype=np.float32)-.5


def create_maps(root: Path, size: int=1024):
    root.mkdir(parents=True,exist_ok=True)
    n=size; rng=np.random.default_rng(815)
    yy,xx=np.mgrid[-1:1:complex(n),-1:1:complex(n)].astype(np.float32)
    # Multi-octave displacement on an original rocky 3D relief surface.
    noise=sum(a*smooth_noise(n,k,rng) for k,a in ((6,1.),(15,.48),(38,.22),(95,.11),(225,.05),(500,.019)))
    angle=np.arctan2(yy,xx)
    radius=np.sqrt((xx*1.03)**2+(yy*.94)**2)
    edge=.82+.035*np.sin(angle*5+.9)+.022*np.sin(angle*9-1.6)+.018*noise
    inside=radius<edge
    dome=np.sqrt(np.clip(1.-(radius/np.maximum(edge,.1))**2,0.,1.))*.53
    height=dome+.095*noise
    cavity=np.zeros_like(height)
    # Irregular crater bowls with raised rims; derive all normals from
    # geometry, rather than deriving a bevel from a silhouette.
    for cx,cy,r,depth in [(-.30,-.20,.23,.091),(.29,.20,.18,.072),(.22,-.37,.11,.050),(-.28,.38,.12,.048),(.47,-.08,.085,.038),(-.04,.10,.08,.035),(-.49,.03,.072,.028)]+[(float(rng.uniform(-.57,.57)),float(rng.uniform(-.57,.57)),float(rng.uniform(.012,.045)),float(rng.uniform(.006,.018))) for _ in range(90)]:
        d=np.sqrt((xx-cx)**2+(yy-cy)**2)/r
        d=d*(1.+.055*np.sin(4*np.arctan2(yy-cy,xx-cx)+cx*10))
        bowl=np.exp(-d**4*1.8)*depth
        rim=np.exp(-((d-1.03)/.14)**2)*depth*.24
        height+=rim-bowl
        cavity+=bowl*3.1
    # Weathered fissures and mineral inclusions persist in object coordinates.
    vein=np.exp(-((np.sin(xx*15+yy*6+noise*5))/.16)**2)*np.clip(.6+noise,0,1)
    height-=vein*.011
    dy,dx=np.gradient(height,2/(n-1),2/(n-1))
    normal=np.stack([-dx,dy,np.ones_like(dx)],axis=-1)
    normal/=np.maximum(np.linalg.norm(normal,axis=-1,keepdims=True),1e-6)
    albedo=np.stack([.36+.19*noise+.15*vein,.32+.15*noise+.08*vein,.28+.14*noise+.045*vein],axis=-1)
    albedo+=np.clip(noise[...,None],-.18,.18)*.15
    alpha=np.clip((edge-radius)*n/2,0,1)
    rgba=np.concatenate([np.clip(albedo,0,1),alpha[...,None]],axis=-1)
    rough=np.clip(.76+.17*noise-.26*vein,.35,.95)
    metal=np.clip(.05+.32*vein+.08*noise,0,.7)
    ao=np.clip(.93-cavity-.15*np.maximum(-noise,0)-.16*vein,.40,1.)
    source={'albedo':Image.fromarray(np.uint8(np.rint(rgba*255)), 'RGBA'),
            'normal':Image.fromarray(np.uint8(np.rint(np.clip(normal*.5+.5,0,1)*255)),'RGB'),
            'roughness':Image.fromarray(np.uint8(np.rint(rough*255)), 'L'),
            'metallic':Image.fromarray(np.uint8(np.rint(metal*255)), 'L'),
            'occlusion':Image.fromarray(np.uint8(np.rint(ao*255)), 'L')}
    for name,im in source.items(): im.save(root/(name+'.png'))
    return source


def font(size,bold=False):
    for path in ('/usr/share/fonts/truetype/lato/Lato-Bold.ttf' if bold else '/usr/share/fonts/truetype/lato/Lato-Regular.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'):
        if Path(path).exists():return ImageFont.truetype(path,size)
    return ImageFont.load_default()


def review(root: Path):
    source=create_maps(root)
    layer={'file':'albedo.png','surfaceMaps':{x:x+'.png' for x in ('normal','roughness','metallic','occlusion')}, 'rightsConfirmed':True}
    shaded,report=render_surface(root,layer)
    assert shaded.getchannel('A').tobytes()==source['albedo'].getchannel('A').tobytes()
    assert shaded.tobytes()==render_surface(root,layer)[0].tobytes()
    assert shaded.tobytes()!=source['albedo'].tobytes()
    shaded.save(root/'shaded.png')
    # Native-resolution albedo vs mapped relief, same geometry and silhouette.
    canvas=Image.new('RGB',(1400,940),(13,19,30)); draw=ImageDraw.Draw(canvas)
    draw.text((50,36),'MATERIAL LAB / VOL. 01',font=font(24,True),fill=(150,177,200))
    draw.text((50,78),'Surface relief from real normal maps',font=font(46,True),fill=(239,243,248))
    for x,label,image in ((40,'ALBEDO ONLY',source['albedo']),(710,'GGX STUDIO LIGHT',shaded)):
        plate=image.resize((650,650),Image.Resampling.LANCZOS)
        canvas.paste(plate,(x,160),plate)
        draw.text((x+15,815),label,font=font(28,True),fill=(242,222,184))
    draw.text((55,876),'Same original geometry  /  1024 px source maps  /  linear-light shading',font=font(24),fill=(150,177,200))
    canvas.save(root/'material-review.jpg',quality=95)
    (root/'material-provenance.json').write_text(json.dumps(report,indent=2)+'\n')
    return source,report


def animate(root,source):
    # Actual shader evaluation at each frame, not crossfading still images.
    # A moving key light reveals the same relief while the plate stays fixed.
    w,h=720,1280; fps=30; count=120
    args=[source[k].resize((720,720),Image.Resampling.BILINEAR) for k in ('albedo','normal','roughness','metallic','occlusion')]
    proc=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(fps),'-i','-','-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(root/'material-motion.mp4')],stdin=subprocess.PIPE)
    for frame in range(count):
        phase=frame/(count-1); a=math.cos(math.pi*phase)*1.12
        lights=(((math.sin(a),.58,math.cos(a)),(1.,.87,.70),2.6),((-.4,-.23,.9),(.45,.65,1.),.45))
        im=shade_maps(*args,lights=lights)
        canvas=Image.new('RGB',(w,h),(12,18,28)); d=ImageDraw.Draw(canvas)
        d.text((45,92),'MATERIAL STUDY',font=font(20,True),fill=(132,169,200))
        d.text((45,143),'Light reveals',font=font(53,True),fill=(244,245,242))
        d.text((45,202),'the geometry.',font=font(53,True),fill=(244,245,242))
        canvas.paste(im,(0,260),im)
        d.text((45,1010),'Moving key light  /  fixed surface',font=font(24),fill=(218,226,233))
        d.line((45,1085,675,1085),fill=(49,67,85),width=4)
        d.ellipse((45+630*phase-6,1079,45+630*phase+6,1091),fill=(247,189,111))
        proc.stdin.write(canvas.tobytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError('FFmpeg encode failed')
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(root/'material-motion.mp4'),'-f','null','-'],check=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--motion',action='store_true');args=p.parse_args()
    source,report=review(args.out)
    if args.motion: animate(args.out,source)
    print(json.dumps(report,indent=2))