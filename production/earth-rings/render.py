import os, math, wave, subprocess, json, glob
from pathlib import Path
import numpy as np, cv2
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter
from scipy.signal import butter,sosfilt
W,H=600,1066; FPS=30; DUR=32; SR=48000
OUT=Path(os.environ.get('RINGS_OUT',Path(__file__).parent));OUT.mkdir(parents=True,exist_ok=True)
cv2.setNumThreads(1)
rng=np.random.default_rng(42)
y,x=np.mgrid[0:H,0:W].astype(np.float32); X=(x-W/2)/(H/2); Y=(H/2-y)/(H/2)
RMIN,RMAX=1.30,2.8
SUN=np.array([-.65,.48,.59],np.float32);SUN/=np.linalg.norm(SUN)

def norm(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-8)
def noise(h,w,scales,seed):
 r=np.random.default_rng(seed);v=np.zeros((h,w),np.float32);total=0
 for gh,gw,amp in scales:
  v+=cv2.resize(r.random((gh,gw),dtype=np.float32),(w,h),interpolation=cv2.INTER_CUBIC)*amp;total+=amp
 return v/total

def texture():
 import geopandas as gpd
 p=os.environ.get('EARTH_SHAPEFILE') or glob.glob('/opt/pyvenv/lib/python*/site-packages/pyogrio/tests/fixtures/naturalearth_lowres/*.shp')[0]
 data=gpd.read_file(p);tw,th=3072,1536;mask=np.zeros((th,tw),np.uint8)
 for geom in data.geometry:
  for poly in (geom.geoms if geom.geom_type=='MultiPolygon' else [geom]):
   def coords(ring):
    z=np.asarray(ring.coords);return np.round(np.c_[(z[:,0]+180)/360*(tw-1),(90-z[:,1])/180*(th-1)]).astype(np.int32)
   cv2.fillPoly(mask,[coords(poly.exterior)],255)
   for hole in poly.interiors:cv2.fillPoly(mask,[coords(hole)],0)
 yy,xx=np.mgrid[0:th,0:tw].astype(np.float32);lat=90-yy/th*180;lon=xx/tw*360-180
 n=noise(th,tw,[(12,24,.34),(40,80,.3),(100,200,.22),(320,640,.14)],21);fine=noise(th,tw,[(120,240,.3),(450,900,.4),(768,1536,.3)],33)
 dist=cv2.distanceTransform(255-mask,cv2.DIST_L2,3);coast=np.exp(-dist/10)
 ocean=np.stack([12+9*n+12*coast,34+27*n+65*coast,66+39*n+63*coast],-1)
 desert=np.clip(np.exp(-((lat-24)/18)**2)*(.72+0.4*n),0,1)*np.clip(.6+.65*np.cos(np.deg2rad(lon-30)),.05,1)
 green=np.stack([35+75*n,65+75*n,38+40*n],-1);sand=np.stack([135+90*n,96+79*n,60+62*n],-1)
 land=green*(1-desert[...,None])+sand*desert[...,None]
 snow=np.clip((np.abs(lat)-62+12*(n-.5))/22,0,1);land=land*(1-snow[...,None])+np.array([220,232,237])*snow[...,None]
 land*= (.73+.46*fine[...,None]);m=cv2.GaussianBlur(mask.astype(np.float32)/255,(3,3),.55)[...,None]
 rgb=ocean*(1-m)+land*m
 cloud=noise(th,tw,[(12,25,.5),(35,90,.25),(110,210,.16),(350,700,.09)],93)
 # Bend cloud field into long weather systems.
 shift=(46*np.sin(np.deg2rad(lat*5))+22*np.sin(np.deg2rad(lon*2+lat*4))).astype(np.float32)
 cloud=cv2.remap(cloud,(xx+shift)%tw,yy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP)
 clouds=np.clip((cloud-.48)*4,0,.92)**1.4;clouds*=.72+.28*np.cos(np.deg2rad(lat*2))**2
 return np.uint8(np.clip(rgb,0,255)),np.float32(clouds)
TEX,CLOUD=texture();TH,TW=CLOUD.shape
rr=np.linspace(RMIN,RMAX,4096);rnoise=noise(1,4096,[(1,12,.3),(1,70,.3),(1,300,.24),(1,1400,.16)],93).ravel()
profile=np.clip(.30+.68*rnoise+.095*np.sin(rr*105)+.028*np.sin(rr*317),.07,.95)
for center,width in [(1.48,.014),(1.72,.026),(2.09,.018),(2.42,.045),(2.65,.011)]:profile*=1-.88*np.exp(-((rr-center)/width)**2)
profile*=np.clip((rr-RMIN)/.035,0,1)*np.clip((RMAX-rr)/.045,0,1)
RING_PROFILE=profile.astype(np.float32)

# Screen-space stars: very fine, fixed celestial texture, not large glowing dots.
star=np.zeros((H,W,3),np.float32)
for i in range(1600):
 a=int(rng.integers(0,W));b=int(rng.integers(0,H));v=float(rng.uniform(12,65)**1.0);c=np.array([.78,.87,1.]) if i%4 else np.array([1.,.88,.68]);star[b,a]=v*c
 if i%95==0:cv2.circle(star,(a,b),1,tuple(float(v*k*.7) for k in c),-1,cv2.LINE_AA)
star+=cv2.GaussianBlur(star,(5,5),.8)*.55
space_noise=noise(H,W,[(4,4,.65),(12,12,.3),(40,40,.05)],23)
space=np.stack([3+space_noise*6,5+space_noise*9,13+space_noise*20],-1)+star

def basis(cam,target):
 f=norm(target-cam);r=norm(np.cross(f,np.array([0,1,0],np.float32)));u=norm(np.cross(r,f));return f,r,u

def shadow(px,py,pz):
 proj=px*SUN[0]+py*SUN[1]+pz*SUN[2];s=px*px+py*py+pz*pz-proj*proj
 return np.where(proj<0,np.clip((s-.95)/.10,0,1),1.)

def ring_col(rad,px,py,pz,view):
 ind=np.clip((rad-RMIN)/(RMAX-RMIN)*4095,0,4095).astype(np.int32);pr=RING_PROFILE[ind]
 sh=shadow(px,py,pz);phase=.9+.1*np.sin(np.arctan2(pz,px)*13+rad*22)
 brightness=(.18+.82*sh)*phase
 rgb=np.stack([222*brightness+14,196*brightness+9,160*brightness+14],-1)
 alpha=np.clip(pr*(.76+.40*(1-view)),0,.94)
 return rgb,alpha

def orbit(t,final=False):
 # One physically consistent world: sphere and thin equatorial ring plane, depth tested per ray.
 a=math.radians(26+10*math.sin(t*.30));az=math.radians(12+t*2.7)
 dist=(6.15-0.55*math.sin(min(t,6)/6*math.pi/2)) if not final else 6.3+0.3*math.sin(t*.25)
 cam=np.array([dist*math.cos(a)*math.sin(az),dist*math.sin(a),dist*math.cos(a)*math.cos(az)],np.float32)
 f,r,u=basis(cam,np.zeros(3,np.float32));roll=math.radians(-24+8*math.sin(t*.22));r,u=r*math.cos(roll)+u*math.sin(roll),u*math.cos(roll)-r*math.sin(roll)
 fov=math.tan(math.radians(42 if not final else 43));d=norm(f+X[...,None]*fov*r+Y[...,None]*fov*u)
 b=np.sum(d*cam,axis=-1);disc=b*b-(dist*dist-1);hit=disc>=0;sp=-b-np.sqrt(np.maximum(disc,0))
 im=space.copy();# ring plane intersection
 rt=-cam[1]/np.where(np.abs(d[:,:,1])<1e-7,1e-7,d[:,:,1]);rp=cam+rt[...,None]*d;rad=np.hypot(rp[:,:,0],rp[:,:,2]);ring=(rt>0)&(rad>=RMIN)&(rad<=RMAX)
 rc,ra=ring_col(rad,rp[:,:,0],rp[:,:,1],rp[:,:,2],abs(d[:,:,1]));back=ring&(~hit|(rt>sp));im[back]=im[back]*(1-ra[back,None])+rc[back]*ra[back,None]
 # atmosphere external limb, aligned to physical impact parameter
 limb=np.sqrt(np.maximum(dist*dist-b*b,0));halo=np.exp(-np.maximum(limb-1,0)/.045)*((limb>1)&(limb<1.22));im+=halo[...,None]*np.array([11,67,136])*0.75
 if hit.any():
  p=cam+sp[hit,None]*d[hit];nx,ny,nz=p.T;lon=np.arctan2(nx,nz)+.5+t*.048;lat=np.arcsin(np.clip(ny,-1,1));tx=((lon/(2*np.pi)+.5)%1*(TW-1)).astype(np.int32);ty=np.clip(((.5-lat/np.pi)*(TH-1)).astype(np.int32),0,TH-1)
  color=TEX[ty,tx].astype(np.float32);cl=CLOUD[ty,(tx+int(t*4))%TW];color=color*(1-cl[:,None])+np.array([226,235,244])*cl[:,None]
  lam=np.maximum(p@SUN,0);lighting=.11+.93*lam**.62
  # Cast shadow from the disk onto the planet.
  st=-ny/SUN[1];qx=nx+st*SUN[0];qz=nz+st*SUN[2];sr=np.hypot(qx,qz);ix=np.clip(((sr-RMIN)/(RMAX-RMIN)*4095).astype(np.int32),0,4095);salpha=np.where((st>0)&(sr>=RMIN)&(sr<=RMAX),RING_PROFILE[ix]*.67,0)
  color*= (lighting*(1-salpha))[:,None];mu=np.clip(-np.sum(p*d[hit],axis=1),0,1);atm=(1-mu)**3*(.25+.75*lam)
  color=color*(1-atm[:,None]*.42)+atm[:,None]*np.array([30,111,200]);im[hit]=color
 front=ring&hit&(rt<=sp);im[front]=im[front]*(1-ra[front,None])+rc[front]*ra[front,None]
 return np.uint8(np.clip(im,0,255))

# Terrain with coherent silhouettes and fine atmospheric perspective.
def terrain(seed,base,amp):
 r=np.random.default_rng(seed);curve=np.zeros(W,np.float32)
 for count,a in [(6,.50),(16,.24),(48,.14),(140,.08),(350,.04)]:
  curve+=cv2.resize(r.random((1,count),dtype=np.float32),(W,1),interpolation=cv2.INTER_CUBIC).ravel()*a
 return base-amp*(curve-.28)

LAND_CLOUDS={i:noise(H,W,[(28,5,.55),(65,16,.30),(150,45,.15)],i+8) for i in [0,30,75]}
GROUND_DETAIL=noise(H,W,[(16,12,.5),(60,75,.3),(340,200,.2)],47)

def landscape(lat,phase):
 # World radial geometry as seen from surface. 0.2° rather than exactly 0 for an edge-on thin disk.
 latitude=math.radians(lat);pos=np.array([0,math.sin(latitude),math.cos(latitude)],np.float32);east=np.array([1,0,0],np.float32);south=np.array([0,-math.cos(latitude),math.sin(latitude)],np.float32)
 heading=math.radians(74 if lat<1 else 0);forward=south*math.cos(heading)+east*math.sin(heading);right=norm(np.cross(forward,pos))
 elev=math.radians(24+2*math.sin(phase*.6));f=forward*math.cos(elev)+pos*math.sin(elev);u=pos*math.cos(elev)-forward*math.sin(elev)
 d=norm(f+X[...,None]*1.18*right+Y[...,None]*1.18*u);alt=d@pos;sk=np.clip(alt,0,1)
 # sky from deep blue zenith to warm horizon; subdued stars at high altitude.
 h=np.exp(-np.maximum(alt,0)*5.5);top=np.array([8,20,45.]);bottom=np.array([153,117,105.]) if lat<60 else np.array([92,133,156.]);im=top+ h[...,None]*(bottom-top)
 cloud=LAND_CLOUDS[int(lat)];cloud=np.roll(cloud,int(phase*5),axis=1);cloud=np.clip((cloud-.54)*3,0,1)*np.exp(-((alt-.13)/.19)**2)*.24
 im=im*(1-cloud[...,None])+np.array([182,140,130])*cloud[...,None];im+=star*.45*(sk[...,None]**1.5)
 rt=-pos[1]/np.where(np.abs(d[:,:,1])<1e-7,1e-7,d[:,:,1]);rp=pos+rt[...,None]*d;rad=np.hypot(rp[:,:,0],rp[:,:,2]);ring=(rt>0)&(rad>=RMIN)&(rad<=RMAX)&(alt>0)
 rc,ra=ring_col(rad,rp[:,:,0],rp[:,:,1],rp[:,:,2],abs(d[:,:,1]));ra*=.64+.30*np.clip(alt,0,1);rc=rc*.90+np.array([25,19,17]);im[ring]=im[ring]*(1-ra[ring,None])+rc[ring]*ra[ring,None]
 if lat<1:
  # Approximate finite thickness at the equator: an edge-on ring spans a great-circle arc.
  thin=np.exp(-(d[:,:,1]/.0023)**2)*(alt>0);im+=thin[...,None]*np.array([166,144,115])
 # horizon follows camera elevation. layer slopes and ridgelines (no photographic background)
 horizon=int(H*.5+math.tan(elev)/1.18*H*.5);pan=int(phase*5)
 palette=([(6,52,[69,76,89]),(36,74,[46,59,76]),(72,92,[28,44,58]),(115,72,[16,28,40]),(157,50,[8,17,25])] if lat<1 else [(0,107,[95,110,135]),(28,125,[62,80,108]),(68,138,[39,57,79]),(114,112,[22,39,55]),(158,90,[10,26,38])] if lat<60 else [(0,160,[132,156,177]),(29,150,[103,131,156]),(76,120,[73,106,135]),(125,68,[48,75,99]),(170,44,[32,51,70])])
 for j,(offset,amp,col) in enumerate(palette):
  z=np.roll(terrain(400+int(lat)*3+j,horizon+offset,amp),pan*(j+1)//2);depth=y-z[None,:];m=depth>0
  shade=(GROUND_DETAIL-.5)*27+np.exp(-np.maximum(depth,0)/38)*9
  if lat>60:shade+=17*np.exp(-np.maximum(depth,0)/50)
  im[m]=np.array(col)+shade[m,None]
 im=np.uint8(np.clip(im,0,255))
 if lat<1:
  # Low urban silhouette and lit windows: a distinct equatorial viewpoint.
  rg=np.random.default_rng(16);base=horizon+95
  for i in range(35):
   bx=int(i*19-pan*.9);bw=int(rg.integers(10,25));bh=int(rg.integers(8,43));by=base-bh
   cv2.rectangle(im,(bx,by),(bx+bw,base),(13,22,32),-1)
   for wx in range(bx+4,bx+bw-2,5):
    for wy in range(by+5,base-3,6):
     if rg.random()<.30:cv2.rectangle(im,(wx,wy),(wx+1,wy+2),(151,127,81),-1)
 elif lat<60:
  # Dark conifers integrated into the nearer mountain ridge.
  rg=np.random.default_rng(84);base=horizon+117
  for i in range(32):
   bx=int(i*21-pan*1.6);bh=int(rg.integers(16,54));by=base+int(rg.integers(-19,13))
   cv2.line(im,(bx,by-bh),(bx,by+9),(9,20,29),2)
   for k in range(4):
    cy=by-bh+int((k+1)*bh/4);w=int(3+k*2+bh*.08);cv2.fillConvexPoly(im,np.array([[bx,cy-int(bh*.44)],[bx-w,cy],[bx+w,cy]],np.int32),(9,20,29))
 return im

FONTROOT='/usr/share/fonts/truetype/lato';fonts={}
def font(size,bold=True):
 key=(size,bold)
 if key not in fonts:fonts[key]=ImageFont.truetype(f'{FONTROOT}/Lato-{ "Heavy" if bold else "Medium"}.ttf',size)
 return fonts[key]
GOLD=(248,205,149);WHITE=(241,245,251);MUTED=(177,194,214)
def text(dr,xy,s,size,color=WHITE,bold=True,anchor='lm'):
 dr.text(xy,s,font=font(size,bold),fill=color,anchor=anchor,stroke_width=0)
def overlay(im,t,stage):
 # Restrained typography at top and bottom; scene remains the main visual.
 a=im.astype(np.float32);top=np.clip((230-y)/230,0,1)*.70;bottom=np.clip((y-790)/276,0,1)*.9;a*= (1-top[...,None])*(1-bottom[...,None]);p=Image.fromarray(np.uint8(a));d=ImageDraw.Draw(p)
 text(d,(35,57),'A  WORLD  REIMAGINED',17,GOLD,True);d.line((35,83,565,83),fill=(110,100,95),width=1)
 if stage==0:
  text(d,(35,132),'WHAT IF EARTH',49);text(d,(35,190),'HAD RINGS?',57,GOLD)
  text(d,(35,870),'A giant disk of orbiting rock.',29);text(d,(35,912),'But your view depends on latitude.',23,MUTED,False)
 elif stage==1:
  text(d,(35,129),'THE EQUATOR',45);text(d,(35,186),'0° LATITUDE',31,GOLD)
  text(d,(35,864),'Edge-on.',45,GOLD);text(d,(35,917),'A thin line across the sky.',26,WHITE,False)
 elif stage==2:
  text(d,(35,129),'MID-LATITUDES',44);text(d,(35,186),'30° NORTH',31,GOLD)
  text(d,(35,864),'A luminous arch.',43,GOLD);text(d,(35,917),'The ring plane opens into view.',26,WHITE,False)
 elif stage==3:
  text(d,(35,129),'NEAR THE POLE',43);text(d,(35,186),'75° NORTH',31,GOLD)
  text(d,(35,864),'No rings in sight.',42,GOLD);text(d,(35,917),'Earth hides them below the horizon.',25,WHITE,False)
 else:
  text(d,(35,130),'ONE PLANET.',48);text(d,(35,188),'THREE SKIES.',48,GOLD)
  text(d,(35,866),'Same rings. Different horizons.',29);text(d,(35,911),'Which sky would you choose?',25,GOLD,False)
 d.line((35,988,565,988),fill=(80,89,101),width=2);d.line((35,988,35+530*t/DUR,988),fill=GOLD,width=3)
 text(d,(35,1010),'HYPOTHETICAL  •  ROCKY RING MODEL',13,MUTED,False,anchor='lt')
 return np.asarray(p)

CUTS=[0,6.4,12.0,19.2,24.8,32]
def frame(t):
 stage=min(4,int(np.searchsorted(CUTS,t,side='right')-1));local=t-CUTS[stage]
 if stage==0:im=orbit(t)
 elif stage==4:im=orbit(t-24.8,True)
 else:im=landscape([.2,30,75][stage-1],local)
 # fast cinematic flash at cut, synchronized to impact
 if stage and local<.14:im=np.uint8(np.clip(im.astype(np.float32)+35*(1-local/.14)**2,0,255))
 return overlay(im,t,stage)

def score():
 n=SR*DUR;out=np.zeros((n,2),np.float32);rg=np.random.default_rng(72);beat=.5
 def add(at,v,amp=1,pan=0):
  i=int(at*SR);j=min(n,i+len(v));v=v[:max(0,j-i)]
  if j>i:out[i:j,0]+=v*amp*math.sqrt((1-pan)/2);out[i:j,1]+=v*amp*math.sqrt((1+pan)/2)
 def tone(freq,secs,kind=0):
  t=np.arange(int(secs*SR))/SR;e=np.minimum(t/.014,1)*np.exp(-t*(4 if kind==0 else 1.5));return (np.sin(2*np.pi*freq*t)+.18*np.sin(2*np.pi*freq*2*t)+.1*np.sin(2*np.pi*freq*3.003*t))*e
 chords=[[48,55,60,63],[44,51,56,60],[51,58,63,67],[46,53,58,62]]
 hz=lambda m:440*2**((m-69)/12)
 for bar in range(16):
  at=bar*2;ch=chords[bar%4];t=np.arange(SR*2)/SR;env=np.sin(np.pi*t/2)**.7
  for k,m in enumerate(ch):
   f=hz(m);v=(np.sin(2*np.pi*f*t+.22*np.sin(2*np.pi*.7*t))+np.sin(2*np.pi*f*1.003*t))*.5*env
   add(at,v,.033+bar*.001,(-1)**k*.46)
  for k in range(8):
   tt=at+k*.25;m=ch[(k*3+bar)%4]+12+(12 if k%4==3 else 0);add(tt,tone(hz(m),.42),.038+(.02 if bar>6 else 0),(-1)**k*.42)
 for k in range(64):
  at=k*beat;t=np.arange(int(.3*SR))/SR;v=np.sin(2*np.pi*(44*t+60*.027*(1-np.exp(-t/.027))))*np.exp(-t*15);add(at,v,.25 if k>10 else .17)
  if k%2:
   t=np.arange(int(.21*SR))/SR;v=sosfilt(butter(2,[900,6700],fs=SR,btype='bandpass',output='sos'),rg.normal(size=len(t)))*np.exp(-t*27);add(at,v,.105,.05)
  for s in [0,.25]:
   t=np.arange(int(.075*SR))/SR;v=sosfilt(butter(2,6500,fs=SR,btype='highpass',output='sos'),rg.normal(size=len(t)))*np.exp(-t*64);add(at+s,v,.035,(-1)**k*.35)
 # Causal transition sweeps, deep impacts and glass harmonics.
 for k,at in enumerate(CUTS[:-1]):
  if at:
   tt=np.arange(int(.65*SR))/SR;v=sosfilt(butter(2,[250,4200],fs=SR,btype='bandpass',output='sos'),rg.normal(size=len(tt)))*(tt/.65)**2;add(at-.65,v,.16,(-1)**k*.3)
  tt=np.arange(int(1.0*SR))/SR;v=(np.sin(2*np.pi*(38*tt+42*.045*(1-np.exp(-tt/.045))))+.25*np.sin(2*np.pi*73*tt))*np.exp(-tt*5);add(at,v,.37)
  for j,m in enumerate([72,79,84]):add(at+.03*j,tone(hz(m+2*(k%2)),1.0,1),.064,(-1)**j*.6)
 out=np.tanh(out*1.7)*.8;out[-SR//2:]*=np.linspace(1,0,SR//2)[:,None]
 with wave.open(str(OUT/'score.wav'),'wb') as f:f.setparams((2,2,SR,0,'NONE','not compressed'));f.writeframes(np.int16(np.clip(out,-1,1)*32767).tobytes())

def main():
 score();asset=OUT/'earth-with-rings.mp4'
 p=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',str(OUT/'score.wav'),'-vf','scale=1080:1920:flags=lanczos','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-threads','3','-af','loudnorm=I=-14.4:TP=-1.8:LRA=9,alimiter=limit=0.78:level=false','-ar','48000','-c:a','aac','-b:a','224k','-movflags','+faststart','-map_metadata','-1','-t',str(DUR),str(asset)],stdin=subprocess.PIPE)
 from multiprocessing import get_context
 with get_context("fork").Pool(3) as pool:
  for i,a in enumerate(pool.imap(frame,(i/FPS for i in range(FPS*DUR)),chunksize=3)):
   p.stdin.write(a.tobytes())
   if i%120==0:print("frame",i,flush=True)
 p.stdin.close();assert p.wait()==0
 subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(asset),'-f','null','-'],check=True);print('DONE',asset,flush=True)
if __name__=='__main__':
 import sys
 if '--preview' in sys.argv:
  ts=[2,8,15,22,28];sheet=Image.new('RGB',(300*len(ts),533));
  for i,t in enumerate(ts):sheet.paste(Image.fromarray(frame(t)).resize((300,533),Image.Resampling.LANCZOS),(i*300,0))
  sheet.save(OUT/'review.jpg',quality=92)
 else:main()