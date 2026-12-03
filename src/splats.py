from pathlib import Path
import pickle, gzip, struct, numpy as np
from scipy.spatial.transform import Rotation
from PIL import Image
W=Path(__file__).resolve().parents[1]/"build";O=W.parent/'outputs'
parts,defs=pickle.loads((W/'surfaces.pkl').read_bytes());groups=[[],[],[],[],[]]
def pack(p,uv,color,step,tex):
 # Insert a regular sampling grid inside each individual mesh interval.
 # A common interval count along shared edges leaves no cracks.
 di=np.linalg.norm(np.diff(p,axis=1),axis=-1).max(axis=0)
 dj=np.linalg.norm(np.diff(p,axis=0),axis=-1).max(axis=1)
 ni=np.maximum(1,np.ceil(di/step).astype(int));nj=np.maximum(1,np.ceil(dj/step).astype(int))
 def axis(n):
  ii=np.repeat(np.arange(len(n)),n);s=np.r_[0,np.cumsum(n[:-1])];u=(np.arange(len(ii))-s[ii]+.5)/n[ii]
  return ii,u
 i,fu=axis(ni);jj,fv=axis(nj);u=fu[None,:,None]
 for row in range(0,len(jj),max(1,85000//len(i))):
  count=max(1,85000//len(i));j=jj[row:row+count,None];v=fv[row:row+count,None,None]
  def sample(a):
   top=a[j,i]*(1-u)+a[j,i+1]*u;bot=a[j+1,i]*(1-u)+a[j+1,i+1]*u
   return (top*(1-v)+bot*v).reshape(-1,a.shape[-1])
  xyz=sample(p);rgb=sample(color);st=sample(uv)
  du=((1-v)*(p[j,i+1]-p[j,i])+v*(p[j+1,i+1]-p[j+1,i]))/ni[i][None,:,None]
  dv=((1-u)*(p[j+1,i]-p[j,i])+u*(p[j+1,i+1]-p[j,i+1]))/nj[j][...,None]
  U=du.reshape(-1,3);V=dv.reshape(-1,3);N=np.cross(U,V);area=np.linalg.norm(N,axis=1)
  ok=area>1e-9
  if not ok.any():continue
  U,V,N,xyz,rgb,st=U[ok],V[ok],N[ok],xyz[ok],rgb[ok],st[ok]
  N/=area[ok,None];dU=np.linalg.norm(U,axis=-1);A=U/dU[:,None];B=np.cross(N,A)
  vx=(A*V).sum(1);vy=(B*V).sum(1)
  c11=dU*dU+vx*vx;c22=vy*vy;c12=vx*vy
  ang=.5*np.arctan2(2*c12,c11-c22)
  diff=np.hypot(c11-c22,2*c12)
  s1=np.sqrt(np.maximum((c11+c22+diff)/2,1e-8));s2=np.sqrt(np.maximum((c11+c22-diff)/2,1e-8))
  X=np.cos(ang)[:,None]*A+np.sin(ang)[:,None]*B;Y=np.cross(N,X)
  q=Rotation.from_matrix(np.stack([X,Y,N],axis=-1)).as_quat()
  # V3 smallest-three quaternion packing, in (x,y,z,w) order.
  dominant=np.argmax(np.abs(q),axis=1);neg=q[np.arange(len(q)),dominant]<0;q[neg]*=-1
  remaining=q[np.indices(q.shape)[1]!=dominant[:,None]].reshape(-1,3)
  magnitude=np.round(np.clip(np.abs(remaining)*np.sqrt(2),0,1)*511).astype('uint32')
  slots=magnitude|((remaining<0).astype('uint32')<<9)
  rot=((dominant.astype('uint32')<<30)|(slots[:,0]<<20)|(slots[:,1]<<10)|slots[:,2]).astype('<u4').tobytes()
  if tex.ndim==3:
   ht,wt=tex.shape[:2];rgb*=tex[(np.floor(st[:,1]*ht).astype(int)%ht),(np.floor(st[:,0]*wt).astype(int)%wt)]/255.
  else:rgb*=tex/255.
  rgb=np.clip(rgb,0,1)
  scale=np.stack([s1*.77,s2*.77,np.clip(s2*.055,.00018,.003)],axis=1)
  pos=np.round(xyz*4096).astype('<i4').view(np.uint8).reshape(-1,3,4)[:,:,:3].tobytes()
  colors=np.round(((rgb-.5)/.28209479177*.15+.5)*255).clip(0,255).astype('uint8').tobytes()
  scales=np.round((np.log(scale)+10)*16).clip(0,255).astype('uint8').tobytes()
  for out,item in zip(groups,[pos,bytes([251])*len(xyz),colors,scales,rot]):out.append(item)
for (name,mat),pieces in parts.items():
 val=defs[mat];tex=np.asarray(Image.open(W/(val+'.jpg')).convert('RGB')) if isinstance(val,str) else np.array(val)
 for p,uv,c,s in pieces:pack(p,uv,np.minimum(c,1),.0086 if mat.startswith('art') else s,tex)
n=sum(map(len,groups[1]));header=struct.pack('<III4B',0x5053474e,3,n,0,12,0,0)
with gzip.open(O/'Les-Nympheas.spz','wb',compresslevel=6) as f:
 f.write(header)
 for group in groups:
  for chunk in group:f.write(chunk)
print('SPZ',n,'gaussians,', (O/'Les-Nympheas.spz').stat().st_size,'bytes',flush=True)

# Keep the photographic attribution with the standalone SPZ in its gzip comment field.
file = O / 'Les-Nympheas.spz'
payload = bytearray(file.read_bytes())
offset = 10
if payload[3] & 8:
 offset = payload.index(0, offset) + 1
payload[3] |= 16
payload[offset:offset] = (b'Les Nympheas, Claude Monet, Musee de l Orangerie. Reconstruction. Room photographs: Brady Brenot (CC BY-SA 4.0), Wikimedia Commons; derived floor texture and Morning with Willows, same license. Seven other paintings: Google Art Project via Wikimedia Commons. Sources in the companion HTML. https://creativecommons.org/licenses/by-sa/4.0/\0')
file.write_bytes(payload)
