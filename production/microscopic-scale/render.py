import math, os, random, io, subprocess, wave, json
from pathlib import Path
import numpy as np, cv2, cairosvg
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter,sosfilt
OUT=Path(os.environ.get('ZOOM_OUT',str(Path(__file__).parent)));OUT.mkdir(parents=True,exist_ok=True)
W,H=810,1440; FPS=30; SEC=34; N=FPS*SEC; RATE=48000
FONT='/usr/share/fonts/truetype/lato/Lato-'; C=(241,245,251); CY=(130,246,218); MUT=(147,157,189)
S=[('Human hair','80 µm',80e-6,'One strand, seen in cross-section.','#eac18a'),('Red blood cell','8 µm',8e-6,'Ten times narrower than the hair.','#ff8e9c'),('A bacterium','2 µm',2e-6,'A whole living cell at this scale.','#8fe9b8'),('A virus','100 nm',100e-9,'Twenty times smaller than the bacterium.','#d7adff'),('DNA double helix','2 nm',2e-9,'The width of the double helix.','#8be7ff'),('An atom','~0.1 nm',1e-10,'Electrons occupy a diffuse region.','#b4c5ff'),('Atomic nucleus','~5 fm',5e-15,'About 20,000 times smaller than the atom.','#ffd592')]
TIMES=[1.0,5.5,9.7,14.0,18.3,22.7,28.8]; ENDS=[3.6,7.8,12.1,16.3,20.6,25.0,33.8]
logs=np.log10([s[2] for s in S]); rng=random.Random(38401)
def svg(body,defs=''):
 return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=f'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="900" viewBox="0 0 600 600"><defs>{defs}</defs>{body}</svg>'.encode()))).convert('RGBA')
def path(d,stroke,sw=2,fill='none',op=1):return f'<path d="{d}" stroke="{stroke}" stroke-width="{sw}" fill="{fill}" opacity="{op}" stroke-linejoin="round" stroke-linecap="round"/>'
def ell(x,y,rx,ry,fill,stroke='none',sw=1,op=1):return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{op}"/>'
def circ(x,y,r,fill,stroke='none',sw=1,op=1):return ell(x,y,r,r,fill,stroke,sw,op)
def radial(id,stops):return f'<radialGradient id="{id}" cx="38%" cy="30%" r="72%">'+''.join(f'<stop offset="{p}" stop-color="{c}"/>' for p,c in stops)+'</radialGradient>'
def linear(id,stops):return f'<linearGradient id="{id}" x1="0" y1="0" x2="1" y2="1">'+''.join(f'<stop offset="{p}" stop-color="{c}"/>' for p,c in stops)+'</linearGradient>'
def polar(r,a):return (300+r*math.cos(a),300+r*math.sin(a))
def closed(points):return 'M'+' L'.join(f'{x:.2f},{y:.2f}' for x,y in points)+' Z'
# Each measured body extends exactly 380 SVG units across (flagella are not body length).
def hair():
 defs=radial('h',[('0%','#c7a477'),('60%','#7f523e'),('100%','#462f35')])+radial('core',[('0%','#b69266'),('85%','#6b453a'),('100%','#583730')])
 p=[polar(190+3*math.sin(i*.68)+2*math.cos(i*1.7),i*math.tau/180) for i in range(180)]
 b=path(closed(p),'#f4cb93',3,'url(#h)')
 for r in (177,165,155):
  pp=[polar(r+2*math.sin(i*.57),i*math.tau/120) for i in range(120)];b+=path(closed(pp),'#e6b684',1.8,'none',.48)
 for i in range(49):
  a=i*math.tau/49; x,y=polar(184,a);u,v=polar(155,a+.09);q,z=polar(177,a+.125);b+=path(f'M{x:.1f},{y:.1f} Q{u:.1f},{v:.1f} {q:.1f},{z:.1f}','#f5d7a3',1.7,op=.65)
 for _ in range(350):
  r=145*math.sqrt(rng.random());a=rng.random()*math.tau;x,y=polar(r,a);b+=ell(x,y,rng.uniform(1,3.8),rng.uniform(.8,2),'#eac492',op=rng.uniform(.09,.35))
 p=[polar(47+8*math.sin(i*.6)+4*math.cos(i*.9),i*math.tau/60) for i in range(60)];b+=path(closed(p),'#bc9670',2,'url(#core)')
 return svg(b,defs)
def redcell():
 defs=radial('r',[('0%','#4b182d'),('28%','#8d2a43'),('56%','#e35670'),('76%','#f99b98'),('90%','#c34864'),('100%','#641c3c')])
 b=ell(300,300,190,154,'url(#r)','#ffb5af',3)
 for i in range(11):
  rx=64+i*9;ry=42+i*7;b+=ell(300,296,rx,ry,'none','#ffb7ab',1.2,.10+i*.014)
 b+=path('M130 273 C153 182 255 142 349 157 C421 168 461 209 478 254','#ffdbb9',5,op=.73)
 b+=path('M169 394 C239 453 388 462 458 386','#e74e73',5,op=.7)
 for i in range(160):
  a=rng.random()*math.tau;rr=rng.uniform(.5,.91);x=300+185*rr*math.cos(a);y=300+150*rr*math.sin(a);b+=circ(x,y,rng.uniform(.6,1.9),'#ffb3a5',op=.17)
 return svg(b,defs)
def bacteria():
 defs=linear('b',[('0%','#255b56'),('42%','#6ab58b'),('100%','#1c464a')])
 b=''
 for i in range(22):
  a=i*math.tau/22; x=300+178*math.cos(a);y=300+81*math.sin(a);u=x+24*math.cos(a);v=y+24*math.sin(a);b+=path(f'M{x},{y} Q{(x+u)/2+7},{(y+v)/2-5} {u},{v}','#8fe9b8',1.7,op=.6)
 b+=path('M478 278 C532 220 557 275 527 317 S554 390 589 359','#aaf4b8',3,op=.85)
 b+='<rect x="110" y="217" width="380" height="166" rx="83" fill="url(#b)" stroke="#b0ffd1" stroke-width="3"/><rect x="122" y="229" width="356" height="142" rx="71" fill="none" stroke="#a0f4bd" stroke-width="2" opacity=".8"/>'
 for _ in range(145):
  x=rng.uniform(143,457);y=rng.uniform(241,359)
  if ((x-300)/166)**2+((y-300)/66)**2<1:b+=ell(x,y,rng.uniform(1.1,3.2),rng.uniform(.8,2),'#c3f5b1',op=.6)
 b+=path('M207 306 C184 246 276 244 284 286 S385 345 403 299 S320 239 294 310 S211 360 207 306','#e8f7a4',4,op=.88)
 b+=path('M212 308 C233 253 330 339 365 271 S424 318 348 326','#ecffbe',2,op=.9)
 return svg(b,defs)
def virus():
 defs=radial('v',[('0%','#8a78c7'),('58%','#60568e'),('100%','#30304f')]);b=''
 for i in range(32):
  a=i*math.tau/32;x,y=polar(148,a);u,v=polar(179,a);q,z=polar(189,a);b+=path(f'M{x},{y} L{u},{v}','#be9ae9',4);b+=circ(u,v,8,'#a97adb','#f2d6ff',1.8);b+=circ(q,z,3,'#e6c6ff')
 b+=circ(300,300,150,'url(#v)','#dcb9ff',3)+circ(300,300,135,'none','#b896ef',2)
 for _ in range(90):
  r=122*math.sqrt(rng.random());a=rng.random()*math.tau;x,y=polar(r,a);b+=circ(x,y,rng.uniform(1,4),'#e4b7f7',op=.29)
 b+=path('M245 257 L296 219 L365 255 L379 333 L303 381 L232 331 Z','#dfc0ff',3,'#37354f',.95)
 b+=path('M254 310 C241 273 306 264 322 298 S368 337 336 354 S280 344 280 317 S335 266 340 284','#ffaed1',4)
 return svg(b,defs)
def dna(phase):
 defs=linear('d',[('0%','#4db2e7'),('50%','#b4f7ff'),('100%','#579ce2')]);b='';pa=[];pb=[]
 for j in range(141):
  y=40+j*520/140;a=(y-40)/520*math.tau*2.35+phase;pa.append((300+190*math.sin(a),y));pb.append((300-190*math.sin(a),y))
 for j in range(0,141,5):
  x,y=pa[j];u,v=pb[j];m=(x+u)/2;b+=path(f'M{x},{y} L{m},{y}',['#f5be8e','#c5a5ff','#85efc9'][j%3],7,op=.84);b+=path(f'M{m},{y} L{u},{v}',['#90dcff','#ffd5a1','#c4a4fa'][j%3],7,op=.84)
 for P,col in [(pa,'#a9f6ff'),(pb,'#99aaff')]:
  d='M'+' L'.join(f'{x:.1f},{y:.1f}' for x,y in P);b+=path(d,'#163854',15)+path(d,col,8)
 for j in range(0,141,5):
  for P,col in [(pa,'#e4ffff'),(pb,'#d7cfff')]: x,y=P[j];b+=circ(x,y,5.1,col,'#214d70',1.4)
 return svg(b,defs)
def atom():
 b='';defs=radial('a',[('0%','#b8d0ff'),('20%','#526fa4'),('65%','#253450'),('100%','#101729')])
 b+=circ(300,300,190,'url(#a)','#7289c3',1.3,.65)
 for i in range(900):
  a=rng.random()*math.tau;r=min(188,abs(rng.gauss(0,80)));x,y=polar(r,a);b+=circ(x,y,rng.uniform(.65,2.1),'#b2d8ff',op=rng.uniform(.08,.55))
 for r in (48,92,139,190):b+=circ(300,300,r,'none','#91b1df',1,.18)
 b+=circ(300,300,4,'#ffe9a8')+circ(300,300,10,'none','#ffe9a8',1.5,.7)
 return svg(b,defs)
def nucleus():
 b='';defs=radial('p',[('0%','#ffe3bd'),('50%','#e4977c'),('100%','#88485b')])+radial('n',[('0%','#d2f3ff'),('50%','#70b8cb'),('100%','#33557b')]); positions=[(235,178),(359,181),(173,260),(293,263),(421,268),(203,375),(332,381),(405,366),(277,458),(306,145),(132,338),(468,338)]
 for i,(x,y) in enumerate(positions):
  r=72 if i<9 else 45;b+=circ(x,y,r,'url(#p)' if i%2==0 else 'url(#n)','#f9d1c5' if i%2==0 else '#b2e8ff',2.2);b+=path(f'M{x-r*.45} {y-r*.44} Q{x} {y-r*.8} {x+r*.34} {y-r*.5}','#fff6de',2.2,op=.6)
 return svg('<g transform="translate(300 300) scale(.89) translate(-300 -300)">'+b+'</g>',defs)

def font(n,b=False):return ImageFont.truetype(FONT+('Heavy.ttf' if b else 'Regular.ttf'),n)
F={n:font(n,n in (38,45,56,64,76)) for n in (20,22,25,27,30,32,34,38,45,56,64,76)}
def txt(d,xy,s,n,col=C,anchor='mm'):d.text(xy,s,font=F[n],fill=col,anchor=anchor)
def ease(x):x=max(0,min(1,x));return x*x*(3-2*x)
# deterministic background with fine violet/blue vignette; no decorative cards
Y,X=np.mgrid[0:H,0:W];rr=((X-W/2)/(W*.8))**2+((Y-H*.46)/(H*.75))**2
base=np.stack([12+11*np.exp(-3*rr),10+11*np.exp(-3*rr),25+22*np.exp(-3*rr)],axis=-1).astype('uint8');BASE=Image.fromarray(base)
ART=[hair(),redcell(),bacteria(),virus(),None,atom(),nucleus()];DNA=[dna(i*math.tau/48) for i in range(48)]
# Scale clock in log metres: monotonic and continuous, holds around each landmark.
def scale(t):
 if t<TIMES[0]:return logs[0]+.38*(1-ease(t/TIMES[0])),0,0
 for i in range(6):
  if t<=ENDS[i]:return logs[i],i,0
  if t<TIMES[i+1]:
   q=ease((t-ENDS[i])/(TIMES[i+1]-ENDS[i]));return logs[i]+(logs[i+1]-logs[i])*q,i,q
 return logs[-1],6,0

def fmt(v):
 for factor,unit in [(1e-6,'µm'),(1e-9,'nm'),(1e-12,'pm'),(1e-15,'fm')]:
  if v>=factor*(1-1e-10):
   a=v/factor;return (f'{a:.0f}' if a>=10 else f'{a:.2f}'.rstrip('0').rstrip('.'))+' '+unit
 return '<1 fm'

def draw(t):
 l,i,q=scale(t); z=10**l; active=i+(q>=.5 and i<6); pic=BASE.copy().convert('RGBA');d=ImageDraw.Draw(pic)
 # Screen locked heading / global progress rail.
 txt(d,(W//2,82),'How small can we go?',56)
 txt(d,(W//2,145),'FROM A HAIR TO THE ATOMIC NUCLEUS',22,MUT)
 x0,x1=76,734;y=215
 d.line((x0,y,x1,y),fill=(59,66,100),width=3)
 prog=(logs[0]-l)/(logs[0]-logs[-1]);prog=max(0,min(1,prog));xx=x0+(x1-x0)*prog
 for j,ll in enumerate(logs):
  x=x0+(x1-x0)*(logs[0]-ll)/(logs[0]-logs[-1]);d.ellipse((x-5,y-5,x+5,y+5),fill=CY if j<=active else (84,92,129));
 d.line((x0,y,xx,y),fill=CY,width=4);d.ellipse((xx-8,y-8,xx+8,y+8),fill=(233,255,247));txt(d,(x0,y+35),'HAIR',20,MUT,'lm');txt(d,(x1,y+35),'NUCLEUS',20,MUT,'rm')
 # Central continuous metric window and focal brackets. No physical nesting implied.
 cx,cy=405,703; target=380
 for k in range(-4,5):
  a=cx+k*86;d.line((a,405,a,979),fill=(31,36,64),width=1)
 for k in range(7):
  yy=445+k*83;d.line((104,yy,706,yy),fill=(31,36,64),width=1)
 # The reticle moves with the zoom, giving visual continuity even between distant specimens.
 if q>0:
  strength=math.sin(math.pi*q)**2
  for k in range(5):
   radius=30+((q*5+k/5)%1)*310
   opacity=int(100*strength*(1-radius/360))
   if opacity>0:d.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),outline=(29+opacity//4,53+opacity//2,75+opacity//2),width=2)
  for k in range(32):
   ang=k*math.tau/32;r=290+40*math.sin(k*2.7+q*7)
   if strength>.02:d.line((cx+r*math.cos(ang),cy+r*math.sin(ang),cx+(r+strength*35)*math.cos(ang),cy+(r+strength*35)*math.sin(ang)),fill=(40,65,90),width=2)
 # Calibrated window = 380 px per scale length. Prior and next specimens are separate comparisons.
 def specimen(j,alpha):
  if not 0<=j<7 or alpha<=.001:return
  diameter=target*S[j][2]/z
  if diameter<1:return
  image=DNA[int(t*15)%len(DNA)] if j==4 else ART[j]
  # Render only bounded sprites. Fade out old specimen before exceeding 2x frame width.
  if diameter>720:return
  sz=max(2,round(diameter*600/380)); img=image.resize((sz,sz),Image.Resampling.LANCZOS)
  # Small in-plane motion of the original specimen artwork, not a physical simulation.
  angle=([5,4,3,13,0,9,6][j])*math.sin(t*0.9+j)
  if j!=4:img=img.rotate(angle,resample=Image.Resampling.BICUBIC)
  if alpha<.999:img.putalpha(img.getchannel('A').point(lambda a:round(a*alpha)))
  pic.alpha_composite(img,(cx-sz//2,cy-sz//2))
 if i<6 and q>0:
  old=target*S[i][2]/z;new=target*S[i+1][2]/z
  specimen(i,1-ease((old-400)/260));specimen(i+1,ease((new-2)/100))
  if old>600 and new<65:
   d=ImageDraw.Draw(pic);r=14+7*math.sin(q*math.pi);d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=CY,width=2);d.line((cx-28,cy,cx-17,cy),fill=CY,width=2);d.line((cx+17,cy,cx+28,cy),fill=CY,width=2);txt(d,(cx,cy+75),'ZOOMING IN',22,MUT)
 else:specimen(i,1)
 d=ImageDraw.Draw(pic)
 # Color, ruler and small annotation. Actual current view scale changes continuously.
 txt(d,(405,322),S[active][0],45)
 txt(d,(405,380),S[active][1],64,CY)
 # ruler baseline spans 380 pixels, measures current z in metres.
 yy=1030;x0=cx-target//2;x1=cx+target//2
 d.line((x0,yy,x1,yy),fill=(131,232,218),width=3)
 for k in range(11):
  x=x0+(x1-x0)*k/10;h=19 if k in (0,5,10) else 9;d.line((x,yy-h,x,yy+h),fill=(152,241,222),width=2)
 txt(d,(cx,yy+50),'Scale bar: '+fmt(z),30,CY)
 if q==0:
  desc=S[i][3];txt(d,(cx,1162),desc,27,C)
 else:
  ratio=80e-6/z;txt(d,(cx,1162),f'{ratio:,.0f}× magnification relative to hair',27,C)
 # Closing punchline uses mathematically accurate scale comparison.
 if t>=30.1:
  a=ease((t-30.1)/.7);txt(d,(405,1270),'16 BILLION TIMES',38,(255,222,167));txt(d,(405,1313),'narrower than a human hair',25,C)
 else:
  txt(d,(405,1270),'APPROXIMATE SIZES  •  SEPARATE SPECIMENS',20,MUT)
 return pic.convert('RGB')

def score():
 n=SEC*RATE;t=np.arange(n)/RATE;out=np.zeros((n,2),np.float32);rng=np.random.default_rng(42);bpm=120;beat=60/bpm
 def add(start,x,pan=0):
  k=round(start*RATE);m=min(len(x),n-k)
  if m<=0 or k<0:return
  out[k:k+m,0]+=x[:m]*math.sqrt((1-pan)/2);out[k:k+m,1]+=x[:m]*math.sqrt((1+pan)/2)
 chords=[(130.81,155.56,196,233.08),(110,130.81,164.81,196),(98,123.47,146.83,196),(116.54,146.83,174.61,220)]
 for bar in range(0,17):
  start=bar*2;tt=np.arange(int(2.2*RATE))/RATE;env=np.minimum(1,tt/.18)*np.minimum(1,np.maximum(0,(2.2-tt)/.35));
  for j,f in enumerate(chords[(bar//2)%4]):
   sig=(np.sin(2*np.pi*f*tt+.12*j)+.18*np.sin(2*np.pi*(f*2.003)*tt))*env*.025;add(start,sig,(-.7+j*.45))
 for j in range(68):
  st=j*beat;tt=np.arange(int(.37*RATE))/RATE;env=np.minimum(1,tt/.003)*np.exp(-13*tt);sig=np.sin(2*np.pi*(48*tt+5.8*(1-np.exp(-19*tt))))*env*(.16+.09*(j%4==0));add(st,sig)
  if j%2==1:
   tt=np.arange(int(.14*RATE))/RATE;noise=sosfilt(butter(2,[900,7200],fs=RATE,btype='bandpass',output='sos'),rng.normal(0,1,len(tt)));add(st,noise*np.exp(-28*tt)*np.minimum(1,tt/.002)*.07,.15)
  for off in (.25,):
   tt=np.arange(int(.08*RATE))/RATE;noise=sosfilt(butter(2,6000,fs=RATE,btype='highpass',output='sos'),rng.normal(0,1,len(tt)));add(st+off,noise*np.exp(-55*tt)*np.minimum(1,tt/.001)*.038,-.32)
  tt=np.arange(int(.46*RATE))/RATE;f=chords[(j//8)%4][(j*3)%4]*2;sig=(np.sin(2*np.pi*f*tt)+.25*np.sin(2*np.pi*2*f*tt))*np.minimum(1,tt/.009)*np.exp(-7*tt)*.043;add(st,sig,(-.38 if j%2 else .38))
 # reduce score just before each reveal, then add a separate bright transient at exact video frame.
 for j,st in enumerate(TIMES):
  k=round(st*RATE);lo=max(0,k-round(.22*RATE));hi=min(n,k+round(.5*RATE));v=np.arange(lo,hi)/RATE-st;out[lo:hi]*=(1-.68*np.exp(-(v/.17)**2))[:,None]
  tt=np.arange(int(.72*RATE))/RATE;sig=(.19*np.sin(2*np.pi*(64*tt+6*(1-np.exp(-18*tt))))*np.exp(-9*tt)+.085*np.sin(2*np.pi*(520+j*72)*tt)*np.exp(-5*tt)+.036*np.sin(2*np.pi*(1040+j*144)*tt)*np.exp(-8*tt))*np.minimum(1,tt/.004);add(st,sig,0)
  if j:
   start=ENDS[j-1];dt=st-start;tt=np.arange(round(dt*RATE))/RATE;env=np.sin(np.pi*np.minimum(1,tt/dt))**2;noise=sosfilt(butter(2,[350,3800],fs=RATE,btype='bandpass',output='sos'),rng.normal(0,1,len(tt)));add(start,(noise*.065+np.sin(2*np.pi*(100*tt+180*tt**2/dt))*.035)*env,-.38)
 out*=np.minimum(1,t/.12)[:,None]*np.minimum(1,np.maximum(0,(SEC-t)/.65))[:,None]
 with wave.open(str(OUT/'score.wav'),'wb') as w:w.setparams((2,2,RATE,0,'NONE','not compressed'));w.writeframes((np.clip(out,-.98,.98)*32767).astype('<i2').tobytes())

def main():
 previews=[1.8,5.9,10.2,14.7,19.1,23.5,31.4];sheet=Image.new('RGB',(7*203,360));
 for j,t in enumerate(previews):sheet.paste(draw(t).resize((203,360),Image.Resampling.LANCZOS),(j*203,0))
 sheet.save(OUT/'review.jpg',quality=95)
 if '--preview' in __import__('sys').argv:return
 score();p=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-an','-vf','scale=1080:1920:flags=lanczos','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-threads','3',str(OUT/'silent.mp4')],stdin=subprocess.PIPE)
 for f in range(N):
  p.stdin.write(draw(f/FPS).tobytes())
  if f%90==0:print(f,flush=True)
 p.stdin.close();assert p.wait()==0
 subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(OUT/'silent.mp4'),'-i',str(OUT/'score.wav'),'-map','0:v:0','-map','1:a:0','-c:v','copy','-af','loudnorm=I=-14.4:TP=-1.8:LRA=9,aresample=48000,alimiter=limit=0.82:level=false:latency=true','-c:a','aac','-b:a','256k','-ac','2','-ar','48000','-map_metadata','-1','-movflags','+faststart','-t',str(SEC),str(OUT/'how-small-can-we-go.mp4')],check=True)
 subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(OUT/'how-small-can-we-go.mp4'),'-f','null','-'],check=True);print('full decode passed',flush=True)
if __name__=='__main__':main()