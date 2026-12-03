from pathlib import Path
import math, json, struct, collections, io, pickle
import numpy as np
from PIL import Image
W=Path(__file__).resolve().parents[1]/"build"; OUT=W.parent/'outputs'
pi=np.pi; tau=2*pi
def srgb(rgb):
 a=np.clip(np.asarray(rgb)/255,0,1)
 return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
class Ring:
 def __init__(self,x,a,b,angles):
  self.x=x;self.a=a;self.b=b;self.t=np.linspace(0,tau,20001)
  self.ds=np.r_[0,np.cumsum(np.hypot(np.diff(a*np.cos(self.t)),np.diff(b*np.sin(self.t))))]
  self.per=self.ds[-1];self.doors=self.arc(np.array(angles))
 def arc(self,t):return np.interp(np.mod(t,tau),self.t,self.ds)
 def point(self,s,y,off=0):
  t=np.interp(np.mod(s,self.per),self.ds,self.t)
  nx,nz=np.cos(t)/self.a,np.sin(t)/self.b
  n=np.hypot(nx,nz)
  x=self.x+self.a*np.cos(t)-off*nx/n;z=self.b*np.sin(t)-off*nz/n
  return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
rooms=[Ring(0,10.72,6.6,[.80,pi-.77,pi+.77,tau-.8]),Ring(24,12.6,6.6,[pi-.78,pi+.78]),Ring(-15.8,3.8,5.05,[.81,tau-.81])]
widths=[6,12.75,8.5,12.75,8.5,12.75,17,12.75]
titles=['Soleil couchant','Les Nuages','Reflets verts','Matin','Reflets d’arbres','Le Matin aux saules','Les Deux Saules','Le Matin clair aux saules']
cards=[]; corridors=[];parts=collections.defaultdict(list)
def grid(u,v):return np.meshgrid(np.asarray(u),np.asarray(v))
def surf(key,pos,uv=None,col=None,step=.07):
 p=np.array(pos,np.float32);h,w,_=p.shape
 if uv is None:uv=np.stack(grid(np.linspace(0,1,w),np.linspace(0,1,h)),axis=-1)
 c=np.ones((h,w,3)) if col is None else np.broadcast_to(np.asarray(col),p.shape)
 parts[key].append((p,np.array(uv,np.float32),np.array(c,np.float32),step))
def normcol(v):
 return np.broadcast_to(np.asarray(v)[...,None],np.shape(v)+(3,))
def domwall(r,name,start,end):
 us=list(np.linspace(start,end,max(3,int((end-start)/.18)+1)))
 mid=next((k for k in r.doors if abs(k-(start+end)/2)<.001),None)
 if mid is not None:us=list(mid+.82*np.sin(np.linspace(-pi/2,pi/2,40)))
 s,v=grid(us,np.linspace(0,1,13))
 base=0 if mid is None else 2.45+np.sqrt(np.maximum(0,.82**2-(s-mid)**2))
 y=base+(3.68-base)*v
 p=r.point(s,y)
 val=.98+.048*np.sin((y-.55)*.95)-.095*np.exp(-y/.2)-.04*np.exp(-((y-3.4)/.32)**2)+.012*np.sin(s*.34+1)
 surf((name,'plaster'),p,np.stack([s/1.4,-y/1.4],axis=-1),normcol(val),.065)
def strip(r,key,s0,s1,prof,step=.06,repeat=1):
 s,v=grid(np.linspace(s0,s1,max(3,int((s1-s0)/.16)+1)),np.arange(len(prof)))
 a=np.array(prof); j=v.astype(int);y=a[j,0];offset=a[j,1]
 uv=np.stack([s/repeat,-(y+offset)/repeat],axis=-1)
 surf(key,r.point(s,y,offset),uv,normcol(a[j,2]),step)
def pipe(a,b,rad,key,col=(1,1,1),segments=10):
 a,b=np.asarray(a),np.asarray(b);axis=b-a;axis=axis/np.linalg.norm(axis)
 other=np.cross(axis,[1.,0,0] if abs(axis[0])<.9 else [0.,0,1.]);other/=np.linalg.norm(other);third=np.cross(axis,other)
 t,v=grid(np.linspace(0,tau,segments+1),[0,1])
 p=a+(b-a)*v[...,None]+rad*(np.cos(t)[...,None]*other+np.sin(t)[...,None]*third)
 shade=.70+.24*((np.cos(t)*other[1]+np.sin(t)*third[1]+1)/2)+.10*np.cos(t-.6)**6
 surf(key,p,col=normcol(shade)*col,step=max(.014,min(.055,rad*1.2)))
def ring_cap(r,room_id):
 s,k=grid(np.linspace(0,r.per,193),np.linspace(0,1,17));t=np.interp(s,r.ds,r.t)
 x=r.a*np.cos(t)*k;z=r.b*np.sin(t)*k
 surf((f'Sol {room_id}',f'floor{room_id}'),np.stack([x+r.x,k*0,z],axis=-1),np.stack([.5+x/(2*r.a),.5+z/(2*r.b)],axis=-1),step=.07)
def corona(r,name,small):
 # A plaster cove curves inward around the stretched translucent diffuser.
 y0=3.68;depth=.84 if not small else .50
 phi=np.linspace(0,pi/2,28);prof=[(y0+.74*np.sin(t),depth*(1-np.cos(t)),.975-.36*np.sin(t)**.72) for t in phi]
 strip(r,(name,'plaster'),0,r.per,prof,step=.075)
 strip(r,(name,'lip'),0,r.per,[(4.40,depth,.70),(4.44,depth+.04,.78),(4.48,depth+.09,.90)],.055)
 s,k=grid(np.linspace(0,tau,185),np.linspace(0,1,33))
 x=(r.a-depth-.045)*np.cos(s)*k;z=(r.b-depth-.045)*np.sin(s)*k
 y=4.455+.17*(1-k*k)
 bright=.988-.063*k**4+.01*np.cos(s-1.6)*k+.012*np.exp(-(x*x+z*z)/12)
 surf((name,'scrim'),np.stack([x+r.x,y,z],axis=-1),col=normcol(bright),step=.105)
 # Faint seams across the luminous cloth. Cut to the oval.
 for xx in np.arange(-r.a+2,r.a-1,2.35):
  zr=(r.b-depth-.05)*np.sqrt(max(0,1-(xx/(r.a-depth-.045))**2))
  z,u=grid(np.linspace(-zr,zr,42),[-.006,.006]);x=0*z+xx+u
  rr=(x/(r.a-depth-.045))**2+(z/(r.b-depth-.045))**2
  surf((name,'seam'),np.stack([x+r.x,4.451+.17*(1-rr),z],axis=-1),step=.085)
 if small:return
 # Shallow round fixtures visible through the luminous ceiling.
 for xx in (-r.a*.48,r.a*.48):
  a,rad=grid(np.linspace(0,tau,42),[0,.185,.196,.205])
  px=xx+np.cos(a)*rad;pz=np.sin(a)*rad
  e=(px/(r.a-depth-.045))**2+(pz/(r.b-depth-.045))**2
  surf((name,'lightcap'),np.stack([px+r.x,4.447+.17*(1-e),pz],-1),col=normcol(np.where(rad>.19,.974,1)),step=.044)
 for si in np.arange(.28,r.per,.63):
  p=r.point(si,3.964,.077);t=r.point(si+.01,3.964,.077)-p;t/=np.linalg.norm(t)
  a,b=grid(np.linspace(0,tau,14),[0,.026,.04])
  offset=t*np.cos(a)[...,None]*b[...,None]+np.array([0,1,0])*np.sin(a)[...,None]*b[...,None]
  surf((name,'vent'),p+offset,col=normcol(np.where(b<.03,.50,1.26)),step=.024)
 for si in np.arange(1.7,r.per,4.6):
  strip(r,(name,'grille'),si-.13,si+.13,[(3.77,.013,1),(3.79,.014,1)],.022)
def arch(r,name,center):
 # Profile of the limestone reveal, following the jambs and semicircular head.
 angles=np.linspace(pi,0,50)
 def border(rad):
  ss=np.r_[center-rad,center-rad+0*rad,center+rad*np.cos(angles),center+rad,center+rad]
  yy=np.r_[0,.31,2.45+rad*np.sin(angles),.31,0];return ss,yy
 profile=[(.82,-.27,.73),(.82,.021,.88),(.845,.059,.99),(.864,.051,.89),(.895,.098,.98),(.921,.073,.92),(.946,.095,1.02),(1.045,.090,1.03),(1.061,.042,.96),(1.072,.025,1.0)]
 ps=[];colors=[];uv=[]
 for rad,d,c in profile:
  s,y=border(rad);ps.append(r.point(s,y,d));colors.append(normcol(np.full(len(s),c))*np.where(y[:,None]<.32,.89,1));uv.append(np.stack([s,-y],axis=-1))
 surf((name,'stone'),ps,uv,colors,.04)
 # Barely visible voussoir joints, in the natural limestone band.
 for t in np.arange(1,10)*pi/10:
  a,b=grid([t-.002,t+.002],[.92,1.044])
  surf((name,'joint'),r.point(center+b*np.cos(a),2.45+b*np.sin(a),.101),step=.04)
def exit_sign(r,name,s):
 # The exit sign is mounted just inside the arch on the vestibule side.
 def plate(a,b,y0,y1,d,mat):
  x,y=grid(s+np.array([a,b]),[y0,y1]);surf((name,mat),r.point(x,y,d),step=.021)
 plate(-.132,.132,3.075,3.187,-.14,'exitcase');plate(-.115,.115,3.085,3.17,-.133,'exitface')
 for a,b,y0,y1 in [(-.078,-.049,3.136,3.156),(-.085,-.065,3.111,3.140),(-.056,-.020,3.106,3.117),(.020,.075,3.127,3.141),(.049,.062,3.113,3.151)]:
  plate(a,b,y0,y1,-.130,'exitmark')
def bench(r,name):
 bx=r.a*.39;bz=.98;L=bx-bz
 def stadium(rad):
  a=np.linspace(-pi/2,pi/2,34);b=a+pi
  return np.r_[np.linspace(-L,L,35),L+rad*np.cos(a),np.linspace(L,-L,35),-L+rad*np.cos(b)],np.r_[np.full(35,-rad),rad*np.sin(a),np.full(35,rad),rad*np.sin(b)]
 prof=[(.52,.420,.55),(.51,.453,.81),(.515,.47,1.05),(.528,.477,1.13),(.96,.477,1.10),(.978,.469,1.05),(.983,.450,.76),(.975,.422,.64),(.52,.420,.58)]
 ps=[];cs=[];uu=[]
 for rad,y,cv in prof:
  x,z=stadium(rad)
  ps.append(np.stack([x+r.x,0*x+y,z],-1));cs.append(normcol(cv*(1+.035*np.sin(x*.42)-.02*z)));uu.append(np.stack([x/1.7,z/.72],-1))
 surf((name,'oak'),ps,uu,cs,step=.021)
 for x in np.linspace(-L,L,7):
  for z in [-.79,.79]:pipe((r.x+x,.006,z),(r.x+x,.427,z),.022,(name,'metal'))
 for sign in [-1,1]:
  for t in [-.88,0,.88]:
   x=r.x+sign*(L+.795*np.cos(t));z=.795*np.sin(t)
   pipe((x,.005,z),(x,.426,z),.021,(name,'metal'))
 for x in np.linspace(-L+.35,L-.35,4):
  for sg in [-1,1]:
   s,u=grid([x-.002,x+.002],[.53,.96]);surf((name,'darkwood'),np.stack([r.x+s,s*0+.478,u*sg],-1),step=.04)
def base_run(r,name,a,b):
 if b-a<.12:return
 strip(r,(name,'plaster'),a,b,[(0,.064,.75),(.03,.080,.84),(.12,.079,.92),(.135,.077,1.03),(.146,.037,1.04),(.165,.024,1),(.17,.004,.93)],.032)
 strip(r,(name,'plaster'),a,b,[(2.72,.004,.92),(2.745,.03,.88),(2.77,.038,1.02),(2.786,.014,.98),(2.817,.012,.95),(2.84,.050,.85),(2.865,.065,1.025),(2.89,.015,1.04),(2.902,.002,1)],.035)
def painting(r,name,i):
 s=r.arc([pi,1.5*pi,0,.5*pi][i%4]);L=widths[i];lo=s-L/2;hi=s+L/2
 # Continuous arc-length UVs keep physical widths uniform around the ellipse.
 u,v=grid(np.linspace(lo,hi,int(L/.12)+1),[.445,2.445])
 uv=np.stack([(u-lo)/L,(2.445-v)/2],-1)
 surf((titles[i],f'art{i}'),r.point(u,v,.044),uv,step=.011)
 for y,sg in [(.445,-1),(2.445,1)]:
  strip(r,(name,'gilt'),lo-.026,hi+.026,[(y+sg*d,o,c) for d,o,c in [(0,.046,.68),(.004,.056,.98),(.012,.063,1.12),(.019,.058,.92),(.023,.037,.67),(.026,.014,.57)]],.018)
 for ss,sg in [(lo,-1),(hi,1)]:
  u,y=grid(ss+sg*np.array([0,.005,.012,.019,.026]),[.423,2.467]);off=np.array([.047,.058,.063,.057,.016])
  surf((name,'gilt'),r.point(u,y,off),col=normcol(0*u+[.68,.96,1.11,.92,.62]),step=.019)
 # Thin white guard rail on discrete metal supports.
 strip(r,(name,'rail'),lo-.02,hi+.02,[(.274,.52,.70),(.284,.531,.94),(.294,.52,1.03)],.025)
 for ss in np.linspace(lo,hi,int(L/1.8)+1):pipe(r.point(ss,.005,.52),r.point(ss,.285,.52),.011,(name,'rail'))
 p=r.point(s,1.51,.055);point=r.point(s,1.58,2.85 if i%4 in [0,2] else 2.3)
 cards.append(dict(id=i,name=titles[i],room=i//4,width=L,center=p.tolist(),view=point.tolist()))
for ri,r in enumerate(rooms):
 name=['Salle I','Salle II','Vestibule'][ri];ring_cap(r,ri);corona(r,name,ri==2)
 bounds=[0,r.per]
 for s in r.doors:bounds.extend([s-.82,s+.82]);arch(r,name,s)
 if ri<2:
  for ss in r.doors:
   if r.point(ss,0)[0]<r.x:exit_sign(r,name,ss)
 b=sorted(bounds)
 for start,end in zip(b,b[1:]):
  domwall(r,name,start,end)
  if not any(abs((start+end)/2-d)<.01 for d in r.doors):
   left=0 if start==0 else .27;right=0 if end==r.per else .27
   base_run(r,name,start+left,end-right)
 if ri<2:
  bench(r,name)
  for i in range(ri*4,ri*4+4):painting(r,name,i)
def corridor(r0,s0,r1,s1):
 # Endpoints lie inside each wall opening. Blend two vestibule bends along the passage.
 def ends(r,s):return sorted([r.point(s-.819,0,-.255),r.point(s+.819,0,-.255)],key=lambda p:p[2])
 A,B=ends(r0,s0),ends(r1,s1)
 rails=[[],[]]; vs=np.linspace(0,1,37)
 for k in range(2):
  a,b=A[k],B[k]
  f=(r0.point(s0,0,-.36)-r0.point(s0,0,-.26))[[0,2]];f=f/np.linalg.norm(f)
  g=(r1.point(s1,0,-.36)-r1.point(s1,0,-.26))[[0,2]];g=g/np.linalg.norm(g)
  p=a[[0,2]];q=b[[0,2]];l=np.linalg.norm(p-q)*.31
  t=vs[:,None];rails[k]=(1-t)**3*p+3*(1-t)**2*t*(p+f*l)+3*(1-t)*t**2*(q+g*l)+t**3*q
 aa,bb=rails;delta=bb-aa
 for k,rail in enumerate(rails):
  t,y=grid(np.arange(len(vs)),np.linspace(0,2.46,10));p=rail[t.astype(int)]
  lum=(.69 if k==0 else .76)+.16*np.abs(2*vs-1)**1.4
  surf(('Passages','plaster'),np.stack([p[:,:,0],y,p[:,:,1]],-1),np.stack([t/7,-y],-1),normcol(lum*(.91+.07*np.sin(y))),.055)
 u,t=grid(np.arange(len(vs)),np.linspace(0,pi,30));us=u.astype(int)
 blend=(1-np.cos(t))*.5;pp=aa[us]+delta[us]*blend[...,None]
 surf(('Passages','plaster'),np.stack([pp[:,:,0],2.45+.822*np.sin(t),pp[:,:,1]],-1),col=normcol(.70+.15*np.abs(2*vs-1)),step=.065)
 u,v=grid(np.arange(len(vs)),[0,1]);us=u.astype(int);pp=aa[us]+delta[us]*v[...,None]
 surf(('Passages','passfloor'),np.stack([pp[:,:,0],v*0-.001,pp[:,:,1]],-1),col=normcol(.81+.17*np.abs(2*vs-1)),step=.06)
 # Include the door reveals in the walking polygon and floor to close the seam.
 for r,s,rail in [(r0,s0,A),(r1,s1,B)]:
  endsin=sorted([r.point(s-.819,0,.18),r.point(s+.819,0,.18)],key=lambda p:p[2])
  surf(('Passages','passfloor'),np.array([endsin,rail])-np.array([0,.002,0]),step=.05)
 in0=sorted([r0.point(s0-.78,0,.55)[[0,2]],r0.point(s0+.78,0,.55)[[0,2]]],key=lambda e:e[1])
 in1=sorted([r1.point(s1-.78,0,.55)[[0,2]],r1.point(s1+.78,0,.55)[[0,2]]],key=lambda e:e[1])
 corridors.append(np.vstack([in0[0],aa,in1[0],in1[1],bb[::-1],in0[1]]).tolist())
for sign in [-1,1]:
 corridor(rooms[0],rooms[0].arc(sign*.8),rooms[1],rooms[1].arc(pi-sign*.78))
 corridor(rooms[2],rooms[2].arc(sign*.81),rooms[0],rooms[0].arc(pi-sign*.77))
def export():
 defs=dict(plaster='plaster',stone='stone',oak='oak',lightcap=(255,253,246),exitcase=(121,138,113),exitface=(103,174,110),exitmark=(242,255,232),lip=(210,205,196),scrim=(249,249,248),seam=(235,235,234),vent=(88,83,75),grille=(146,139,128),joint=(170,161,146),metal=(105,100,96),darkwood=(66,59,54),gilt=(185,150,91),rail=(225,222,215),passfloor=(205,201,195))
 defs.update({f'floor{i}':f'floor{i}' for i in range(3)});defs.update({f'art{i}':f'canvas{i}' for i in range(8)})
 doc=dict(asset=dict(version='2.0',generator='Reconstitution des Nymphéas',copyright='Claude Monet · Reproductions et crédits dans la visite'),scene=0,scenes=[{'nodes':[]}],nodes=[],meshes=[],materials=[],bufferViews=[],accessors=[],images=[],textures=[],samplers=[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}],extensionsUsed=['KHR_materials_unlit'])
 doc['asset']['extras']={'attribution':'Claude Monet, Les Nymphéas, musée de l’Orangerie. Seven reproductions via Google Art Project. Le Matin aux saules rectified from Brady Brenot’s room II panorama. Floor texture derived from his room I photograph. Adaptations of those photographs: CC BY-SA 4.0.','photographs':['https://commons.wikimedia.org/wiki/File:Mus%C3%A9e_de_L%27Orangerie_Water_Lilies_Pano_2.jpg','https://commons.wikimedia.org/wiki/File:Mus%C3%A9e_de_L%27Orangerie_Water_Lilies_Room.jpg'],'license':'https://creativecommons.org/licenses/by-sa/4.0/','sources':json.loads((Path(__file__).parent/'sources.json').read_text())}
 buf=bytearray()
 def view(b,target=None):
  buf.extend(b'\0'*(-len(buf)%4));off=len(buf);buf.extend(b)
  d=dict(buffer=0,byteOffset=off,byteLength=len(b))
  if target:d['target']=target
  doc['bufferViews'].append(d);return len(doc['bufferViews'])-1
 def acc(a,k,target):
  floating=k not in ['SCALAR'];a=np.asarray(a,'<f4' if floating else '<u4');d=dict(bufferView=view(a.tobytes(),target),componentType=5126 if floating else 5125,count=len(a),type=k)
  if k=='VEC3':d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
  doc['accessors'].append(d);return len(doc['accessors'])-1
 mats={}
 for key,val in defs.items():
  pbr=dict(metallicFactor=0,roughnessFactor=.8)
  if isinstance(val,str):
   idx=len(doc['images']);doc['images'].append(dict(bufferView=view((W/(val+'.jpg')).read_bytes()),mimeType='image/jpeg',name=val))
   doc['textures'].append(dict(sampler=0,source=idx));pbr['baseColorTexture']={'index':idx}
  else:pbr['baseColorFactor']=[*srgb(val).tolist(),1]
  mats[key]=len(doc['materials']);doc['materials'].append(dict(name=key,pbrMetallicRoughness=pbr,doubleSided=True,extensions={'KHR_materials_unlit':{}}))
 for (name,mat),pieces in parts.items():
  pos=[];uv=[];colors=[];faces=[];vcount=0
  for p,tex,c,step in pieces:
   h,w=p.shape[:2];f=np.arange(h*w).reshape(h,w)+vcount;vcount+=h*w
   faces.append(np.stack([f[:-1,:-1],f[1:,:-1],f[:-1,1:],f[:-1,1:],f[1:,:-1],f[1:,1:]],axis=-1).reshape(-1))
   pos.append(p.reshape(-1,3));uv.append(tex.reshape(-1,2));colors.append(np.clip(c.reshape(-1,3),0,1.15)**2.2)
  # glTF normalized vertex colours cannot exceed one: brighter materials stay within display gamut.
  col=np.minimum(np.concatenate(colors),1)
  obj=dict(name=name+' · '+mat,primitives=[dict(attributes={'POSITION':acc(np.concatenate(pos),'VEC3',34962),'TEXCOORD_0':acc(np.concatenate(uv),'VEC2',34962),'COLOR_0':acc(col,'VEC3',34962)},indices=acc(np.concatenate(faces),'SCALAR',34963),material=mats[mat])])
  idx=len(doc['nodes']);doc['nodes'].append(dict(name=name,mesh=idx));doc['meshes'].append(obj);doc['scenes'][0]['nodes'].append(idx)
 # A first-person starting camera is available to 3D editors.
 cam=len(doc['nodes']);doc['nodes'].append(dict(name='Vue d’entrée',camera=0,translation=[3.6,1.59,-4.6],rotation=[float(np.cos(2.228/2)*np.sin(-.02/2)),float(np.sin(2.228/2)*np.cos(-.02/2)),float(-np.sin(2.228/2)*np.sin(-.02/2)),float(np.cos(2.228/2)*np.cos(-.02/2))]))
 doc['cameras']=[dict(type='perspective',perspective=dict(yfov=float(np.deg2rad(59)),znear=.04,zfar=150))];doc['scenes'][0]['nodes'].append(cam)
 buf.extend(b'\0'*(-len(buf)%4));doc['buffers']=[dict(byteLength=len(buf))]
 js=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode();js+=b' '*(-len(js)%4)
 blob=struct.pack('<III',0x46546c67,2,28+len(js)+len(buf))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(buf),0x004e4942)+buf
 (OUT/'Les-Nympheas.glb').write_bytes(blob)
 (W/'layout.json').write_text(json.dumps(dict(rooms=[dict(x=r.x,a=r.a,b=r.b) for r in rooms],corridors=corridors,works=cards),ensure_ascii=False))
 with open(W/'surfaces.pkl','wb') as f:pickle.dump((parts,defs),f)
 print('GLB',len(blob),'bytes,',len(parts),'draw groups')
export()
