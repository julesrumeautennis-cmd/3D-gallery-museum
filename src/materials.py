from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageFilter
W=Path(__file__).resolve().parents[1]/"build"
RNG=np.random.default_rng(1918)
def color_noise(h,w):
 a=RNG.normal(0,1,(h,w)).astype('float32')
 for sz,k in [(12,1.35),(33,.95),(135,.7)]:
  a+=cv2.resize(RNG.normal(0,1,(sz,sz)).astype('float32'),(w,h),interpolation=cv2.INTER_CUBIC)*k
 return a
def save(name, rgb,quality=92):
 Image.fromarray(np.uint8(np.clip(rgb,0,255))).save(W/(name+'.jpg'),quality=quality,subsampling=0)
def paint_floor(room,rx,rz):
 h=1300;w=int(h*rx/rz)
 y,x=np.mgrid[:h,:w].astype('float32')
 x=((x+.5)/w*2-1)*rx;y=((y+.5)/h*2-1)*rz
 e=np.sqrt((x/rx)**2+(y/rz)**2);r=np.sqrt((x/(rx*.67))**2+(y/(rz*.45))**2)
 # Broad skylight, the grey oval inset and contact shadows beneath the ring bench.
 illum=8*(1-np.minimum(e,1)**2)-5*np.exp(-np.maximum(0,1-e)*rz/.20) + 2.6*np.sin(.23*x-.35*y)
 n=color_noise(h,w);p=Image.open(W/'floorref.jpg').convert('L')
 grain=np.asarray(p,dtype='float32');grain-=cv2.GaussianBlur(grain,(0,0),10)
 grain=np.tile(grain,(int(h/512)+1,int(w/512)+1))[:h,:w]
 mineral=0.55*n+grain*.48
 slab=np.maximum(0,1-np.abs((x+1.2)%2.55-1.275)/.009)+np.maximum(0,1-np.abs((y+.3)%2.55-1.275)/.008)
 outer=np.array([206,202,195],dtype='float32')+(illum+mineral-4*slab)[:,:,None]
 # Slightly mottled stone, a smooth transition at the oval joint.
 base=np.array([176,174,174],dtype='float32')+(illum+mineral*1.25+color_noise(h,w)*.42)[:,:,None]
 bx=rx*.39;bz=.98
 dist=np.sqrt(np.maximum(0,np.abs(x)-(bx-bz))**2+y*y)
 soft=np.exp(-(dist/(bz*1.45))**3)*23 + np.exp(-((dist-(bz-.19))/.45)**2)*25
 legs=[(u,v) for u in np.linspace(-(bx-bz),bx-bz,7) for v in [-bz+.18,bz-.18]]
 legs += [(sg*(bx-bz)+(bz-.2)*np.cos(t),(bz-.2)*np.sin(t)) for sg in [-1,1] for t in ([0] if sg==1 else [np.pi])]
 for sign in [-1,1]:
  for t in [-.88,0,.88]:legs.append((sign*((bx-bz)+.795*np.cos(t)),.795*np.sin(t)))
 for a,b in legs:soft+=31*np.exp(-((x-a)**2+(y-b)**2)/.021)+14*np.exp(-((x-a+.07)**2+(y-b-.04)**2)/.072)
 base-=soft[:,:,None]
 mask=np.clip((1-r)*w*.65+.5,0,1)[...,None] if room!=2 else 0
 save(f'floor{room}',outer*(1-mask)+base*mask)
for i,(a,b) in enumerate([(10.72,6.6),(12.6,6.6),(3.8,5.05)]):paint_floor(i,a,b)
for name,col,noise in [('plaster',(225,222,216),.38),('stone',(203,192,174),1.1),('oak',(120,112,105),1.3)]:
 h=w=512;n=color_noise(h,w)
 if name=='oak':
  y,x=np.mgrid[:h,:w];n=n*.5+np.sin(y*.75+.5*np.sin(x/75)+.45*np.sin(y/13))*1.0+cv2.resize(RNG.normal(0,1,(400,5)).astype('float32'),(w,h),interpolation=cv2.INTER_CUBIC)
 save(name,np.array(col)+(n*noise)[:,:,None])
# Textures on the curved canvases preserve the whole photographed paintings.
for i in range(8):
 p=W.parent/'assets'/f'art{i}.source'
 alt=W/'matin-hd.jpg'
 if i==5 and alt.exists():p=alt
 im=Image.open(p).convert('RGB')
 if i==5 and p.name=='matin-hd.jpg':im=im.crop((38,17,im.width-52,im.height-9))
 if i==5 and p.suffix=='.source':im=im.crop((2,2,im.width-2,im.height-2))
 im.thumbnail((7000,2450),Image.Resampling.LANCZOS)
 im.save(W/f'canvas{i}.jpg',quality=89,subsampling=1,optimize=True)
