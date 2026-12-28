"""Photographic finishing in linear light, then the Blender AgX display transform."""
from pathlib import Path
import os,sys,json,time,hashlib
import plates as p
import numpy as np
import cv2
import snowfall as sn
from layout import *
from timeline import *
cv2.setNumThreads(2)
f32=np.float32
def rgb(*values):return np.array(values,dtype='f')
def luminance(a):return a[:,:,0]*.2126+a[:,:,1]*.7152+a[:,:,2]*.0722
def blur(a,s):return cv2.GaussianBlur(a,(0,0),s,borderType=cv2.BORDER_REPLICATE)
def rez(a,w,h,up=False):
 if (a.shape[1],a.shape[0])==(w,h):return a
 return cv2.resize(a,(w,h),interpolation=cv2.INTER_LINEAR if up else cv2.INTER_AREA)
def bloom(im,amount):
 # Soft, energy-limited glare on bright metal, windows, lamps and garlands.
 h,w=im.shape[:2];wi=w//2;hi=h//2
 small=rez(im,wi,hi)
 y=luminance(small)
 bright=small*(sn.fade((y-.19)/.89)*np.sqrt(1./(1+y*.141)))[:,:,None]
 b=blur(bright,1.13*w/1080)*.067
 for div,sigma,weight in [(2,2.15,.089),(4,3.2,.106),(8,4.1,.091),(16,4.4,.062)]:
  b+=rez(blur(rez(bright,wi//div,hi//div),sigma*w/1080),wi,hi,True)*weight
 # The larger, low-energy halo carries a little more amber.
 im+=rez(b,w,h,True)*(rgb(1.045,.991,.925)*amount)
 return im
def skylight(im,z,i,f):
 # Pale blue skylight over the reading hall. Restrict the spectral shift
 # to translucent panels using reconstructed elevation and chromaticity.
 c=sn.cam(i,f);m=np.asarray(c['world'],dtype='f')
 zv=m[2,:3];h,w=z.shape
 p=c['proj']
 u=(np.arange(w,dtype='f')+.5-w*.5*(1.-p[0][2]))/(w*.5*p[0][0])
 v=(h*.5*(1+p[1][2])-np.arange(h,dtype='f')-.5)/(h*.5*p[1][1])
 altitude=m[2,3]+z*(zv[0]*u+zv[1]*v[:,None]-zv[2])/np.sqrt(1.+u*u+(v*v)[:,None])
 hue=(im[:,:,2]+.024)/(im[:,:,0]+.024)
 mix=sn.fade((altitude+365.52)/3.84)*sn.fade((hue-.378)/.31)
 mix=blur(mix,1.4*w/1080)
 im*=1.+mix[:,:,None]*rgb(-.696,-.441,-.061)
 im*=rgb(.926,.976,1.006)
 return im
def atmosphere(im,z,k):
 h,w=z.shape
 if k in (7,8):
  im*=rgb(.838,.94,1.12)
  return im
 # Matched extinction for the long and short focal distances. Limit scatter on featureless sky.
 rate={1:.00241,2:.00193,3:.0,4:.0,5:.00204,6:.00207,9:.00121,10:.00056,11:.00136,13:.00167,16:.0014,21:.00147,23:.00161,29:.00143,30:.00154}.get(k,.00189)
 a=1.-np.exp(-rate*.76*np.maximum(z-5.0,0.))
 # Drone plates retain the far ridges beyond 3 km.
 # In a half float school plate, reserve 3000 for the environment.
 a*=np.where(z>=(59000. if z.max()>3100 else 2999.),.036,1.)
 # Soften narrow depth edges left by the finite-aperture lens, preserving foreground detail.
 a=blur(a,.92*w/1080)
 im*=1.-a[:,:,None]
 im+=a[:,:,None]*rgb(.090,.168,.292)
 return im
def look(im,z,i,f,intensity=1.,glow=1.,exposure=0.,stats=False,outw=1080):
 k,a,b=info[i,f];h,w=z.shape
 if k in (7,8):im=skylight(im,z,i,f)
 im=atmosphere(im,z,k)
 sn.snow(im,z,i,f,strength=intensity*{1:1.47,3:1.17,4:1.25,5:1.36,6:1.28,9:1.84,10:1.91,29:1.65,30:1.64}.get(k,1.49),diagnose=stats)
 im=rez(im,outw,round(outw*16/9))
 h,w=im.shape[:2]
 y=np.arange(h,dtype='f')[:,None]/h-.493
 x=np.arange(w,dtype='f')[None,:]/w-.5
 vignette=1.-.323*(1.15*x*x+y*y)**1.24
 neutral=(.87 if k in (5,7,8) else 1.)
 im=bloom(im,glow*neutral)
 im*=vignette[:,:,None]
 Y=luminance(im)
 # Cool skylight, amber windows and a gentle toe. Limit saturation of fully blue reflections.
 gold=sn.fade((im[:,:,0]-im[:,:,2]+.016)/(Y+.071))
 im*=rgb(.94,1.002,1.054)
 im+=im*gold[:,:,None]*rgb(.078,.059,-.081)
 y=luminance(im)
 im*=.964
 im+=y[:,:,None]*.036
 im+=rgb(.00051,.00116,.00256)
 offset={1:.055,2:.045,3:.00,4:.36,5:-.23,6:.136,7:-.19,8:-.09,9:-.02,10:-.12,11:-.05,29:.07,30:.08}.get(k,.099)
 out=p.tone(im,exposure+offset)
 # Selective density toward the toe, consistent on all shots.
 Y=luminance(out)
 shadow=sn.fade((.581-Y)*1.64)
 out+=shadow[:,:,None]*rgb(-.0065,.0022,.0091)
 out+=((Y-.435)*.104*(1-sn.fade((Y-.56)/.46))*sn.fade(Y/.28))[:,:,None]
 out+=.116*(out-blur(out,.831*outw/1080))
 np.clip(out,0.,1.,out=out)
 return out

def read(path):
 im,z=p.readplate(path)
 if not (np.isfinite(im).all() and np.isfinite(z).all() and z.min()>=0 and im.max()>0):raise ValueError(str(path))
 return im,z
