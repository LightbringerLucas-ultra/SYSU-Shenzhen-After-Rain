"""World-space snowfall compositor driven by Blender matrices and ray depth."""
from pathlib import Path
import json,ctypes,os,functools
import numpy as np
from layout import root,here
import timeline as tl
def fade(q):
 x=np.clip(q,0.,1.);return x*x*(3.-2.*x)
@functools.lru_cache(None)
def shot(i):
 return json.loads((root/'camera'/('s%02d.json'%i)).read_text('utf8'))
def cam(i,f):
 return shot(i)[str(f)]
def project(rel,cam,w,h):
 m=np.asarray(cam['world'],dtype='f')
 p=cam['proj'];fx=w*.5*p[0][0];fy=h*.5*p[1][1]
 # component-wise transforms avoid spawning BLAS threads for skinny matrices
 v=[rel[:,0]*m[0,j]+rel[:,1]*m[1,j]+rel[:,2]*m[2,j] for j in range(3)]
 z=-v[2];iz=1./np.maximum(.025,z)
 return (.5*w*(1-p[0][2])+fx*iz*v[0],.5*h*(1+p[1][2])-fy*iz*v[1],z,fx)
def origin(c):
 return np.array([row[-1] for row in c['world'][:3]],dtype=np.float64)
@functools.lru_cache(1)
def raster():
 lib=ctypes.CDLL(str(here/('flakes.dll' if os.name=='nt' else 'flakes.so')))
 fun=lib.drawflakes;pp=ctypes.c_void_p;ii=ctypes.c_int
 fun.argtypes=[pp,pp,ii,ii,pp,ii];fun.restype=None
 return fun
@functools.lru_cache(6)
def source(seed,n,R):
 rng=np.random.default_rng(seed)
 pos=rng.uniform(-R,R,(n,3)).astype('f')
 size=np.clip(rng.lognormal(-.19,.493,n),.26,2.73).astype('f')
 phase=rng.uniform(-np.pi,np.pi,(n,3)).astype('f')
 light=rng.uniform(.24,1.0,n).astype('f')
 omega=rng.uniform(1.4,3.7,n).astype('f')
 return pos,size,phase,light,omega
def weather(seed,n,R,t,po,c,cp,cn,delta,k,i,w,h,base,air,far,scale,opacity):
 pos,r,phi,lum,om=source(seed,n,R)
 # Use anchored world-space cells. New tiles fade in below the camera's horizon of visibility.
 local=np.asarray((po+R)%(2*R)-R,dtype='f')
 rel=pos-local
 a,b,g=phi.T
 freq=om*t;fall=(.53+.32*r+.102*np.sin(a))*scale;wind=(.23+.084*np.sin(t*.89))*scale
 tx,ty=rel[:,0],rel[:,1]
 tx+=scale*(.24*t+.087*np.sin(freq+a)-.082*np.cos(t*.89))
 ty+=scale*(.126*t+.096*np.cos(freq*.816+b)+.093*np.sin(t*1.38))
 rel[:,2]+=scale*.028*np.sin(freq*1.13+g)-fall*t
 rel[rel>=R]-=2*R
 rel[rel<-R]+=2*R
 # Reject the back hemisphere and most of the sphere before projecting.
 m=np.asarray(c['world'],dtype='f')
 plane=-(rel[:,0]*m[0,2]+rel[:,1]*m[1,2]+rel[:,2]*m[2,2])
 near=(.158 if k==3 else .256 if k==4 else .76 if not air else 2.75)
 cut=(plane>near)&(np.einsum('ij,ij->i',rel,rel)<R*R)
 subset=np.flatnonzero(cut);rel=rel[subset]
 x,y,d,fx=project(rel,c,w,h)
 keep=(x>=-w*.12)&(x<w*1.12)&(y>=-h*.08)&(y<h*1.08)
 q=subset[keep];rel=rel[keep];x=x[keep];y=y[keep];d=d[keep]
 z=np.sqrt(np.einsum('ij,ij->i',rel,rel))
 alpha=fade((R-z)/(.283*R))*fade((z-near)/(near*1.43))
 if far:alpha*=fade((z-.203*R)/(.159*R))
 if k in (5,6):
  X,Y,Z=rel.T+po[:,None]
  u=np.abs(np.hypot(X,Y+108)-29.46)
  shelter=(1-fade((u-2.26)/1.50))*(1-fade((Z-8.2)/3.7))*(1-fade((Y+87)/3.)*(1-fade((np.abs(X)-4.6)/2.4)))
  alpha*=1-shelter
 elif i==8:
  X,Y,Z=rel.T+po[:,None]
  alpha*=1-(1-fade((np.abs(Y-20.71)-2.77)/.78))*(1-fade((Z-4.9)/.77))*fade((X-58)*1.5)*fade((142-X)*1.5)
 # Differential image motion includes velocity, dolly, focal-length changes and rotations.
 vel=np.stack([wind+scale*.087*om[q]*np.cos(freq[q]+a[q]),scale*(.126-.07834*om[q]*np.sin(freq[q]*.816+b[q])+.128*np.cos(t*1.38)),scale*.03164*om[q]*np.cos(freq[q]*1.13+g[q])-fall[q]],axis=1)
 xp,yp,_,_=project(rel+np.asarray(po-origin(cp),'f')-vel*(delta[0]/24.),cp,w,h)
 xn,yn,_,_=project(rel+np.asarray(po-origin(cn),'f')+vel*(delta[1]/24.),cn,w,h)
 shutter=c['blur']*(.60 if air else 1.)/sum(delta)
 dx=(xn-xp)*shutter;dy=(yn-yp)*shutter
 sweep=np.hypot(dx,dy)
 alpha*=1.-fade((sweep-w*.031)/(.066*w))
 fdist=max(.1,c['focus']);coc=(.0005*c['lens']/c['fstop'])*fx*np.abs(1./d-1./fdist) if c['enabled'] else d*0.
 coc=np.minimum(coc,w*.031)
 radius=base*fx*r[q]/d
 # Moving crystals only present the reflective facet for part of the
 # shutter interval. Shorten glints in fast passes without disturbing
 # the world trajectory, depth edges or defocus of larger flakes.
 if k>=9 or k in (2,3,4,5):
  pixel=w/1080.
  glint=(2.15*pixel+1.95*(radius+np.minimum(coc,5.*pixel)))
  glint*=.86+.36*(.5+.5*np.cos(phi[q,1]))
  ratio=1./np.sqrt(1.+np.square(sweep/glint))
  dx*=ratio;dy*=ratio
  alpha*=.74+.26*np.sqrt(ratio)
 # Individual facets gather the cold dome and occasional reflected tungsten.
 phi2=phi[q]
 glitter=.76+.24*np.sin(freq[q]*1.18+phi2[:,0])
 gold=np.square(np.maximum(0,np.cos(phi2[:,1]-.45*t)))**3
 luminance=(.36+lum[q]**2*1.32)*glitter
 light=np.column_stack([.72+.75*gold,.90+.19*gold,1.19-.23*gold])*luminance[:,None]
 alpha*=opacity*(.59+lum[q]*.4)
 return np.column_stack((x,y,z,radius,coc,dx,dy,alpha,light)).astype('f')
def snow(im,depth,i,f,strength=1.0,diagnose=False):
 assert im.flags.c_contiguous and depth.flags.c_contiguous and im.dtype==np.float32 and depth.dtype==np.float32 and depth.shape==im.shape[:2]
 h,w=depth.shape;k,a,b=tl.info[i,f]
 if k in (7,8) or strength<=0:return None
 c=cam(i,f);cp=cam(i,max(a,f-1));cn=cam(i,min(b,f+1))
 po=origin(c);dt=[int(f>a),int(f<b)]
 t=(f-a)/24.;speed=np.linalg.norm(origin(cn)-origin(cp))*24./sum(dt)
 # Keep layer choices constant within each shot.
 air=k in (2,9,10,11,13,14,16,21,23,28,29,30)
 if k==3: layers=[(1.85,2450,.00089,.56,.62),(3.5,1980,.0011,.71,.60)]
 elif k==4:layers=[(2.45,1460,.00104,.82,.48),(5.,5400,.00132,.89,.44)]
 elif air: layers=[(28.,147000,.00305,1.,.92),(75.,194000,.00452,1.18,.83)]
 else:layers=[(5.6,3400,.00205,.91,.90),(19.,154000,.00243,1.,.86),(48.,137000,.00331,1.08,.66)]
 result=[]
 for j,(R,n,base,scale,opacity)in enumerate(layers):
  arr=weather(k*61000+j*3061+23,n,R,t,po,c,cp,cn,dt,k,i,w,h,base,air,R>32,scale,opacity*strength)
  result.append(arr)
 src=np.concatenate(result,axis=0)
 src=np.ascontiguousarray(src[np.argsort(src[:,2])[::-1]],dtype=np.float32)
 raster()(im.ctypes.data,depth.ctypes.data,w,h,src.ctypes.data,len(src))
 if diagnose:
  print('PARTICLES',len(src),'speed',round(speed,2),'median',np.around(np.median(src,axis=0),2))
 return src
