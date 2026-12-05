"""Original analytic macro illustration of the Leidenfrost effect. Not CFD.
30 fps/48 kHz shared timeline. No external media or recorded music.
"""
import math, os, subprocess, wave, json
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter,sosfilt
W,H,FPS,D=540,960,30,30
OUT=Path(os.environ.get('LEIDENFROST_OUT',Path(__file__).parent));OUT.mkdir(parents=True,exist_ok=True)
cv2.setNumThreads(1)
RNG=np.random.default_rng(42)
Y,X=np.mgrid[:H,:W].astype(np.float32)
TAU=math.tau
COL=(105,225,249); AMB=(255,177,89); WHITE=(237,246,250)
FONT='/usr/share/fonts/truetype/lato/Lato-Heavy.ttf'; REG='/usr/share/fonts/truetype/lato/Lato-Regular.ttf'
if not Path(FONT).exists(): FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';REG='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
fonts={}
def font(s,b=True):
 k=(s,b)
 if k not in fonts:fonts[k]=ImageFont.truetype(FONT if b else REG,s)
 return fonts[k]
def smooth(x):x=np.clip(x,0,1);return x*x*(3-2*x)
def mix(a,b,x):return a+(b-a)*x
# Original coherent metal roughness and scratches, anchored to surface coordinates.
noise=RNG.random((64,64),dtype=np.float32);noise=cv2.resize(noise,(W,H),interpolation=cv2.INTER_CUBIC)
fine=RNG.normal(0,1,(H,W)).astype(np.float32)
def plate(cut=False):
 horizon=595 if cut else 365
 q=np.maximum((Y-horizon)/(H-horizon),0)
 glow=np.exp(-((X-280)/320)**2-((Y-horizon)/240)**2)
 sky=np.stack([8+14*glow,15+23*glow,24+30*glow],axis=-1)
 scratch=np.sin(X*2.7+Y*.018)*.6+np.sin(X*.73+Y*.022)*.55
 surface=22+24*q+12*noise+3*fine+4*scratch
 hot=np.exp(-((X-310)/310)**2-((Y-625)/300)**2)
 metal=np.stack([surface+22*hot,surface+7*hot,surface-1*hot],axis=-1)
 # Broad reflected area lights and a warm reflection at the horizon.
 strip=np.exp(-((X-70-0.18*(Y-horizon))/42)**2)*(.30+.70*q)
 metal+=strip[...,None]*np.array([25,45,58],np.float32)
 metal+=np.exp(-((Y-horizon)/12)**2)[...,None]*np.array([23,19,12],np.float32)
 bg=np.where((Y>=horizon)[...,None],metal,sky)
 if cut:
  # exposed rough metallic cross section, amber hot edge
  mask=Y>=646
  edge=np.exp(-((Y-647)/9)**2)
  strata=10*np.sin(Y*.085+noise*5)+6*fine
  m=np.stack([40+strata+23*hot,29+strata*.65,25+strata*.5],-1)
  m+=edge[...,None]*np.array([160,75,18],np.float32)
  bg=np.where(mask[...,None],m,bg)
 vign=1-.30*((X-W/2)/(W/2))**2-.15*((Y-H/2)/(H/2))**2
 return np.clip(bg*vign[...,None],0,255).astype(np.uint8)
BASE=plate(); CUT=plate(True)
# analytic orthographic ellipsoid surface, refraction approximation and Schlick reflection
# spherical projection uses real normal direction; background ray bending is illustrative.
def drop(im,cx,cy,rx,ry,ground,opacity=1,reflect=True):
 if rx<2 or ry<2:return
 if reflect:
  # cast shadow plus blurred reflection on the metal
  x0=max(0,int(cx-rx*1.6));x1=min(W,int(cx+rx*1.6)+1);y0=max(0,int(ground-ry*.25));y1=min(H,int(ground+ry*1.5)+1)
  if x1>x0 and y1>y0:
   xx=(X[y0:y1,x0:x1]-cx)/rx;yy=(Y[y0:y1,x0:x1]-ground)/max(5,ry*.24)
   sh=np.exp(-xx*xx*1.7-yy*yy)*.63*opacity
   refl=np.exp(-xx*xx*2-((yy-1.6)/2.6)**2)*.11*opacity
   patch=im[y0:y1,x0:x1].astype(np.float32)*(1-sh[...,None])+refl[...,None]*np.array([90,168,184])
   im[y0:y1,x0:x1]=np.clip(patch,0,255).astype(np.uint8)
 x0=max(0,int(cx-rx-2));x1=min(W,int(cx+rx+3));y0=max(0,int(cy-ry-2));y1=min(H,int(cy+ry+3))
 if x1<=x0 or y1<=y0:return
 xx=(X[y0:y1,x0:x1]-cx)/rx; yy=(Y[y0:y1,x0:x1]-cy)/ry
 r2=xx**2+yy**2; z=np.sqrt(np.maximum(0,1-r2)); nz=z; nx=xx*ry/rx;ny=-yy
 nn=np.sqrt(nx*nx+ny*ny+nz*nz)+1e-6;nx/=nn;ny/=nn;nz/=nn
 # reflection direction for studio cards and a warm ground environment
 ex=2*nx*nz;ey=2*ny*nz;ez=2*nz*nz-1
 # rectangle softbox reflections with sharp yet softened edges
 card=np.exp(-((ex+.53)/.22)**6-((ey-.60)/.49)**6)*np.clip((ez+.8)*2,0,1)
 rim=np.exp(-((ex-.68)/.14)**2-((ey-.33)/.62)**4)
 bottom=np.maximum(-ey,0)**3
 fres=.0204+.9796*(1-np.clip(nz,0,1))**5
 # sample background using refracted screen coordinates and magnification
 mx=np.clip(cx-xx*rx*.43+nx*rx*.24,0,W-1).astype(np.float32)
 my=np.clip(ground+ry*.28-yy*ry*.62,0,H-1).astype(np.float32)
 refr=cv2.remap(im,mx,my,cv2.INTER_LINEAR).astype(np.float32)
 absorption=np.stack([.75+.16*z,.94+.04*z,1.02+.03*z],-1)
 refr=refr*absorption+np.array([5,12,17])
 env=np.stack([25+85*bottom,45+40*bottom,59+12*bottom],-1)
 rgb=refr*(1-fres[...,None])+env*fres[...,None]
 rgb+=card[...,None]*np.array([215,234,244])* (.64+.36*fres[...,None])
 rgb+=rim[...,None]*np.array([72,142,172])*(.3+.7*fres[...,None])
 # caustic at the lower interface and bright curved rim
 caustic=np.exp(-((yy-.75)/.10)**2)*np.exp(-(xx/.49)**4)*z
 rgb+=caustic[...,None]*np.array([54,124,151])
 border=np.exp(-((np.sqrt(r2)-.983)/.018)**2)*(.35+.65*np.maximum(-yy,0))
 rgb+=border[...,None]*np.array([60,105,126])
 a=np.clip((1-np.sqrt(r2))*min(rx,ry),0,1)*opacity
 patch=im[y0:y1,x0:x1].astype(np.float32)
 im[y0:y1,x0:x1]=np.clip(patch*(1-a[...,None])+rgb*a[...,None],0,255).astype(np.uint8)

def vapor(im,cx,ground,r,t,strength=1,film=False):
 # actual advection trajectories, not independent random frame flicker
 layer=np.zeros((H,W),np.uint8)
 for i in range(34):
  side=-1 if i%2 else 1; q=(t*(.55+(i%5)*.11)+i*.173)%1
  a=math.sin(math.pi*q)**.8*strength
  px=cx+side*(r*.36+q*r*1.45)+8*math.sin(i*2+q*7)
  py=ground-(3 if film else 0)-q*(90 if film else 165)+(i%4)*2+8*math.sin(q*7+i)
  cv2.circle(layer,(round(px),round(py)),round(3+q*16),min(255,round(a*(18 if film else 13))),-1,cv2.LINE_AA)
 layer=cv2.GaussianBlur(layer,(0,0),6)
 a=layer.astype(np.float32)/255
 im[:]=np.clip(im*(1-a[...,None])+np.array([179,221,235])*a[...,None],0,255).astype(np.uint8)

def arrow(d,x,y,xx,yy,color,w=2):
 d.line((x,y,xx,yy),fill=color,width=w);a=math.atan2(yy-y,xx-x)
 d.polygon([(xx,yy),(xx-9*math.cos(a-.47),yy-9*math.sin(a-.47)),(xx-9*math.cos(a+.47),yy-9*math.sin(a+.47))],fill=color)
def text(d,xy,s,size,color=WHITE,b=True,anchor='lm'):
 d.text(xy,s,font=font(size,b),fill=color,anchor=anchor,stroke_width=0)
def leader(d,xy,end,label,col=COL):
 d.line([xy,(end[0],xy[1]),end],fill=col,width=1);d.ellipse((end[0]-3,end[1]-3,end[0]+3,end[1]+3),fill=col);text(d,(xy[0],xy[1]-15),label,17,col)
# scene durations share audio clock; no claim exact temperature or film thickness
SCENES=[(0,6,'WHY DOES WATER','FLOAT ON HEAT?','A droplet can survive above a hot surface.'),(6,12,'NORMAL BOILING','DIRECT CONTACT','Heat reaches the liquid rapidly.'),(12,22,'THE VAPOR','CUSHION','Evaporation creates an insulating gas film.'),(22,30,'LESS CONTACT.','SLOWER HEAT TRANSFER.','The Leidenfrost effect')]
def frame(n):
 t=n/FPS; idx=next(i for i,s in enumerate(SCENES) if s[0]<=t<s[1]); start,end,a,b,cap=SCENES[idx]; u=t-start
 im=(CUT if idx==2 else BASE).copy()
 if idx==1:
  im=np.clip(im.astype(np.float32)*np.array([.88,1.08,1.14]),0,255).astype(np.uint8)
 if idx==0:
  # bouncing macro droplet, gradually settles to skittering
  cx=270+50*math.sin(u*1.10-.7); bounce=abs(math.sin(u*2.7))*110*math.exp(-u*.37)
  ry=119+12*math.sin(u*5.4);rx=148-8*math.sin(u*5.4);g=665+14*math.sin(u*.75)
  drop(im,cx,g-ry-bounce-5,rx,ry,g);vapor(im,cx,g,rx,t,.5)
  drop(im,465+9*math.sin(t*1.5),440-22,27,22,440,.65);drop(im,72,473-15,19,15,473,.65)
 elif idx==1:
  p=smooth(u/5.5);cx=270;g=660;rx=135*(1-.88*p);ry=55*(1-.88*p)
  drop(im,cx,g-ry,rx,ry,g);vapor(im,cx,g,max(35,rx),t,1.8)
  # discrete rising bubbles and evaporation, no realistic boiling simulation claim
  for i in range(16):
   q=(u*.8+i*.127)%1;bx=cx+math.sin(i*4.12)*rx*.8;by=g-ry*1.5-q*58
   if p<.94:cv2.circle(im,(round(bx),round(by)),max(1,round(3+4*q)),(124,175,186),1,cv2.LINE_AA)
 elif idx==2:
  # side-view magnified vapor gap: graphic exaggeration, bottom of drop above solid
  g=642;gap=35;rx=178;ry=127+3*math.sin(u*2);cy=g-gap-ry
  # vapor film in cool luminous gas tracer visualization
  mask=np.exp(-((Y-(g-gap*.49))/(gap*.40))**4)*np.exp(-((X-270)/180)**8)
  im=np.clip(im.astype(np.float32)+mask[...,None]*np.array([12,52,63]),0,255).astype(np.uint8)
  drop(im,270,cy,rx,ry,g,reflect=False);vapor(im,270,g,155,t,1.1,True)
  for i in range(65):
   q=(u*.65+i*.173)%1;side=1 if i%2 else -1;px=270+side*(q*213);py=g-gap*.5+math.sin(i*1.7+q*5)*gap*.29
   cv2.circle(im,(round(px),round(py)),1+(i%3==0),(107,208,228),-1,cv2.LINE_AA)
 else:
  g=663;cx=270+82*math.sin(u*.8);p=smooth((u-3)/5);rx=115*(1-.40*p);ry=89*(1-.40*p)
  drop(im,cx,g-ry-9-3*math.sin(u*4),rx,ry,g);vapor(im,cx,g,rx,t,.70)
  drop(im,70,485-19,25,19,485,.65);drop(im,463,481-23,30,23,481,.75)
 # editorial typography at safe fixed positions
 p=Image.fromarray(im);d=ImageDraw.Draw(p)
 text(d,(36,57),'THE SCIENCE OF HEAT',15,COL);d.line((36,79,504,79),fill=(59,83,94),width=1)
 d.line((36,79,36+468*(t/D),79),fill=COL,width=3)
 text(d,(36,133),a,39);text(d,(36,179),b,36,AMB if idx==1 else COL)
 if idx==0:
  text(d,(270,276),'THE LEIDENFROST EFFECT',17,(174,201,211),anchor='mm');leader(d,(40,758),(int(cx),int(g-1)),'LEVITATING DROP')
 elif idx==1:
  for j in range(5):
   px=160+j*55;yy=696+8*math.sin(u*5+j);arrow(d,px,yy+32,px,yy,AMB,3)
  text(d,(270,762),'HEAT INTO WATER',19,AMB,anchor='mm')
  leader(d,(42,390),(270,int(g-ry*1.6)),'VAPOR ESCAPES')
 elif idx==2:
  # arrows trace outward vapor flow in gap and heat below
  for side in (-1,1):
   for j in range(2):
    xx=270+side*(35+j*66);arrow(d,xx,g-15,xx+side*45,g-15,COL,3)
  for j in range(3):
   xx=204+j*66;arrow(d,xx,710,xx,665,AMB,3)
  leader(d,(40,337),(188,462),'LIQUID WATER')
  text(d,(270,740),'HOT SOLID',21,AMB,anchor='mm')
  text(d,(270,788),'VAPOR FILM  /  GAP EXAGGERATED',14,COL,anchor='mm')
  d.line((58,608,58,642),fill=COL,width=2);d.line((52,608,64,608),fill=COL,width=2);d.line((52,642,64,642),fill=COL,width=2)
 elif idx==3:
  text(d,(270,744),'INSULATING VAPOR',22,COL,anchor='mm')
  text(d,(270,774),'The drop still slowly evaporates.',18,(186,211,219),False,anchor='mm')
 # bottom caption wrap by length
 d.rectangle((34,827,506,828),fill=(63,90,101))
 words=cap.split();lines=['']
 for w in words:
  s=(lines[-1]+' '+w).strip()
  if d.textlength(s,font=font(23,False))>465:lines.append(w)
  else:lines[-1]=s
 for j,s in enumerate(lines):text(d,(36,856+j*27),s,23,WHITE,False)
 text(d,(36,928),'ILLUSTRATIVE ANIMATION',11,(119,151,166));text(d,(504,928),f'0{idx+1} / 04',12,COL,anchor='rm')
 return np.asarray(p)

def sound():
 rate=48000;N=D*rate;mix=np.zeros((N,2),np.float32);rng=np.random.default_rng(918);beat=.5
 def add(at,s,pan=0):
  i=round(at*rate); k=min(len(s),N-i)
  if k<=0:return
  mix[i:i+k,0]+=s[:k]*math.sqrt((1-pan)/2);mix[i:i+k,1]+=s[:k]*math.sqrt((1+pan)/2)
 def tt(d):return np.arange(round(d*rate),dtype=np.float32)/rate
 for j in range(60):
  at=j*beat; intensity=.62+.30*smooth(j/59)
  t=tt(.31);kick=np.sin(TAU*(47*t+30*(1-np.exp(-t*30))/30))*np.exp(-t*15)*np.minimum(1,t*200)*.27*intensity
  add(at,kick)
  t=tt(.09);hat=sosfilt(butter(2,[4500,10000],fs=rate,btype='bandpass',output='sos'),rng.normal(0,1,len(t)))*np.exp(-t*55)*.055
  add(at+.25,hat,(-1)**j*.32)
  chord=[43,46,50,48][(j//8)%4];f=440*2**((chord-69)/12)
  t=tt(.46);env=np.minimum(1,t*45)*np.exp(-t*6)*np.minimum(1,(.46-t)*32)
  bass=(np.sin(TAU*f*t)+.25*np.sin(TAU*f*2*t))*env*.13*intensity;add(at,bass)
  t=tt(.48);note=f*2**([12,19,24,19,15,19,26,24][j%8]/12)
  pl=(np.sin(TAU*note*t)+.22*np.sin(TAU*note*2.005*t))*np.exp(-t*7)*np.minimum(1,t*110)*.067
  add(at+.13,pl,(-1)**j*.28)
 # atmospheric boiling bed, distinct in direct-contact scene
 for at,dur,gain in [(0,6,.035),(6,6,.10),(12,10,.065),(22,8,.035)]:
  t=tt(dur);no=sosfilt(butter(2,[480,6500],fs=rate,btype='bandpass',output='sos'),rng.normal(0,1,len(t)))
  add(at,no*np.minimum(1,t*3)*np.minimum(1,(dur-t)*3)*gain,.0)
 for at,f in [(0,105),(6,85),(12,135),(22,160),(27,210)]:
  # layered impacts + glints at exact scene start frames
  t=tt(.9);s=np.sin(TAU*(f*t+28*(1-np.exp(-t*12))/12))*np.exp(-t*7)*np.minimum(1,t*100)*.3
  s+=np.sin(TAU*(f*4*t+55*t*t))*np.exp(-t*4)*np.minimum(1,t*60)*.08
  add(at,s)
  if at>0:
   i=round((at-.25)*rate);k=round(.25*rate);mix[i:i+k]*=np.linspace(1,.22,k)[:,None]
 # Accents at the lowest points of the visual rebound, snapped to frames.
 # They represent motion emphasis, not measured physical contact sounds.
 for j in range(1,6):
  at=round((j*math.pi/2.7)*FPS)/FPS
  t=tt(.22); f=180+18*j
  pulse=(np.sin(TAU*(f*t+28*t*t))+.24*np.sin(TAU*2.7*f*t))*np.exp(-t*19)*np.minimum(1,t*260)*.115*math.exp(-j*.14)
  add(at,pulse,.24*math.sin(at*1.1-.7))
 # Original stochastic boiling pops, locally shaped to the active scene.
 for j in range(40):
  at=6.1+j*.132+float(rng.uniform(0,.06)); t=tt(.08)
  bubble=np.sin(TAU*(500*t+900*t*t))*np.exp(-t*65)*np.minimum(1,t*400)*(.040+.018*(j%3))
  add(at,bubble,float(rng.uniform(-.45,.45)))
 # fade ending, limit stem, encode later
 mix*=np.minimum(1,np.arange(N)/(.03*rate))[:,None];mix*=np.minimum(1,(N-np.arange(N))/(.5*rate))[:,None]
 with wave.open(str(OUT/'score.wav'),'wb') as w:w.setparams((2,2,rate,N,'NONE','not compressed'));w.writeframes(np.int16(np.clip(mix,-.97,.97)*32767).tobytes())

def main():
 import sys
 frames=[35,180+45,360+85,690,850]; thumbs=[]
 for n in frames:thumbs.append(Image.fromarray(frame(n)).resize((270,480)))
 sheet=Image.new('RGB',(270*len(thumbs),480));
 for i,im in enumerate(thumbs):sheet.paste(im,(i*270,0))
 sheet.save(OUT/'review.jpg',quality=94)
 if '--preview' in sys.argv:return
 sound()
 cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','pipe:0','-an','-vf','scale=1080:1920:flags=lanczos','-c:v','libx264','-preset','veryfast','-crf','18','-threads','3','-pix_fmt','yuv420p',str(OUT/'silent.mp4')]
 p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 for n in range(D*FPS):
  p.stdin.write(frame(n).tobytes())
  if n%90==0:print(n,flush=True)
 p.stdin.close();assert p.wait()==0
 out=OUT/'why-water-floats-on-heat.mp4'
 subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(OUT/'silent.mp4'),'-i',str(OUT/'score.wav'),'-map','0:v','-map','1:a','-c:v','copy','-af','loudnorm=I=-14.4:TP=-1.8:LRA=9,aresample=48000,alimiter=limit=0.78:level=false:latency=true','-c:a','aac','-b:a','256k','-ac','2','-ar','48000','-movflags','+faststart','-t',str(D),str(out)],check=True)
 subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(out),'-f','null','-'],check=True)
 print('Full decode passed',flush=True)
if __name__=='__main__':main()