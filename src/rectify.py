from pathlib import Path
import cv2, numpy as np
from scipy.optimize import least_squares
from PIL import Image
W=Path(__file__).resolve().parents[1]/"build"
assets=W.parent/'assets'
ref=cv2.imread(str(assets/'art5.source')); pano=cv2.imread(str(assets/'pano2full.jpg'))
h,w=pano.shape[:2];scl=4200/w
pr=cv2.resize(pano,(4200,round(h*scl)),interpolation=cv2.INTER_AREA)
# The wide photograph and the catalogue reproduction share the same painted details.
sift=cv2.SIFT_create(contrastThreshold=.012)
k1,d1=sift.detectAndCompute(cv2.cvtColor(ref,cv2.COLOR_BGR2GRAY),None)
k2,d2=sift.detectAndCompute(cv2.cvtColor(pr,cv2.COLOR_BGR2GRAY),None)
mm=cv2.BFMatcher().knnMatch(d1,d2,k=2)
m=[a for a,b in mm if a.distance<.76*b.distance]
x=np.float64([k1[a.queryIdx].pt for a in m]);y=np.float64([k2[a.trainIdx].pt for a in m])
print('matches',len(x),'median',np.median(y,axis=0))
xx=(x[:,0]/(ref.shape[1]-1)) *2-1;vv=(x[:,1]/(ref.shape[0]-1)) *2-1
def basis(x,v):
 return np.stack([np.ones_like(x),x,x**2,x**3,x**4,x**5,v,v*x,v*x*x,v*x**3,v*x**4,v*v],axis=-1)
A=basis(xx,vv)
def fit(Y):
 c=np.zeros(A.shape[1]);c[0]=np.median(Y)
 for loss,sc in [('soft_l1',5),('cauchy',1),('cauchy',.5)]:
  c=least_squares(lambda p:A@p-Y,c,loss=loss,f_scale=sc,max_nfev=160).x
 return c
c1,c2=fit(y[:,0]),fit(y[:,1]);er=np.sqrt((A@c1-y[:,0])**2+(A@c2-y[:,1])**2)
print('inliers',sum(er<2),'of',len(er),'extent',np.min(x[er<2],0),np.max(x[er<2],0))
if sum(er<2)<30:raise ValueError('Registration too weak')
# Remove the small paper fringe around the catalogue image. Render the photographed brushwork in place.
ow=6800;oh=round(ow*2/12.75)
out=np.empty((oh,ow,3),np.uint8)
for iy in range(0,oh,36):
 yy,xx=np.mgrid[iy:min(iy+36,oh),:ow]
 ux=(xx/(ow-1)*.988+.006)*2-1;vy=(yy/(oh-1)*.95+.025)*2-1
 B=basis(ux,vy);mx=((B@c1)/scl).astype('float32');my=((B@c2)/scl).astype('float32')
 out[iy:iy+len(yy)]=cv2.remap(pano,mx,my,cv2.INTER_CUBIC)
cv2.imwrite(str(W/'matin-hd.jpg'),out,[cv2.IMWRITE_JPEG_QUALITY,94]);cv2.imwrite(str(W/'matin-view.jpg'),cv2.resize(out,(1200,188)))
