import math, os, subprocess, wave, json
from pathlib import Path
import numpy as np, cv2
from PIL import Image,ImageDraw,ImageFont
from scipy.signal import butter,sosfilt
W,H=720,1280; FPS=30; DUR=30; SR=48000
OUT=Path(os.environ.get('BIO_OUT',str(Path(__file__).parent))); OUT.mkdir(parents=True,exist_ok=True)
FONTS='/usr/share/fonts/truetype/lato/Lato-'; cache={}
WHITE=(238,244,249); MUTED=(145,169,186); CYAN=(93,234,225); GOLD=(255,190,88); RED=(255,122,107)
Y,X=np.mgrid[:H,:W]; r=np.exp(-((X-350)**2/230000+(Y-590)**2/300000)); bg=np.stack([12+13*r,17+27*r,33+34*r],-1).astype('uint8'); rng=np.random.default_rng(42)
for i in range(160):
 x=int(rng.integers(16,W-16));y=int(rng.integers(250,980));cv2.circle(bg,(x,y),1,(27,45,63),-1,cv2.LINE_AA)
for x in range(30,W,45): cv2.line(bg,(x,285),(x,948),(21,34,48),1,cv2.LINE_AA)
for y in range(295,950,45): cv2.line(bg,(25,y),(695,y),(21,34,48),1,cv2.LINE_AA)
def p(v):return tuple(np.rint(v).astype(int))
def line(im,a,b,c,w=2):cv2.line(im,p(a),p(b),c,w,cv2.LINE_AA)
def poly(im,pts,c):cv2.fillPoly(im,[np.round(pts).astype('int32')],c,cv2.LINE_AA)
def ellipse(im,c,axes,col,angle=0):cv2.ellipse(im,p(c),p(axes),angle,0,360,col,-1,cv2.LINE_AA)
def text(im,s,x,y,size=26,color=WHITE,align='left',weight='Bold'):
 key=(s,size,color,weight)
 if key not in cache:
  f=ImageFont.truetype(FONTS+weight+'.ttf',size); box=f.getbbox(s); a=Image.new('RGBA',(box[2]+8,box[3]-box[1]+6)); ImageDraw.Draw(a).text((3,3-box[1]),s,font=f,fill=color+(255,)); cache[key]=np.asarray(a)
 a=cache[key]; h,w=a.shape[:2]; x=int(x-(w/2 if align=='center' else w if align=='right' else 0)); y=int(y); x0=max(x,0);y0=max(y,0);x1=min(x+w,W);y1=min(y+h,H)
 if x1<=x0 or y1<=y0:return
 b=a[y0-y:y1-y,x0-x:x1-x]; alpha=b[:,:,3:]/255.; im[y0:y1,x0:x1]=(im[y0:y1,x0:x1]*(1-alpha)+b[:,:,:3]*alpha).astype(np.uint8)
def rounded(im,a,b,c,r=16):
 x,y=p(a);x2,y2=p(b);cv2.rectangle(im,(x+r,y),(x2-r,y2),c,-1);cv2.rectangle(im,(x,y+r),(x2,y2-r),c,-1)
 for xx in (x+r,x2-r):
  for yy in (y+r,y2-r):cv2.circle(im,(xx,yy),r,c,-1,cv2.LINE_AA)
def arrow(im,a,b,c,w=3,tip=13):
 a=np.array(a,float);b=np.array(b,float);u=(b-a)/max(1,np.linalg.norm(b-a));n=np.array([-u[1],u[0]]);line(im,a,b-u*tip*.4,c,w);poly(im,[b,b-u*tip+n*tip*.45,b-u*tip-n*tip*.45],c)
def dash(im,a,b,c,w=2):
 a=np.array(a);b=np.array(b);d=np.linalg.norm(b-a)
 if d<1:return
 for v in np.arange(0,d,13):line(im,a+(b-a)*v/d,a+(b-a)*min(v+7,d)/d,c,w)
def tube(im,a,b,ra,rb,col,bulge=0,striate=False,curve=0):
 a=np.array(a,float);b=np.array(b,float);u=(b-a)/np.linalg.norm(b-a);n=np.array([-u[1],u[0]]);t=np.linspace(0,1,34); center=a[None,:]+(b-a)[None,:]*t[:,None]+curve*np.sin(np.pi*t)[:,None]*n; radii=ra*(1-t)+rb*t+bulge*np.sin(np.pi*t)**1.35
 pts=lambda q:center+q*radii[:,None]*n
 poly(im,np.concatenate([pts(-1),pts(1)[::-1]]),tuple(int(v*.48) for v in col))
 for q in np.linspace(-.97,.97,30):
  illum=.55+.49*math.sqrt(max(0,1-(q+.22)**2))+.10*math.exp(-((q+.35)/.2)**2); c=tuple(int(min(255,v*illum)) for v in col);poly(im,np.concatenate([pts(q-.045),pts(q+.045)[::-1]]),c)
 if striate:
  for q in np.linspace(-.85,.85,15):
   z=pts(q);cv2.polylines(im,[np.round(z[2:-2]).astype('int32')],False,tuple(int(v*(.72 if int(q*10)%2 else 1.07)) if v<235 else 245 for v in col),1,cv2.LINE_AA)
 return center
E=np.array([210.,560.]); S=np.array([210.,340.]); L=275.
def arm(im,deg,t):
 th=math.radians(deg);u=np.array([math.sin(th),math.cos(th)]); n=np.array([-u[1],u[0]]); wrist=E+L*u; palm=wrist-15*u
 # posterior soft anatomy, shoulders and upper arm
 ellipse(im,(162,346),(93,102),(58,45,61),-18);ellipse(im,(182,336),(66,73),(111,64,70),-20)
 tube(im,S,E,44,31,(114,65,68),17,True,curve=4)
 # humerus, radius and ulna in cutaway
 tube(im,S+np.array([-13,6]),E+np.array([-9,-8]),13,12,(209,207,181),-3)
 ellipse(im,E+[-9,-5],(19,22),(197,195,169))
 # triceps visible posterior and biceps anterior, tendon attaching to radius
 tube(im,S+[-33,12],E+[-23,-20],13,6,(151,68,76),17,True,curve=-8)
 insertion=E+u*48-n*9
 origin=S+[24,-10]; belly_end=E+[25,-52-35*math.sin(th/2)]
 tube(im,origin,belly_end,8,7,(208,84,76),27+17*math.sin(th/2),True,curve=-15)
 tube(im,belly_end,insertion,8,4,(228,211,176),0,True,curve=-5)
 # forearm in longitudinal cutaway
 tube(im,E+u*10,palm,31,20,(119,67,71),12,True)
 tube(im,E+u*12+n*10,palm+n*8,9,6,(194,193,166),-1)
 tube(im,E+u*15-n*11,palm-n*9,8,7,(224,217,190),-2)
 tube(im,E+u*21-n*24,palm-n*12,6,3,(181,79,79),12,True,curve=-6)
 ellipse(im,E,(27,25),(169,169,150));ellipse(im,E,(15,14),(235,216,185));ellipse(im,E,(6,6),GOLD)
 # hand grasp and metallic dumbbell, fixed horizontal bar (side view)
 ellipse(im,wrist-u*6,(26,23),(169,103,97),-deg); ellipse(im,wrist+np.array([3,-8]),(17,12),(201,139,126),-deg)
 cx,cy=wrist;line(im,(cx-55,cy),(cx+55,cy),(156,178,188),12);line(im,(cx-55,cy-4),(cx+55,cy-4),(226,239,242),3)
 for side in (-1,1):
  xx=cx+side*44
  for k in range(3):
   z=xx+side*k*8;rounded(im,(z-9,cy-31),(z+10,cy+31),(37+8*k,54+9*k,66+10*k),7);line(im,(z-5,cy-24),(z-5,cy+23),(108,138,150),2)
  ellipse(im,(cx+side*67,cy),(7,23),(88,110,125));ellipse(im,(cx+side*68,cy-7),(3,9),(157,178,191))
 return wrist
# time curve: fixed upper arm, quasi-static load
keys=[(0,20),(2.8,90),(4.1,90),(6.0,12),(8,12),(12,90),(15.3,90),(19,150),(21,150),(24,90),(26.2,12),(30,12)]
def angle(t):
 for (a,x),(b,y) in zip(keys,keys[1:]):
  if t<=b:
   f=np.clip((t-a)/(b-a),0,1);f=f*f*(3-2*f);return x+(y-x)*f
 return keys[-1][1]
scenes=[(0,'SAME WEIGHT.','DIFFERENT RESISTANCE.','10 kg in your hand'),(4,'01 / GRAVITY','The weight pulls straight down.','Force stays constant'),(8,'02 / LEVER ARM','Distance changes as you curl.','Horizontal distance to elbow'),(12,'03 / PEAK TORQUE','Forearm horizontal.','Maximum dumbbell torque'),(16,'04 / ABOVE 90°','The lever becomes shorter.','Same weight, less external torque'),(21,'05 / THE WHOLE REP','Torque rises, then falls.','Torque changes through the arc'),(26,'THE TAKEAWAY','Weight is only half the story.','Leverage changes joint demand')]
def frame(i):
 t=i/FPS; deg=angle(t); rad=math.radians(deg); d=.35*math.sin(rad); torque=98.1*d; s=max(j for j,z in enumerate(scenes) if t>=z[0]); im=bg.copy()
 # top editorial typography and progress
 text(im,'BIOMECHANICS  /  001',36,54,23,CYAN,weight='Heavy');text(im,'THE BICEPS CURL',36,91,54,WHITE,weight='Black');text(im,scenes[s][1],36,161,29,GOLD);text(im,scenes[s][2],36,203,32,WHITE)
 line(im,(36,258),(684,258),(53,75,92),3);line(im,(36,258),(36+648*t/DUR,258),CYAN,4)
 for st,*_ in scenes:cv2.circle(im,(int(36+648*st/DUR),258),4,CYAN if t>=st else (81,96,109),-1,cv2.LINE_AA)
 # ghost motion arc and fixed upper arm
 pts=[E+L*np.array([math.sin(math.radians(a)),math.cos(math.radians(a))]) for a in range(10,156,2)];cv2.polylines(im,[np.array(pts,np.int32)],False,(50,92,104),2,cv2.LINE_AA)
 for a in (15,45,90,135,150):
  v=np.array([math.sin(math.radians(a)),math.cos(math.radians(a))]);line(im,E+v*(L+33),E+v*(L+40),(67,106,120),2)
 # gravitational line and force arm visual above anatomy only if necessary
 wrist=arm(im,deg,t); cx,cy=wrist
 # elbow-to-line perpendicular projection, placed at actual elbow height
 dash(im,(cx,min(cy+38,E[1])),(cx,max(cy+38,E[1])+45),(94,127,140),2)
 if cx-E[0]>25:
  line(im,(E[0],E[1]),(cx,E[1]),GOLD,4);line(im,(E[0],E[1]-9),(E[0],E[1]+9),GOLD,3);line(im,(cx,E[1]-9),(cx,E[1]+9),GOLD,3)
  if cx-E[0]>130:text(im,'LEVER ARM', (E[0]+cx)/2,E[1]+15,19,GOLD,'center')
 # gravity always vertical, arrow emerges below weight
 arrow(im,(cx,cy+39),(cx,cy+90),CYAN,5,21)
 text(im,'98 N',min(cx+18,650),cy+57,23,CYAN)
 # anatomical labels in whitespace
 line(im,(79,480),(243,423), (160,109,108),1);text(im,'BICEPS',42,489,19,RED)
 text(im,'PIVOT',54,611,20,GOLD);line(im,(110,620),(194,588),GOLD,1)
 # angle arc at elbow
 pts=[E+57*np.array([math.sin(math.radians(a)),math.cos(math.radians(a))]) for a in np.linspace(0,deg,35)];cv2.polylines(im,[np.asarray(pts,np.int32)],False,CYAN,2,cv2.LINE_AA)
 # chart occupies safe lower panel
 rounded(im,(33,981),(687,1196),(17,29,44),20)
 text(im,'EXTERNAL TORQUE',53,996,21,MUTED);text(im,f'{torque:04.1f}',53,1025,60,GOLD,weight='Black');text(im,'N·m',229,1064,25,GOLD)
 text(im,f'{deg:03.0f}°  /  {d*100:04.1f} cm',54,1110,26,WHITE)
 x0,y0=359,1145; ww,hh=295,105
 for j in (0,.5,1):line(im,(x0,y0-hh*j),(x0+ww,y0-hh*j),(44,66,79),1)
 pts=[(x0+ww*a/180,y0-hh*math.sin(math.radians(a))) for a in range(181)];cv2.polylines(im,[np.array(pts,np.int32)],False,(73,105,117),2,cv2.LINE_AA)
 sub=pts[:int(deg)+1];cv2.polylines(im,[np.array(sub,np.int32)],False,CYAN,3,cv2.LINE_AA);px=x0+ww*deg/180;py=y0-hh*math.sin(rad);cv2.circle(im,p((px,py)),11,(43,90,90),-1,cv2.LINE_AA);cv2.circle(im,p((px,py)),6,GOLD,-1,cv2.LINE_AA)
 for a in [0,90,180]:text(im,str(a)+'°',x0+ww*a/180,1154,17,MUTED,'center')
 text(im,scenes[s][3],360,944,24,WHITE,'center');text(im,'Slow curl • 10 kg • 35 cm • weight only',360,1210,19,MUTED,'center',weight='Regular');text(im,'Muscle force also depends on internal leverage.',360,1238,18,MUTED,'center',weight='Regular')
 return im

def audio():
 N=SR*DUR; t=np.arange(N)/SR; rng=np.random.default_rng(77); mix=np.zeros((N,2),np.float32); beat=.5
 def add(at,v,amp=1,pan=0):
  k=int(round(at*SR));n=min(len(v),N-k)
  if n>0:mix[k:k+n]+=v[:n,None]*amp*np.array([math.sqrt(1-pan),math.sqrt(1+pan)])
 def noise(n,lo,hi):return sosfilt(butter(2,[lo,hi],fs=SR,btype='bandpass',output='sos'),rng.normal(0,1,n))
 for k in range(60):
  at=k*beat; x=np.arange(int(.33*SR))/SR; phase=2*np.pi*(44*x+44*(1-np.exp(-x*39))/39);add(at,np.sin(phase)*np.exp(-x*15),.40 if k%4==0 else .30)
  if k%2:
   x=np.arange(int(.16*SR))/SR;add(at,noise(len(x),1200,8500)*np.exp(-x*30),.22,.13*(-1)**k)
  for off in (0,.25):
   x=np.arange(int(.07*SR))/SR;add(at+off,noise(len(x),6500,15000)*np.exp(-x*65),.13 if off else .08,(-1)**k*.45)
  root=[55,65.406,49,73.416][(k//8)%4];x=np.arange(int(.42*SR))/SR;env=np.minimum(x*80,1)*np.exp(-x*4);add(at,(np.sin(2*np.pi*root*x)+.23*np.sin(4*np.pi*root*x))*env,.20)
  for off in (0,.25):
   x=np.arange(int(.45*SR))/SR;freq=root*2**([0,7,12,15,12,7,19,12][(k*2+int(off*4))%8]/12)*4;v=(np.sin(2*np.pi*freq*x)+.17*np.sin(2*np.pi*freq*2*x))*np.minimum(x*160,1)*np.exp(-x*8);add(at+off,v,.073,(-1)**(k+int(off*4))*.5)
 # score automation before each semantic beat
 duck=np.ones(N);cues=[0,4,8,12,16,21,26]
 for at in cues[1:]:duck*=1-.58*np.exp(-((t-(at-.12))/.13)**2)
 mix*=duck[:,None]
 for i,at in enumerate(cues):
  x=np.arange(int(.62*SR))/SR;impact=np.sin(2*np.pi*(62*x+28*(1-np.exp(-x*25))/25))*np.exp(-x*8);click=noise(len(x),600,6500)*np.exp(-x*24);add(at,impact,.55 if i in (0,3,6) else .34);add(at,click,.28,(-1)**i*.2)
  chime=(np.sin(2*np.pi*(440+55*i)*x)+.32*np.sin(2*np.pi*(660+82.5*i)*x))*np.exp(-x*9);add(at+.032,chime,.15,(-1)**i*.45)
  if at>0:
   z=np.arange(int(.36*SR))/SR;sw=noise(len(z),900,6300)*(z/.36)**2;add(at-.36,sw,.28,(-1)**i*.45)
 # movement-linked tension sound
 a=np.array([angle(j/FPS) for j in range(FPS*DUR)]);vel=np.abs(np.gradient(a))*FPS; v=np.interp(t,np.arange(len(a))/FPS,vel); v/=max(v.max(),1); phase=2*np.pi*np.cumsum(120+150*v)/SR;mix+=((.024*np.sin(phase)+.013*np.sin(phase*2))*v)[:,None]
 mix*=np.minimum(t/.04,1)[:,None]*np.minimum((DUR-t)/.38,1)[:,None];mix=np.tanh(mix*1.1)*.86
 with wave.open(str(OUT/'score.wav'),'wb') as f:f.setnchannels(2);f.setsampwidth(2);f.setframerate(SR);f.writeframes(np.int16(mix*32767).tobytes())

def main():
 audio(); samples=[45,185,305,400,580,740,840]; thumbs=[]
 for i in samples: thumbs.append(cv2.resize(frame(i),(216,384)))
 sheet=np.zeros((768,864,3),np.uint8)
 for j,img in enumerate(thumbs):sheet[(j//4)*384:(j//4+1)*384,(j%4)*216:(j%4+1)*216]=img
 cv2.imwrite(str(OUT/'review.jpg'),cv2.cvtColor(sheet,cv2.COLOR_RGB2BGR))
 if '--preview' in __import__('sys').argv:return
 cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-i',str(OUT/'score.wav'),'-vf','scale=1080:1920:flags=lanczos','-af','loudnorm=I=-14:TP=-1.8:LRA=6','-c:v','libx264','-preset','veryfast','-crf','19','-threads','4','-pix_fmt','yuv420p','-c:a','aac','-b:a','224k','-ar','48000','-map_metadata','-1','-movflags','+faststart','-t','30',str(OUT/'the-biceps-curl.mp4')]
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 for i in range(900):
  proc.stdin.write(frame(i).tobytes())
  if i%150==0:print(i,flush=True)
 proc.stdin.close(); assert proc.wait()==0
 subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(OUT/'the-biceps-curl.mp4'),'-f','null','-'],check=True)
if __name__=='__main__':main()