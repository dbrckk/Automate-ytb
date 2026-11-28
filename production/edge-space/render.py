#!/usr/bin/env python3
"""Original motion-graphics short: How High Is Space? No stock visual/audio assets.
Illustrative continuous camera, altitude data and soundtrack share one integer frame clock.
"""
import math, os, subprocess, json, wave
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
cv2.setNumThreads(1)
W,H=720,1280; FPS=30; SEC=32; N=FPS*SEC; SR=48000
OUT=Path(os.environ.get('SPACE_OUTPUT',Path(__file__).parent));OUT.mkdir(parents=True,exist_ok=True)
RNG=np.random.default_rng(42)
# altitude in km, frame, name, information. This is an illustrative ascent, not a trajectory.
STOPS=[(0,0,'SEA LEVEL','Our journey starts here.'),(.828,100,'BURJ KHALIFA','The tallest building on Earth.'),(8.849,224,'MOUNT EVEREST','The highest summit above sea level.'),(11,336,'AIRLINER','A typical cruising altitude.'),(35,456,'WEATHER BALLOON','Many weather balloons burst around here.'),(100,600,'KÁRMÁN LINE','A widely used boundary of space.'),(400,762,'SPACE STATION','The ISS orbits roughly 400 km up.')]
COL=(98,231,210); GOLD=(255,201,112); WHITE=(244,249,255); MUT=(155,179,204)
FONTROOT=Path('/usr/share/fonts/truetype/dejavu')
fontcache={}
def font(s,b=False):
 k=(s,b)
 if k not in fontcache:fontcache[k]=ImageFont.truetype(str(FONTROOT/('DejaVuSans-Bold.ttf' if b else 'DejaVuSans.ttf')),s)
 return fontcache[k]
def clamp(x):return max(0,min(1,x))
def smooth(x):x=clamp(x);return x*x*(3-2*x)
def mix(a,b,x):return a+(b-a)*x
def text(d,xy,s,sz=24,fill=WHITE,b=False,anchor='lm'):d.text(xy,s,font=font(sz,b),fill=fill,anchor=anchor,stroke_width=0)
def poly(d,p,c):d.polygon(p,fill=c)
def line(d,p,c,w=1):d.line(p,fill=c,width=w,joint='curve')
def make_icon(kind):
 im=Image.new('RGBA',(300,300));d=ImageDraw.Draw(im)
 if kind=='tower':
  # stepped taper, faceted curtain wall, individual floors and windows
  base=267; tiers=[(0,56,38),(46,43,33),(92,33,26),(137,25,22),(182,15,14),(215,7,5)]
  for i,(y,l,r) in enumerate(tiers):
   h=(tiers[i+1][0]-y if i+1<len(tiers) else 25); top=base-y-h; bot=base-y
   poly(d,[(150-l,bot),(150-l,top+6),(150,top),(150,bot)],(78,128,157,255));poly(d,[(150,top),(150+r,top+5),(150+r,bot),(150,bot)],(34,68,99,255))
   for yy in range(top+8,bot,5):
    line(d,[(150-l+2,yy),(149,yy-3)],(153,203,222,210),1);line(d,[(152,yy-3),(150+r-1,yy)],(91,154,183,230),1)
   for xx in range(150-l+5,150,9):line(d,[(xx,top+6),(xx,bot)],(31,70,102,255),1)
  line(d,[(150,32),(150,7)],(216,236,255,255),3)
  line(d,[(150,267),(150,28)],(190,227,241,245),2)
 elif kind=='mountain':
  r=np.random.default_rng(9); p=[(7,251),(28,215),(56,209),(83,160),(105,165),(128,82),(149,27),(169,90),(190,116),(205,147),(223,143),(248,207),(290,250)]
  poly(d,p,(45,76,108,255));poly(d,[(7,251),(90,177),(149,27),(143,99),(113,141),(130,161),(91,201),(109,233),(72,251)],(124,175,196,255));poly(d,[(149,27),(169,90),(190,116),(205,147),(182,136),(165,120),(145,96),(126,114),(113,141)],(219,237,240,255));poly(d,[(149,27),(145,96),(126,114),(113,141),(128,82)],(250,254,255,255))
  for _ in range(65):
   x=int(r.uniform(35,267)); y=int(r.uniform(120,247)); peak=27+abs(x-149)*1.45
   if y>peak+18:line(d,[(x,y),(x+int(r.uniform(-15,15)),y+int(r.uniform(2,15)))],(90,127,150,150),1)
  for x,y in [(100,183),(153,131),(184,157),(213,192)]:line(d,[(x,y),(x+12,y+23),(x+20,y+26)],(159,192,209,255),2)
 elif kind=='jet':
  # top-ish three-quarter perspective, fuselage/wing/tail + windows, nacelles
  poly(d,[(105,133),(74,59),(90,53),(161,118),(198,125),(182,145),(132,148)],(126,161,185,255));poly(d,[(139,147),(86,222),(100,226),(197,157),(214,145)],(90,124,153,255));poly(d,[(60,137),(28,96),(43,91),(96,130)],(145,183,201,255));poly(d,[(55,152),(29,182),(40,186),(99,154)],(82,121,147,255));d.ellipse((18,124,281,163),fill=(191,218,229,255));poly(d,[(40,143),(250,136),(279,143),(250,158),(60,161)],(92,144,177,255));line(d,[(40,139),(253,136)],(250,253,250,255),3);poly(d,[(250,128),(269,135),(250,140),(239,136)],(23,53,79,255))
  for x in range(69,234,9):d.ellipse((x,137,x+3,141),fill=(28,66,95,255))
  for x,y in [(155,108),(162,169)]:d.rounded_rectangle((x,y,x+42,y+14),6,fill=(154,193,213,255),outline=(46,76,108,255),width=2);d.ellipse((x+33,y+1,x+42,y+13),fill=(24,48,71,255))
 elif kind=='balloon':
  for i in range(50,0,-1):
   q=i/50; c=tuple(int(mix(245,v,q)) for v in (88,157,192));d.ellipse((150-74*q-12*(1-q),103-90*q-14*(1-q),150+74*q-12*(1-q),103+90*q-14*(1-q)),fill=(*c,255))
  for off in [-49,-27,0,27,49]:d.arc((150+off-25,17,150+off+25,185),75,285,fill=(180,216,226,160),width=1)
  poly(d,[(141,181),(159,181),(154,197),(146,197)],(177,207,218,255));line(d,[(150,197),(150,222)],(224,232,241,255),2);poly(d,[(150,219),(136,237),(164,237)],(234,177,103,255));line(d,[(136,237),(150,259),(164,237)],(203,221,238,255),1);d.rectangle((141,256,159,273),fill=(223,230,232,255),outline=(57,99,120,255),width=2)
 elif kind=='station':
  # ISS silhouette based on truss architecture; eight photovoltaic wings
  d.rounded_rectangle((29,137,271,151),3,fill=(192,211,217,255),outline=(69,103,123,255),width=2)
  for x in [45,100,180,235]:
   for y in [29,165]:
    d.rectangle((x-19,y,x+19,y+100),fill=(60,84,135,255),outline=(192,158,98,255),width=2)
    for xx in range(x-15,x+19,7):line(d,[(xx,y+3),(xx,y+97)],(112,151,192,255),1)
    for yy in range(y+5,y+98,8):line(d,[(x-18,yy),(x+18,yy)],(101,133,176,255),1)
    line(d,[(x,y),(x,y+100)],(211,174,113,255),2)
   line(d,[(x,126),(x,165)],(207,224,228,255),4)
  for x in range(38,263,18):line(d,[(x,138),(x+13,150),(x+17,138)],(86,117,131,255),1)
  for x,y,w,h in [(127,117,44,55),(134,88,28,44),(116,146,69,34),(142,176,20,43)]:
   d.rounded_rectangle((x,y,x+w,y+h),h//5,fill=(206,222,228,255),outline=(75,115,138,255),width=2)
   line(d,[(x+6,y+4),(x+6,y+h-4)],(248,251,250,255),2)
  d.ellipse((139,132,165,155),fill=(126,167,190,255),outline=(245,249,246,255),width=2);line(d,[(175,153),(214,187)],(219,228,230,255),3)
 return im
ICONS={1:make_icon('tower'),2:make_icon('mountain'),3:make_icon('jet'),4:make_icon('balloon'),6:make_icon('station')}
# Precompute original cloud field and star layers, no photographs.
Y,X=np.mgrid[0:H,0:W].astype(np.float32);XX=X/(W-1);YY=Y/(H-1)
rng=np.random.default_rng(31); raw=rng.random((64,36)).astype(np.float32)
noise=cv2.resize(raw,(W,H),interpolation=cv2.INTER_CUBIC)-.5
stars=np.zeros((H,W,3),np.uint8)
for i in range(500):
 x=int(rng.uniform(0,W));y=int(rng.uniform(50,H));v=int(rng.uniform(35,180));cv2.circle(stars,(x,y),1 if i%17 else 2,(v,int(v*.89),int(v*.75)),-1,cv2.LINE_AA)
clouds=[]
for i in range(13):
 small=rng.random((12,22)).astype(np.float32); n=cv2.resize(small,(360,110),interpolation=cv2.INTER_CUBIC); yy,xx=np.mgrid[-1:1:110j,-1:1:360j]; a=np.clip((n-.30)*1.8,0,1)*np.exp(-3.2*(xx*xx+yy*yy)); arr=np.zeros((110,360,4),np.uint8); arr[:,:,:3]=[164,193,219];arr[:,:,3]=(a*160).astype(np.uint8);clouds.append(Image.fromarray(arr,'RGBA'))
# Terra globe sprite with spherical lighting, continents from stylized hand-defined silhouettes
E=620; ez,ex=np.mgrid[-1:1:complex(E),-1:1:complex(E)];rr=ex*ex+ez*ez; z=np.sqrt(np.clip(1-rr,0,1)); land=Image.new('L',(E,E));ld=ImageDraw.Draw(land)
# Original shaded globe using the GSHHG low-resolution coastlines (Basemap data, LGPL).
# Embedded compressed land mask for reproducible builds; map is not satellite imagery.
import base64,zlib
mask=np.frombuffer(zlib.decompress(base64.b64decode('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')),dtype=np.uint8).reshape(E,E)/255; tex=cv2.resize(rng.random((95,95)).astype(np.float32),(E,E),interpolation=cv2.INTER_CUBIC); weather=cv2.resize(rng.random((23,38)).astype(np.float32),(E,E),interpolation=cv2.INTER_CUBIC)
shine=np.clip(.24+.76*(-ex*.37-ez*.31+z*.87),.12,1); water=np.stack([20+17*tex,75+38*tex,141+55*tex],axis=-1); ground=np.stack([67+61*tex,108+78*tex,66+39*tex],axis=-1); earth=(water*(1-mask[...,None])+ground*mask[...,None])*shine[...,None];c=np.clip((weather-.62)*2.1,0,.7)*z;earth=earth*(1-c[...,None])+np.array([198,223,241])*c[...,None]*shine[...,None];earth+=np.clip(1-z,0,1)[...,None]**5*np.array([25,76,117]);rgba=np.dstack([np.clip(earth,0,255).astype(np.uint8),(rr<=1).astype(np.uint8)*255]);EARTH=Image.fromarray(rgba,'RGBA')
# Measured altitude moves piecewise with eased interpolation in log(1+h).
def altitude(f):
 for (a,fa,*_),(b,fb,*_) in zip(STOPS,STOPS[1:]):
  if f<=fb:
   t=(f-fa)/(fb-fa); s=.15*t+.85*smooth(t);return math.expm1(mix(math.log1p(a),math.log1p(b),s))
 return 400.
def altitude_text(h):return f'{h*1000:,.0f} m' if h<1 else f'{h:,.2f} km' if h<10 else f'{h:,.1f} km' if h<20 else f'{h:,.0f} km'
def paste(im,sprite,xy,size):
 if size<=0:return
 sprite=sprite.resize((size,size),Image.Resampling.LANCZOS);im.paste(sprite,(int(xy[0]-size/2),int(xy[1]-size/2)),sprite)
def frame(f):
 t=f/FPS;h=altitude(f); stage=max(i for i,s in enumerate(STOPS) if f>=s[1]);cur=STOPS[stage];fade=smooth((f-cur[1])/15);nexti=min(stage+1,6);q=smooth((f-806)/85)
 # Sky loses its daylight as the altitude grows. Space dust and stars gradually become visible.
 night=smooth((math.log1p(h)-math.log1p(7))/(math.log1p(65)-math.log1p(7)))
 top=np.array([mix(8,5,night),mix(22,9,night),mix(45,23,night)]);bot=np.array([mix(73,13,night),mix(128,26,night),mix(162,49,night)])
 grad=(top[None,None,:]+(bot-top)[None,None,:]*YY[...,None]**2+noise[...,None]*3).astype(np.float32)
 grad+=stars.astype(np.float32)*night*.78
 # altitude-dependent atmospheric rim; continuous zoom keeps cursor in a stable focal area
 scale=400/(h+0.8)**.88;scale=max(.69,scale);cy=int(mix(860,550,smooth(f/100)));cx=360;groundY=cy+h*scale
 # horizon curvature and below-ground/earth body
 radius=max(950,6371*scale);arcY=groundY+(X-cx)**2/(2*radius);dist=arcY-Y
 rim=np.exp(-np.clip(dist,0,10000)/(17+28*(1-night)))*(dist>=0);grad+=rim[...,None]*np.array([14,57,84]);below=dist<0
 depth=np.clip(-dist/250,0,1);ter=np.stack([mix(17,5,depth),mix(56,15,depth),mix(73,23,depth)],axis=-1)+noise[...,None]*12
 grad=np.where(below[...,None],ter,grad)
 im=Image.fromarray(np.uint8(np.clip(grad,0,255)),'RGB');d=ImageDraw.Draw(im,'RGBA')
 # original parallax mountain ridges at ground: physically symbolic, not a terrain map
 if h<12 and groundY<H+220:
  for j in range(3):
   r=np.random.default_rng(190+j);xx=np.linspace(-100,850,29);yy=groundY-(12+22*j)-np.abs(np.sin(xx*.011+j*2)*r.uniform(8,35,len(xx)))*(1+1.3*j)
   p=[(int(x),int(y)) for x,y in zip(xx,yy)]+[(850,H+100),(-100,H+100)];d.polygon(p,fill=(13+8*j,33+12*j,51+13*j,200))
  d.line([(0,int(groundY)),(W,int(groundY))],fill=(144,213,228,180),width=2)
 if h<60:
  for i in range(4):
   zc=[1.5,3.8,7.8,11.8][i];y=cy+(h-zc)*scale+30*math.sin(t*.3+i);x=((i*233+40+t*(9+i*2))%900)-110
   if -120<y<H+60:
    cl=clouds[i].copy();im.paste(cl,(int(x)-180,int(y)-55),cl)
 d=ImageDraw.Draw(im,'RGBA')
 # Gold trail and calibrated height marks. Actual landmark position follows current camera scale.
 ybottom=int(min(H-123,max(cy+16,groundY)));edge=cy+4
 if ybottom>edge:
  for w,al in [(43,10),(28,17),(17,26),(9,64)]:d.rounded_rectangle((cx-w/2,edge,cx+w/2,ybottom),radius=w/2,fill=(255,179,73,al))
  d.line([(cx,edge),(cx,ybottom)],fill=(255,202,122,240),width=6);d.line([(cx,edge),(cx,ybottom)],fill=(255,249,224,255),width=2)
 # measured ticks close to focal region
 step=10**math.floor(math.log10(max(.02,h*.21)));
 while scale*step<54:step*=2
 first=max(0,math.floor((h-(H-cy)/scale)/step)*step)
 for i in range(90):
  v=first+i*step;y=cy+(h-v)*scale
  if y<260:break
  if y>H-164:continue
  d.line([(cx+12,y),(cx+23,y)],fill=(117,200,212,105),width=1)
  if i%2==0 and abs(y-cy)>38:text(d,(cx+32,y),altitude_text(v),13,(140,177,194,170))
 # Icons appear at their real reference heights, with a large active explanatory inset.
 for i,(v,ff,name,desc) in enumerate(STOPS[1:],1):
  y=cy+(h-v)*scale
  if not 290<y<1000:continue
  if abs(f-ff)>170:continue
  side=-1 if i%2 else 1; act=math.exp(-abs(f-ff)/53); # marker-line clearly tied to altitude
  x=cx+side*120
  d.line([(cx+side*7,y),(x,y)],fill=(97,225,209,int(100+145*act)),width=2)
  d.ellipse((cx-5,y-5,cx+5,y+5),fill=COL)
  if i!=stage and i in ICONS and abs(y-cy)>45:
   paste(im,ICONS[i],(x,y-39),int(70+32*act));d=ImageDraw.Draw(im,'RGBA');text(d,(x,y+18),altitude_text(v),15,COL,True,'mt')
 # focused altitude probe; synchronized expanding ring at milestone
 d.ellipse((cx-18,cy-18,cx+18,cy+18),outline=(255,207,116,180),width=2);d.ellipse((cx-7,cy-7,cx+7,cy+7),fill=(255,244,197,255));
 age=(f-cur[1])/FPS
 if age<.65:
  rad=18+age*130;d.ellipse((cx-rad,cy-rad,cx+rad,cy+rad),outline=(255,206,107,int(200*(1-age/.65))),width=2)
 # active illustration: visual object beside height marker with label; no unrelated scenery
 my=cy+(h-cur[0])*scale
 if stage in ICONS and my<880:
  side=-1 if stage%2 else 1;ix=cx+side*175;iy=my-103+5*math.sin(t*1.6);sz=int(238*(.85+.15*fade));paste(im,ICONS[stage],(ix,iy),sz);d=ImageDraw.Draw(im,'RGBA');d.line([(ix,my-6),(ix,my+2),(cx+side*19,my+2)],fill=(COL[0],COL[1],COL[2],200),width=2);text(d,(ix,my+24),cur[2],17,WHITE,True,'mt');text(d,(ix,my+48),altitude_text(cur[0]),23,COL,True,'mt')
 elif stage==5 and my<920:
  d.line([(38,my),(W-38,my)],fill=(106,232,214,220),width=2)
  for x in range(45,W-45,24):d.line([(x,my-6),(x,my+6)],fill=(106,232,214,150),width=1)
  text(d,(cx,my-42),'100 km',48,COL,True,'ms');text(d,(cx,my+60),'KÁRMÁN LINE',23,WHITE,True,'mt')
 # upper and lower overlay, intentional phone safe area
 d.rectangle((0,0,W,226),fill=(5,12,25,180));text(d,(360,77),'HOW HIGH IS SPACE?',37,WHITE,True,'mm');text(d,(360,145),altitude_text(h),48,GOLD,True,'mm')
 # progress represents logarithmic height, not elapsed time
 x0,x1=68,652; py=209;d.rounded_rectangle((x0,py-3,x1,py+3),3,fill=(57,82,102,255));p=math.log1p(h)/math.log1p(400);d.rounded_rectangle((x0,py-3,x0+(x1-x0)*p,py+3),3,fill=COL)
 for val,_,_,_ in STOPS:
  x=x0+(x1-x0)*math.log1p(val)/math.log1p(400);d.ellipse((x-3,py-3,x+3,py+3),fill=COL if val<=h else (115,138,155))
 d.ellipse((x0+p*(x1-x0)-6,py-6,x0+p*(x1-x0)+6,py+6),fill=WHITE)
 # current altitude information plus change in atmosphere: clear wording, not decorative data
 d.rounded_rectangle((44,956,676,1138),22,fill=(5,16,31,222),outline=(88,155,177,115),width=1)
 text(d,(70,988),f'{stage+1:02d} / 07',17,COL,True);text(d,(70,1024),cur[2],27,WHITE,True)
 words=cur[3].split();ln='';lines=[]
 for word in words:
  if len(ln+' '+word)>43:lines.append(ln);ln=word
  else:ln=(ln+' '+word).strip()
 if ln:lines.append(ln)
 for j,l in enumerate(lines):text(d,(70,1065+j*29),l,22,MUT)
 text(d,(360,1180),'Altitude above sea level • Illustrative artwork',15,(147,171,193),False,'mm')
 # final full-globe reveal; circles accurately represent 100 and 400 km relative to Earth radius
 if q>0:
  bg=Image.fromarray(np.uint8(np.clip(np.array([5,12,28])[None,None,:]+stars*.85+noise[...,None]*3,0,255)),'RGB');g=ImageDraw.Draw(bg,'RGBA');r=241;gx,gy=360,640;R100=r*(1+100/6371);R400=r*(1+400/6371)
  for rad,al in [(r+26,15),(r+17,24),(r+9,48)]:g.ellipse((gx-rad,gy-rad,gx+rad,gy+rad),outline=(69,180,230,al),width=6)
  paste(bg,EARTH,(gx,gy),r*2);g=ImageDraw.Draw(bg,'RGBA')
  for rad,color in [(R400,(255,196,102,230)),(R100,(98,231,210,220))]:g.ellipse((gx-rad,gy-rad,gx+rad,gy+rad),outline=color,width=2)
  for rad,color,lab,yy in [(R100,COL,'100 km • SPACE BOUNDARY',292),(R400,GOLD,'400 km • ISS ORBIT',347)]:
   ang=-.82 if rad==R400 else -2.35;px=gx+rad*math.cos(ang);py=gy+rad*math.sin(ang);x2=620 if rad==R400 else 100
   g.line([(px,py),(x2,yy+22)],fill=color,width=2);g.ellipse((px-4,py-4,px+4,py+4),fill=color);text(g,(360,yy),lab,22,color,True,'mm')
  th=-.84+(f-806)*.008;px=gx+R400*math.cos(th);py=gy+R400*math.sin(th);paste(bg,ICONS[6],(px,py),65);g=ImageDraw.Draw(bg,'RGBA')
  text(g,(360,89),'SPACE IS CLOSER',40,WHITE,True,'mm');text(g,(360,141),'THAN YOU THINK.',40,WHITE,True,'mm')
  g.rounded_rectangle((44,963,676,1151),22,fill=(12,28,46,255),outline=(76,138,161,180),width=1);text(g,(360,1004),'100 km is only 1.6%',33,COL,True,'mm');text(g,(360,1047),"of Earth's radius.",28,WHITE,True,'mm');text(g,(360,1094),'The atmosphere gradually fades;',21,MUT,False,'mm');text(g,(360,1125),'it has no sharp outer edge.',21,MUT,False,'mm');text(g,(360,1180),'Orbit distances to scale • spacecraft enlarged',15,MUT,False,'mm')
  im=Image.blend(im,bg,q)
 return np.asarray(im)
# Original electro-cinematic score. Timing is sample-locked to visual events, no pre-existing music.
def sound():
 n=SEC*SR;a=np.zeros((n,2),np.float32);rng=np.random.default_rng(108)
 def add(sig,start,gain=1,pan=0):
  j=int(round(start*SR)); k=max(0,j);ss=sig[k-j:k-j+max(0,min(n-j,len(sig)))];ss=ss[:n-k];a[k:k+len(ss),0]+=ss*gain*math.sqrt((1-pan)/2);a[k:k+len(ss),1]+=ss*gain*math.sqrt((1+pan)/2)
 def ts(d):return np.arange(int(d*SR),dtype=np.float32)/SR
 def hz(note):return 440*2**((note-69)/12)
 def kick():
  t=ts(.37);return np.sin(2*np.pi*(44*t+60*.023*(1-np.exp(-t/.023))))*np.exp(-t*14)*np.minimum(1,t/.002)
 def pluck(note,d=.32):
  t=ts(d);ph=2*np.pi*hz(note)*t;return (np.sin(ph+.55*np.sin(ph*2.002)*np.exp(-t*9))+.26*np.sin(ph*2)+.09*np.sin(ph*3))*np.minimum(1,t/.009)*np.exp(-t*7)*np.minimum(1,(d-t)/.025)
 def snare():
  t=ts(.22);white=rng.normal(0,1,len(t));white=np.diff(white,prepend=0);return (.18*white+.45*np.sin(2*np.pi*(150*t+25*.014*(1-np.exp(-t/.014)))))*np.exp(-t*19)*np.minimum(t/.003,1)
 tempo=120;beat=60/tempo
 chords=[[45,52,57,60,64],[41,48,53,57,60],[48,55,60,64,67],[43,50,55,59,62]]
 for bar in range(16):
  base=bar*2;notes=chords[bar%4];t=ts(2.4);env=np.minimum(t/.2,1)*np.minimum((2.4-t)/.35,1)
  for j,note in enumerate(notes[1:]):
   f=hz(note);s=(np.sin(2*np.pi*f*t+.22*np.sin(2*np.pi*.26*t+j))+.3*np.sin(2*np.pi*f*1.003*t))*env;add(s,base,.024,(-1)**j*.48)
  for i in range(4):
   tm=base+i*beat; intensity=.68+.32*clamp(tm/24);add(kick(),tm,.29*intensity);add(pluck(notes[0]-12,.45),tm,.18*intensity)
   if i in (1,3):add(snare(),tm,.14*intensity,(-1)**i*.12)
  for i in range(8):
   tm=base+i*.25;t0=ts(.09);s=np.diff(rng.normal(0,1,len(t0)),prepend=0)*np.exp(-t0*65)*np.minimum(t0/.002,1);add(s,tm+.015,.035 if i%2 else .022,(-1)**i*.55)
   note=notes[1+(i*3+bar)%4]+12*(i in [3,7]);add(pluck(note),tm+.045,.082 if i%2 else .058,(-1)**i*.4)
   add(pluck(note),tm+.295,.018,(-1)**(i+1)*.5)
 # music ducks at visual actions, then original tailored effects added
 time=np.arange(n)/SR; duck=np.ones(n)
 for _,f,*_ in STOPS[1:]+[(0,806,'reveal','')]:duck*=1-.45*np.exp(-((time-f/FPS)/.26)**2)
 # Energy arc, a short anticipatory break at the space boundary, and a final lift.
 energy=np.interp(time,[0,3.3,7.5,11.2,15.2,19.5,20,20.5,25.4,26.5,26.86,27.7,30.5,32],[.55,.70,.90,1.05,1.02,.92,.35,1.0,1.16,.60,.34,1.14,1.00,.68]);a[:]*=(duck*energy)[:,None]
 for i,(_,f,*_) in enumerate(STOPS[1:]+[(0,806,'reveal','')],1):
  tm=f/FPS;u=ts(.65);s=np.sin(2*np.pi*(150*u+700*u*u/2))*np.sin(np.pi*u/.65)**2;add(s,tm-.65,.10,(-1)**i*.4)
  u=ts(.8);imp=np.sin(2*np.pi*(42*u+85*.05*(1-np.exp(-u/.05))))*np.exp(-u*8)*np.minimum(u/.002,1);add(imp,tm,.48)
  u=ts(.65);r=rng.normal(0,1,len(u));r=np.convolve(r,np.ones(10)/10,mode='same');add(r*np.exp(-u*8)*np.minimum(u/.003,1),tm,.40,(-1)**i*.35)
  # unique bright tone associated with this landmark
  for j,note in enumerate([69+i,76+i,81+i]):add(pluck(note,.52),tm+j*.046,.16/(1+j*.35),(-1)**j*.45)
 # continuous ascent motor texture (abstract sound design, not actual sound in vacuum)
 u=time.astype(np.float32);phase=2*np.pi*(31*u+1.3*u*u/2);eng=(np.sin(phase)+.36*np.sin(2*phase))*np.maximum(0,np.sin(np.pi*np.clip(u/27,0,1)))**.5;a+=eng[:,None]*.028
 a*=np.minimum(time/.08,1)[:,None]*np.minimum((SEC-time)/.6,1)[:,None];a=np.tanh(a*2.7)*.80
 wav=OUT/'score.wav'
 with wave.open(str(wav),'wb') as w:w.setparams((2,2,SR,n,'NONE','not compressed'));w.writeframes((a*32767).astype('<i2').tobytes())
 return wav

def main():
 if '--preview' in os.sys.argv:
  imgs=[Image.fromarray(frame(f)).resize((216,384)) for f in [0,100,224,336,456,600,762,936]];im=Image.new('RGB',(216*4,384*2));[im.paste(x,((i%4)*216,(i//4)*384)) for i,x in enumerate(imgs)];im.save(OUT/'contact.jpg');return
 wav=sound();silent=OUT/'silent.mp4'
 cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-vf','scale=1080:1920:flags=lanczos','-an','-c:v','libx264','-preset','veryfast','-threads','3','-crf','18','-pix_fmt','yuv420p',str(silent)]
 p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 for f in range(N):
  p.stdin.write(frame(f).tobytes())
  if f%120==0:print('frame',f,flush=True)
 p.stdin.close();assert p.wait()==0
 output=OUT/'how-high-is-space.mp4'
 subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(silent),'-i',str(wav),'-c:v','copy','-af','loudnorm=I=-14:TP=-2.0:LRA=7,aresample=48000','-c:a','aac','-b:a','256k','-map_metadata','-1','-movflags','+faststart',str(output)],check=True)
 subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(output),'-f','null','-'],check=True)
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(output)]));v=next(s for s in probe['streams'] if s['codec_type']=='video');assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))==(1080,1920,'30/1',N)
 qa={'duration':float(probe['format']['duration']),'width':1080,'height':1920,'fps':FPS,'events':[{'label':s[2],'frame':s[1],'sample':s[1]*1600} for s in STOPS[1:]]+[{'label':'Earth reveal','frame':806,'sample':806*1600}]};(OUT/'qa.json').write_text(json.dumps(qa,indent=2));silent.unlink();print('Verified',output,flush=True)
if __name__=='__main__':main()