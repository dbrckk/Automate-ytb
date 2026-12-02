"""Anatomical motion graphics using the real Écorché GLB, not primitive people.
The pose is illustrative skinning around a fixed shoulder, not a medical model.
"""
import os, math, json, struct, re, subprocess, wave, hashlib
from pathlib import Path
os.environ.setdefault('LP_NUM_THREADS','3')
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
W,H,FPS,DURATION=720,1280,30,30
OUT=Path(os.environ.get('ANATOMY_OUT','build/anatomy-cinema'));OUT.mkdir(parents=True,exist_ok=True)
MODEL=Path(os.environ.get('ANATOMY_MODEL',str(OUT/'ecorche.glb')))
GOLD=(255,191,91);CYAN=(88,221,233);WHITE=(241,239,231);MUTED=(160,181,194)
FONT='/usr/share/fonts/truetype/lato/Lato-Heavy.ttf'; REG='/usr/share/fonts/truetype/lato/Lato-Regular.ttf'
if not Path(FONT).exists():FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';REG='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONTS={}
def font(s,b=True):
 key=(s,b)
 if key not in FONTS:FONTS[key]=ImageFont.truetype(FONT if b else REG,s)
 return FONTS[key]
def ease(x):x=np.clip(x,0,1);return x*x*(3-2*x)
def mix(a,b,x):return a+(b-a)*ease(x)
def key(t,points):
 for (a,v),(b,w) in zip(points,points[1:]):
  if t<=b:return mix(v,w,(t-a)/(b-a))
 return points[-1][1]
def glb_parts(path):
 raw=path.read_bytes(); magic,version,length=struct.unpack_from('<III',raw)
 assert magic==0x46546c67 and version==2 and length==len(raw), 'not a complete GLB'
 jl,jtype=struct.unpack_from('<II',raw,12);assert jtype==0x4e4f534a
 doc=json.loads(raw[20:20+jl]);bl,bt=struct.unpack_from('<II',raw,20+jl);assert bt==0x004e4942
 binary=memoryview(raw)[28+jl:28+jl+bl]
 sizes={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4};dtypes={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
 def acc(i):
  a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];dt=np.dtype(dtypes[a['componentType']]);n=sizes[a['type']]
  return np.ndarray((a['count'],n),dt,buffer=binary,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',dt.itemsize*n),dt.itemsize)).copy()
 out=[];scale=next(n['scale'][0] for n in doc['nodes'] if n.get('name')=='Ecorche')
 for node in doc['nodes']:
  if 'mesh' not in node:continue
  mesh=doc['meshes'][node['mesh']];p=mesh['primitives'][0];a=p['attributes'];xyz=acc(a['POSITION']).astype(np.float32)*scale
  norm=acc(a['NORMAL']).astype(np.float32)/127.;col=np.round(255*(acc(a['COLOR_0'])[:,:3].astype(np.float32)/255)**(1/2.2)).astype(np.uint8)
  idx=acc(p['indices']).astype(np.int64).reshape(-1,3)
  out.append(dict(name=node['name'],meta=node.get('extras',{}),v=xyz,n=norm,c=col,f=idx))
 assert len(out)>300,'missing anatomical structures'
 return out

def poly(parts):
 vs=[];ns=[];cs=[];fs=[];off=0
 for p in parts:
  vs.append(p['v']);ns.append(p['n']);cs.append(p['c']);fs.append(p['f']+off);off+=len(p['v'])
 v=np.concatenate(vs).astype('f4');n=np.concatenate(ns).astype('f4');c=np.concatenate(cs).astype('u1');f=np.concatenate(fs).astype('i8')
 points=vtk.vtkPoints();points.SetData(numpy_to_vtk(v,deep=True));m=vtk.vtkPolyData();m.SetPoints(points)
 cells=vtk.vtkCellArray();cells.SetData(numpy_to_vtkIdTypeArray(np.arange(0,3*len(f)+1,3,dtype='i8'),deep=True),numpy_to_vtkIdTypeArray(f.ravel(),deep=True));m.SetPolys(cells)
 norms=numpy_to_vtk(n,deep=True);norms.SetName('Normals');m.GetPointData().SetNormals(norms)
 colors=numpy_to_vtk(c,deep=True);colors.SetName('tissue');m.GetPointData().SetScalars(colors)
 return m

def actor(m,color=None):
 mp=vtk.vtkPolyDataMapper();mp.SetInputData(m)
 if color is None:mp.SetColorModeToDirectScalars()
 else:mp.ScalarVisibilityOff()
 a=vtk.vtkActor();a.SetMapper(mp);p=a.GetProperty();p.SetInterpolationToPhong();p.SetAmbient(.22);p.SetDiffuse(.76);p.SetSpecular(.16);p.SetSpecularPower(24)
 if color:p.SetColor(*color)
 return a

def line_mesh(a,b,r,color):
 a,b=np.array(a),np.array(b);d=b-a;length=np.linalg.norm(d);s=vtk.vtkCylinderSource();s.SetResolution(48);s.SetRadius(r);s.SetHeight(length);s.CappingOn();s.Update();o=actor(s.GetOutput(),color);o.SetPosition(*((a+b)/2));axis=np.cross([0,1,0],d/length);o.RotateWXYZ(np.degrees(np.arccos(np.clip(d[1]/length,-1,1))),*(axis if np.linalg.norm(axis)>1e-8 else [1,0,0]));return o

def sphere(pos,r,col):
 s=vtk.vtkSphereSource();s.SetCenter(*pos);s.SetRadius(r);s.SetThetaResolution(32);s.SetPhiResolution(24);s.Update();return actor(s.GetOutput(),col)

class Studio:
 def __init__(self):
  parts=glb_parts(MODEL);bones=[p for p in parts if p['name'].lower() in ('left humerus','right humerus')];assert len(bones)==2
  hum=max(bones,key=lambda p:p['v'][:,0].mean());side=hum['meta']['side'];self.side=side
  v=hum['v'];top=v[:,1].max();bottom=v[:,1].min();self.pivot=v[v[:,1]>top-.045].mean(0);elbow=v[v[:,1]<bottom+.025].mean(0)
  fore=[p for p in parts if p['name'].lower() in (side+' radius',side+' ulna')];assert len(fore)==2
  v=np.concatenate([p['v'] for p in fore]);self.wrist=v[v[:,1]<v[:,1].min()+.023].mean(0)
  self.r0=self.wrist-self.pivot;self.base=math.atan2(self.r0[0],-self.r0[1]);self.low=float(np.clip(math.degrees(self.base),8,25));self.pivot[2]=float(self.pivot[2]);assert self.r0[0]>-.1 and .3<np.linalg.norm(self.r0)<.85,(side,self.pivot,self.wrist,self.base)
  self.static=[];self.rigid=[];self.soft=[];self.delts=[]
  armnames=re.compile(r'humerus|radius|ulna|metacarp|carpal|phalanx|thumb|finger|biceps brachii|triceps brachii|brachialis|brachioradialis|anconeus|pronator|supinator|carpi|pollicis|palmar|digitorum|digiti minimi|hand|wrist|coracobrachialis|interossei|lumbrical|capitate|hamate|lunate|pisiform|scaphoid|trapezium|trapezoid|triquetrum|indicis',re.I)
  softnames=re.compile(r'deltoid|biceps brachii|triceps brachii|coracobrachialis|teres major|teres minor|supraspinatus|infraspinatus|subscapularis|pectoralis major|latissimus dorsi',re.I)
  for p in parts:
   v=p['v'];name=p['name'];m=p['meta'];is_side=m.get('side')==side;lo,hi=v.min(0),v.max(0)
   if hi[1]<self.pivot[1]-.70 or lo[1]>self.pivot[1]+.105:continue
   # Preserve the detailed anatomy; do not generate or substitute muscle shapes.
   # Crop out lower limbs and face, where they cannot contribute to this shot.
   if is_side and softnames.search(name):
    p=p.copy();p['v']=v.copy();p['n']=p['n'].copy();p['c']=p['c'].copy();
    if 'deltoid' in name.lower():
     base=p['c'].astype(float);value=np.mean(base,axis=1)/145; p['c']=np.clip(np.array([245,139,49])[None,:]*value[:,None],0,255).astype('u1');self.delts.append(p)
    self.soft.append(p)
   elif is_side and armnames.search(name) and hi[1]>self.pivot[1]-.82 and not re.search(r'toe|foot|femoris|tibial|fibular|hallucis',name,re.I):self.rigid.append(p)
   else:self.static.append(p)
  assert len(self.delts)>=3 and len(self.rigid)>20 and len(self.static)>30,(len(self.delts),len(self.rigid),len(self.static))
  print('Real atlas',len(parts),'structures; scene',len(self.static),len(self.rigid),len(self.soft),'pivot',self.pivot,'wrist',self.wrist,'rest',math.degrees(self.base),flush=True)
  self.r=vtk.vtkRenderer();self.r.SetBackground(.017,.024,.038);self.r.SetBackground2(.056,.083,.115);self.r.GradientBackgroundOn();self.r.AutomaticLightCreationOff()
  self.win=vtk.vtkRenderWindow();self.win.SetOffScreenRendering(1);self.win.SetMultiSamples(4);self.win.SetSize(W,H);self.win.AddRenderer(self.r)
  cam=self.r.GetActiveCamera();cam.ParallelProjectionOn();cam.SetViewUp(0,1,0);cam.SetClippingRange(.05,10)
  for offset,col,intensity in [((-.8,.9,1.1),(1,.88,.76),1.0),((1.1,.2,.6),(.45,.69,1),.70),((.3,.5,-.9),(.6,.81,1),1.30),((-.1,-.8,1.0),(.85,.91,1),.24)]:
   l=vtk.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(*(self.pivot+offset));l.SetFocalPoint(*self.pivot);l.SetColor(*col);l.SetIntensity(intensity);self.r.AddLight(l)
  self.r.AddActor(actor(poly(self.static)));self.arm=actor(poly(self.rigid));self.r.AddActor(self.arm)
  self.softmesh=poly(self.soft);self.softactor=actor(self.softmesh);self.r.AddActor(self.softactor)
  self.sv=vtk_to_numpy(self.softmesh.GetPoints().GetData()).copy();self.sn=vtk_to_numpy(self.softmesh.GetPointData().GetNormals()).copy()
  axis=self.r0/np.linalg.norm(self.r0);s=(self.sv-self.pivot)@axis
  weights=[]
  for p in self.soft:
   v=p['v'];name=p['name'].lower();along=(v-self.pivot)@axis
   if re.search(r'deltoid|biceps brachii|triceps brachii|coracobrachialis',name):weight=ease((along+.008)/.13)
   else:
    weight=ease((v[:,0]-(self.pivot[0]-.045))/.080)*ease((along+.035)/.085)
    if 'latissimus' in name:weight*=ease((.18-np.linalg.norm(v-self.pivot,axis=1))/.12)
   weights.append(weight)
  self.sw=np.concatenate(weights).astype('f4')
  self.deltoid_center=np.concatenate([p['v'] for p in self.delts]).mean(0)
  # Wrist cuff: external force at a precise point without pretending the open
  # atlas hand grasps a dumbbell. Both comparisons use an identical 49.05 N load.
  self.cuff=line_mesh(self.wrist-axis*.024,self.wrist+axis*.024,.030,(.15,.22,.28));self.cuff.GetProperty().SetSpecular(.65);self.cuff.GetProperty().SetSpecularPower(65);self.r.AddActor(self.cuff)
  self.load=[]
  # Compact steel load suspended from the wrist cuff, keeping the open atlas hand anatomically honest.
  for a,b,r,col in [((0,-.013,0),(0,-.052,0),.006,(.26,.32,.38)),((0,-.048,0),(0,-.061,0),.021,(.38,.43,.47)),((0,-.061,0),(0,-.115,0),.041,(.105,.13,.16)),((0,-.062,0),(0,-.071,0),.043,(.30,.35,.40)),((0,-.107,0),(0,-.116,0),.043,(.30,.35,.40))]:
   ob=line_mesh(a,b,r,col);ob.GetProperty().SetSpecular(.68);ob.GetProperty().SetSpecularPower(55);self.r.AddActor(ob);self.load.append(ob)
  self.pulley=[]
  for a,b,r,col in [((0,0,-.014),(0,0,.014),.039,(.16,.22,.28)),((0,0,.014),(0,0,.020),.033,(.36,.41,.46)),((0,0,.020),(0,0,.024),.017,(.09,.12,.15)),((0,0,.024),(0,0,.028),.008,(.61,.70,.74))]:
   ob=line_mesh(a,b,r,col);ob.GetProperty().SetSpecular(.6);self.r.AddActor(ob);self.pulley.append(ob)
  self.grab=vtk.vtkWindowToImageFilter();self.grab.SetInput(self.win);self.grab.ReadFrontBufferOff();self.grab.SetInputBufferTypeToRGB();self.last_key=None;self.last_result=None
 def project(self,p):
  self.r.SetWorldPoint(*map(float,p),1);self.r.WorldToDisplay();x,y,_=self.r.GetDisplayPoint();return np.array([x,H-1-y])
 def render(self,degree,zoom,orbit,cable=False):
  signature=(round(float(degree),5),round(float(zoom),5),round(float(orbit),5),cable)
  if signature==self.last_key:return self.last_result[0].copy(),self.last_result[1].copy()
  d=math.radians(degree)-self.base;c,s=math.cos(d),math.sin(d);R=np.array([[c,-s,0],[s,c,0],[0,0,1]],dtype='f4');T=self.pivot-R@self.pivot
  tr=vtk.vtkTransform();m=vtk.vtkMatrix4x4()
  for i in range(3):
   for j in range(3):m.SetElement(i,j,float(R[i,j]))
   m.SetElement(i,3,float(T[i]))
  tr.SetMatrix(m);self.arm.SetUserTransform(tr);self.cuff.SetUserTransform(tr)
  ang=d*self.sw;co=np.cos(ang);si=np.sin(ang);v=self.sv-self.pivot
  newv=v.copy();newv[:,0]=co*v[:,0]-si*v[:,1];newv[:,1]=si*v[:,0]+co*v[:,1];newv+=self.pivot
  newn=self.sn.copy();newn[:,0]=co*self.sn[:,0]-si*self.sn[:,1];newn[:,1]=si*self.sn[:,0]+co*self.sn[:,1];newn/=np.maximum(np.linalg.norm(newn,axis=1,keepdims=True),1e-7)
  vtk_to_numpy(self.softmesh.GetPoints().GetData())[:]=newv;vtk_to_numpy(self.softmesh.GetPointData().GetNormals())[:]=newn;self.softmesh.GetPoints().Modified();self.softmesh.GetPointData().GetNormals().Modified();self.softmesh.Modified()
  wrist=R@self.wrist+T
  anchor=self.pivot+np.array([-.14,-.64,wrist[2]-self.pivot[2]])
  for group,pos,show in [(self.load,wrist,not cable),(self.pulley,anchor,cable)]:
   translation=vtk.vtkTransform();translation.Translate(*map(float,pos))
   for ob in group:ob.SetUserTransform(translation);ob.SetVisibility(show)
  u=ease((degree-self.low)/(90-self.low));center=self.pivot+np.array([(.075+.19*u)*zoom,-.16*zoom,0]);cam=self.r.GetActiveCamera();cam.SetFocalPoint(*center);cam.SetPosition(*(center+np.array([math.sin(orbit)*2,0,math.cos(orbit)*2])));cam.SetParallelScale(.83*zoom)
  self.win.Render();self.grab.Modified();self.grab.Update();im=vtk_to_numpy(self.grab.GetOutput().GetPointData().GetScalars()).reshape(H,W,3)[::-1].copy()
  wrist=R@self.wrist+T
  self.last_key=signature;self.last_result=(im.copy(),wrist.copy())
  return im,wrist

def line(im,a,b,c,w=2):cv2.line(im,tuple(np.round(a).astype(int)),tuple(np.round(b).astype(int)),c,w,cv2.LINE_AA)
def dash(im,a,b,c,w=2):
 a,b=np.array(a),np.array(b);d=b-a;length=np.linalg.norm(d)
 if length<1:return
 for q in np.arange(0,length,13):line(im,a+d*q/length,a+d*min(q+7,length)/length,c,w)
def dot(im,p,r,c):cv2.circle(im,tuple(np.round(p).astype(int)),r,c,-1,cv2.LINE_AA)
def arrow(im,a,b,c):
 a,b=np.array(a),np.array(b);d=b-a;ln=np.linalg.norm(d)
 if ln<1:return
 u=d/ln;n=np.array([-u[1],u[0]]);line(im,a,b-u*9,c,5);pts=np.array([b,b-u*17+n*8,b-u*17-n*8]);cv2.fillConvexPoly(im,np.round(pts).astype('i4'),c,cv2.LINE_AA)
def force(st,w,cable):
 p=st.pivot;r=w-p;anchor=p+np.array([-.14,-.64,r[2]]);d=anchor-w if cable else np.array([0.,-1.,0.]);d=d/np.linalg.norm(d);foot=w+d*np.dot(p-w,d);torque=49.05*abs(np.cross(r,d)[2]);return d,foot,torque,anchor

def frame(st,i):
 t=i/FPS;low=st.low;degree=key(t,[(0,low),(4.5,low),(6,low),(11.5,90),(14,90),(17,low),(19,low),(24,90),(26,90),(29.7,low),(30,low)])
 u=ease((degree-low)/(90-low));z=key(t,[(0,.43),(1.4,.48),(4,.85),(30,.85)])+.18*u
 orbit=math.radians(key(t,[(0,-22),(1.5,-10),(4,0),(30,0)]));cable=t>=15.5;compare=t>=25.5;im,w=st.render(degree,z,orbit,cable)
 d,foot,tau,anchor=force(st,w,cable);col=CYAN if cable else GOLD
 # Vignette and continuous editorial typography, without panels or dashboard clutter.
 yy,xx=np.ogrid[:H,:W];mask=(1-.20*((xx-W/2)/(W/2))**2-.10*((yy-H/2)/(H/2))**2);im=(im*mask[...,None]).clip(0,255).astype('u1')
 # Darken the typography zones with smoothly feathered gradients, never replace the anatomy.
 top=st.project(st.pivot+np.array([0,.12,0]))[1];floor=st.project(st.pivot+np.array([0,-.66,0]))[1]
 v=np.arange(H);shade=np.minimum(ease((v-top+32)/90),ease((min(1170,floor+65)-v)/165))
 # Blend into an unbroken deep-blue studio, not black rectangles.
 studio=np.array([8,13,20],dtype='f4');im=(im*shade[:,None,None]+studio[None,None,:]*(1-shade[:,None,None])).astype('u1')
 if t<3.8:
  title=('WHY LATERAL RAISES','GET HARDER');sub='It is not the weight. It is the leverage.'
  c=st.project(st.deltoid_center);dot(im,c,5,GOLD);leader=c+np.array([100,-53]);line(im,c,leader,GOLD,2)
 elif t<6:title=('AT THE BOTTOM','A SHORT LEVER');sub='Gravity acts close to the shoulder.'
 elif t<11.5:title=('AS THE ARM RISES','THE LEVER GROWS');sub='The same 5 kg load creates more torque.'
 elif t<15.5:title=('AT SHOULDER HEIGHT','THE LONGEST LEVER');sub='The gravitational moment arm peaks.'
 elif t<19:title=('NOW ADD A CABLE','CHANGE THE PULL');sub='A low pulley changes the line of force.'
 elif t<25.5:title=('SAME FORCE','A DIFFERENT CURVE');sub='The pulley position shapes resistance.'
 else:title=('CHANGE THE LEVER','CHANGE THE LOAD');sub='The external torque depends on geometry.'
 if t>=3.8:
  sp,wp,fp=st.project(st.pivot),st.project(w),st.project(foot);end=st.project(w+d*.19)
  if cable:line(im,wp,st.project(anchor),(94,189,207),3);dot(im,st.project(anchor),5,CYAN)
  if not cable and 6<t<11.5:
   # Trace the trajectory of the cuff as the horizontal lever increases.
   arc=[]
   for q in np.linspace(low,degree,35):
    th=math.radians(q)-st.base;rr=st.r0;arc.append(st.project(st.pivot+np.array([math.cos(th)*rr[0]-math.sin(th)*rr[1],math.sin(th)*rr[0]+math.cos(th)*rr[1],rr[2]])))
   cv2.polylines(im,[np.round(arc).astype('i4')],False,(66,112,123),2,cv2.LINE_AA)
  dash(im,st.project(w-d*.30),st.project(w+d*.35),(92,129,148),2);dash(im,sp,fp,GOLD,4);arrow(im,wp,end,col);dot(im,sp,9,GOLD);dot(im,sp,4,WHITE);dot(im,wp,5,col)
  if compare:
   dd,ff,tt,_=force(st,w,False);dash(im,sp,st.project(ff),GOLD,2);arrow(im,wp,st.project(w+dd*.19),GOLD)
 pil=Image.fromarray(im);draw=ImageDraw.Draw(pil)
 def text(x,y,s,size,col=WHITE,b=True,anchor='lt'):draw.text((x,y),s,font=font(size,b),fill=col,anchor=anchor,stroke_width=0)
 text(40,47,'MOTION SCIENCE  /  03',18,MUTED);text(40,88,title[0],39);text(40,137,title[1],44,col);text(40,195,sub,22,WHITE,False)
 if t<3.8:
  text(40,1045,'DELTOID',46,GOLD);text(40,1104,'The muscle that helps lift the arm.',23,WHITE,False)
 else:
  if np.linalg.norm(sp-fp)>145 and not cable:
   mid=(sp+fp)/2;text(int(mid[0]),int(mid[1]-38),f'LEVER  {np.linalg.norm(st.pivot-foot):.2f} m',17,GOLD,True,'mt')
  text(40,1038,'EXTERNAL SHOULDER TORQUE',17,MUTED);text(40,1068,f'{tau:04.1f}',69,col);text(224,1104,'N·m',25,WHITE);text(680,1067,f'{degree:.0f}°',42,WHITE,True,'rt');text(680,1121,'ARM ANGLE',17,MUTED,True,'rt')
  if compare:
   _,_,dumb,_=force(st,w,False);text(40,1162,f'GRAVITY  {dumb:.1f} N·m',21,GOLD);text(680,1162,f'CABLE  {tau:.1f} N·m',21,CYAN,True,'rt')
  else:text(40,1162,'49 N at wrist • arm weight excluded',21,MUTED,False)
  if cable:
   ap=st.project(anchor);text(int(np.clip(ap[0]+37,28,560)),int(np.clip(ap[1]-14,250,1010)),'LOW PULLEY',16,CYAN)
  else:
   wp=st.project(w);text(int(np.clip(wp[0]+39,40,630)),int(np.clip(wp[1]+45,230,1010)),'5 kg',20,GOLD)
 text(40,1214,'Illustrative fixed-shoulder motion',15,MUTED,False);text(40,1241,'Écorché / BodyParts3D / Z-Anatomy · CC BY-SA 4.0',15,MUTED,False)
 draw.rectangle((0,H-4,W,H),fill=(34,55,68));draw.rectangle((0,H-4,int(W*(i+1)/(FPS*DURATION)),H),fill=col)
 return np.asarray(pil)

def audio(path):
 # Original 120 BPM cue-driven score; no sampled music.
 sr=48000;n=sr*DURATION;t=np.arange(n)/sr;mix=np.zeros((n,2),dtype='f4');rng=np.random.default_rng(20261202)
 def add(at,x,pan=0):
  i=int(round(at*sr));l=min(len(x),n-i)
  if l<=0:return
  mix[i:i+l,0]+=x[:l]*math.sqrt((1-pan)/2);mix[i:i+l,1]+=x[:l]*math.sqrt((1+pan)/2)
 for b in range(60):
  at=b*.5;tt=np.arange(int(.4*sr))/sr;kick=np.sin(2*np.pi*(46*tt+2.7*(1-np.exp(-tt*35))))*np.exp(-tt*11);add(at,kick*.25*(.72 if b<8 else 1))
  note=[45,45,48,43][(b//8)%4];f=440*2**((note-69)/12);add(at,(np.sin(2*np.pi*f*tt)+.18*np.sin(4*np.pi*f*tt))*np.exp(-tt*7)*np.minimum(1,tt*200)*.10,(-1)**b*.18)
  h=np.arange(int(.07*sr))/sr;noise=rng.normal(0,1,len(h));noise=np.r_[0,np.diff(noise)];add(at+.25,noise*np.exp(-h*65)*.019,(-1)**b*.5)
 for b in range(120):
  at=b*.25;tt=np.arange(int(.31*sr))/sr;f=440*2**(([69,76,72,81,69,76,74,79][b%8]-69)/12);tone=np.sin(2*np.pi*f*tt)+.21*np.sin(2*np.pi*f*2.01*tt);add(at,tone*np.exp(-tt*14)*np.minimum(1,tt*400)*(.034 if b<20 else .06),(-1)**b*.45)
 for at in (0,3.8,6,11.5,15.5,19,24,25.5,29.7):
  tt=np.arange(int(.6*sr))/sr;env=np.exp(-tt*8)*np.minimum(1,tt*900);hit=np.sin(2*np.pi*(52*tt+7*(1-np.exp(-tt*24))))*.18+np.sin(2*np.pi*950*tt)*.043+rng.normal(0,.075,len(tt))*np.exp(-tt*18);add(at,hit*env)
  if at>.3:
   q=np.arange(int(.28*sr))/sr;add(at-.28,np.sin(2*np.pi*(140*q+520*q*q))*np.sin(np.pi*q/.28)**2*.065,.2)
 mix*=np.minimum(1,t/.09)[:,None]*np.minimum(1,(DURATION-t)/.24)[:,None];mix=np.tanh(mix*1.35)*.83
 with wave.open(str(path),'wb') as f:f.setnchannels(2);f.setsampwidth(2);f.setframerate(sr);f.writeframes((mix*32767).astype('<i2').tobytes())

def main():
 st=Studio();sample=[15,150,275,375,500,680,820];thumbs=[]
 for i in sample:
  im=frame(st,i);thumbs.append(cv2.resize(im,(216,384)));Image.fromarray(im).save(OUT/f'frame-{i:03}.jpg',quality=92)
 Image.fromarray(np.concatenate(thumbs,axis=1)).save(OUT/'review.jpg',quality=93)
 meta={'model_sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'static_meshes':len(st.static),'moving_meshes':len(st.rigid),'deforming_meshes':len(st.soft),'deltoid_meshes':len(st.delts),'side':st.side,'initial_angle':st.low,'reference_wrist_radius':float(np.linalg.norm(st.r0))};(OUT/'atlas-qa.json').write_text(json.dumps(meta,indent=2));print(meta,flush=True)
 if os.getenv('PREVIEW_ONLY')=='1':return
 a=OUT/'score.wav';audio(a);dst=OUT/'lateral-raises-anatomy.mp4'
 p=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-threads','2','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-i',str(a),'-map','0:v','-map','1:a','-filter_threads','2','-vf','scale=1080:1920:flags=lanczos','-c:v','libx264','-threads','3','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-c:a','aac','-b:a','224k','-af','loudnorm=I=-14.2:TP=-2.0:LRA=8,aresample=48000,alimiter=limit=0.76:level=false','-map_metadata','-1','-movflags','+faststart','-t','30',str(dst)],stdin=subprocess.PIPE)
 for i in range(900):
  p.stdin.write(frame(st,i).tobytes())
  if i%90==0:print('Rendered',i,flush=True)
 p.stdin.close();assert p.wait()==0
 subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(dst),'-f','null','-'],check=True)
 print('Full decode passed',flush=True)
if __name__=='__main__':main()