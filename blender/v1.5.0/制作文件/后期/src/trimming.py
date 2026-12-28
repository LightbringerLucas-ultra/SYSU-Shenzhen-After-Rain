"""Christmas typography and moving light. BGR display space. Reuses the author's original calligraphy."""
import math,random,functools,os
from layout import *
from credits import plate,ending,fade,info
import numpy as np,cv2
from PIL import Image,ImageFont,ImageDraw
from math import sin,cos,pi
from functools import lru_cache as cache
def col(h):
 return np.array([int(h[i:i+2],16)/255 for i in (4,2,0)],'f')
def sat(t):return max(0.,min(1.,t))
def ease(t):t=sat(t);return t*t*(3.-2.*t)
def glow(s,x,y,r,colour,intensity=1.):
 h,w=s.shape[:2];x0=max(0,int(x-r*3));x1=min(w,int(x+r*3+1))
 y0=max(0,int(y-r*3));y1=min(h,int(y+r*3+1))
 if x1<=x0 or y1<=y0:return
 e=((np.arange(x0,x1,dtype='f')[None,:]-x)**2+(np.arange(y0,y1,dtype='f')[:,None]-y)**2)/(r*r)
 a=np.exp(-e*1.4)*intensity
 zone=s[y0:y1,x0:x1]
 zone[:]+=colour*a[:,:,None]*(1.-zone*.47)
def flare(s,x,y,rad,energy):
 if energy<.005:return
 glow(s,x,y,rad*1.46,col('ffb045'),.18*energy)
 glow(s,x,y,rad*.39,col('ffda82'),.84*energy)
 h,w=s.shape[:2]
 a=max(0,round(x-rad));b=min(w,round(x+rad+1));c=max(0,round(y-rad));d=min(h,round(y+rad+1))
 if b<=a or d<=c:return
 X=np.abs(np.arange(a,b,dtype='f')[None,:]-x);Y=np.abs(np.arange(c,d,dtype='f')[:,None]-y)
 m=np.exp(-np.sqrt(X*X+Y*Y)/(.471*rad)-np.minimum(X,Y)*.89)
 s[c:d,a:b]+=m[:,:,None]*col('ffebaa')*(energy*.92)
class Mark:
 def __init__(self,w,h,S=4):
  self.w=w;self.h=h;self.ss=S
  self.canvas=np.zeros((h*S,w*S,4),np.uint8)
 def p(self,x,y):
  return (int(round((self.w/2+x)*self.ss)),int(round((self.h/2+y)*self.ss)))
 def brush(self,c):return tuple(map(int,np.rint(col(c)*255)))+(255,)
 def line(self,x0,y0,x1,y1,c,width=1):
  cv2.line(self.canvas,self.p(x0,y0),self.p(x1,y1),self.brush(c),max(1,round(width*self.ss)),cv2.LINE_8)
 def disk(self,x,y,r,c):
  cv2.circle(self.canvas,self.p(x,y),max(1,round(r*self.ss)),self.brush(c),-1,cv2.LINE_8)
 def poly(self,v,c):
  cv2.fillPoly(self.canvas,[np.array([self.p(*pt)for pt in v],np.int32)],self.brush(c),cv2.LINE_8)
 def export(self):
  return cv2.resize(self.canvas,(self.w,self.h),interpolation=cv2.INTER_AREA).astype('f')/255
@cache(None)
def crest():
 a=Mark(480,98)
 # Fir tips, split into two shades with frost on upper needles.
 for sign in (-1,1):
  rd=random.Random(1100+sign)
  for k,(u,v,theta,length)in enumerate([(44,5,-.23,109),(54,5,-.63,43),(82,.3,.28,45),(109,-5,-.49,37)]):
   X=cos(theta);Y=sin(theta);a.line(sign*u,v,sign*(u+X*length),v+Y*length,'98704a',2.1)
   for n in range(int(length*.71)):
    f=n/(length*.71);x=u+f*length*X;y=v+f*length*Y
    for d in (-1,1):
     r=rd.uniform(9,21)*(1.11-.59*f)
     t=theta+d*rd.uniform(.5,1.05);dx=r*cos(t);dy=r*sin(t)
     choice=rd.choice(['275e58','316c65','1f554e','437969','568679','2c5153','365d54'])
     a.poly([(sign*x,y),(sign*(x+dx*.63-1.3*sin(t)),y+dy*.63+1.57*cos(t)),(sign*(x+dx),y+dy),(sign*(x+dx*.43+1.4*sin(t)),y+dy*.43-1.15*cos(t))],choice)
     if d<0 and rd.random()<.35:a.line(sign*(x+dx*.4),y+dy*.4-.27,sign*(x+dx),y+dy,'c6dfdb',.91)
  for j in range(4):
   x=(102+30*j)*sign;y=-15+(j%2)*9
   a.disk(x,y,1.8-j*.32,'f8cd80')
  for x,y,r in [(49,-5,6.25),(60,3,5.59),(47,8,5.06)]:
   x*=sign
   a.disk(x,y,r+.65,'462223');a.disk(x,y,r,'aa1834');a.disk(x-.5,y-1,r*.78,'dc2745');a.disk(x-1.4,y-2.66,r*.32,'ff916c');a.disk(x-1.78,y-2.91,r*.158,'ffe8cf')
 # Sixfold crystal, gold edges and ivory core.
 for n in range(6):
  t=n*pi/3
  def p(x,y):return (cos(t)*x+sin(t)*y,sin(t)*x-cos(t)*y)
  for c,w in [('b87837',3.29),('ffe4a6',1.73)]:
   a.line(*p(0,0),*p(0,30),c,w)
   for d in [-1,1]:
    for y,len_ in [(16,7),(21.4,5)]:
     a.line(*p(0,y),*p(d*len_,y+len_*.85),c,w)
    a.line(*p(0,9.6),*p(d*6,3.5),c,w)
  a.disk(*p(0,30),1.98,'fff7ce')
  a.disk(*p(0,36),1.31,'f3bd6b')
 a.disk(0,0,5.31,'ffe3a5')
 a.disk(0,0,3.5,'fff9e4')
 return a.export()
@cache(None)
def rule(sign):
 a=Mark(150,34)
 for i in range(100):
  u=i/100.
  a.line((i-67)*sign,0,(i-65.7)*sign,0,'ecc079',1.55*(1-u*.78))
 x=sign*47
 a.poly([(x-5.5,0),(x,-4.1),(x+5.5,0),(x,4.1)],'ffe195')
 a.disk(62*sign,0,1.36,'fff4db')
 return a.export()
def stamp(frame,a,x0,y0,op=1.,scale=1.):
 if op<=0:return
 if scale!=1.:
  a=cv2.resize(a,None,fx=scale,fy=scale,interpolation=cv2.INTER_LINEAR)
 h,w=a.shape[:2];left=max(0,int(round(x0-w*.5)));top=int(round(y0-h*.5))
 assert 0<=top<=len(frame)-h and left+w<=frame.shape[1],(left,top,w,h)
 zone=frame[top:top+h,left:left+w]
 zone*=1.-op*a[:,:,3:4];zone+=op*a[:,:,:3]
def garland(frame,y,t,level,extra=False):
 if level<=.0001:return
 size=1.1 if extra else 1.
 glow(frame,540,y,46,col('ffb034'),.093*level)
 stamp(frame,crest(),540,y,level,size)
 for side in [-1,1]:
  for k in range(3):
   xx=540+side*(82+28*k)*size;yy=y+(-6+(-12 if k==1 else 3))*size
   bright=.57+.33*math.sin(t*.109+k*4+side*1.12)
   flare(frame,xx,yy,8.,bright*level*.78)
  q=.78*math.sin(.106*t+side*.2)
  glow(frame,540+side*49,y-6*size,6.1,col('ff6151'),level*(.18+.12*q))
 flare(frame,540,y,14,(.67+.28*math.cos(t*.127))*level)
@cache(28)
def textShape(k):
 if k=='last':
  x,y,plate0=ending(724)
  a=np.zeros((178,1080,4),dtype='f');a[y-164:y-164+plate0.shape[0],x:x+plate0.shape[1]]=plate0
 elif k=='wish':
  family=root/'type/MaShanZheng-Regular.ttf'
  scale=4;im=Image.new('L',(1080*scale,94*scale));d=ImageDraw.Draw(im)
  font=ImageFont.truetype(str(family),int(57*scale));txt='圣诞快乐'
  for i,ch in enumerate(txt):
   bounds=font.getbbox(ch);d.text(((540+(i-1.5)*73)*scale-(bounds[0]+bounds[2])/2,47*scale-(bounds[3]+bounds[1])/2),ch,font=font,fill=255)
  img=cv2.resize(np.array(im),(1080,94),interpolation=cv2.INTER_AREA).astype('f')/255.
  a=np.dstack([img]*3+[img])
 else:
  a=plate(k)
 alpha=a[:,:,3]
 y=np.arange(len(alpha))[:,None]
 if isinstance(k,int):
  main=alpha*(y<157);sub=alpha*(y>=157)
  return buildShape(main,False),buildShape(sub,True)
 return buildShape(alpha,k=='wish')
def buildShape(alpha,sub=False):
 y,x=np.nonzero(alpha>.48)
 assert len(y)
 left=x.min();right=x.max()
 top=y.min();btm=y.max()
 shadow=cv2.GaussianBlur(alpha,(0,0),3.61)
 shadow=np.roll(shadow,3,axis=0)
 edge=np.clip(cv2.dilate(alpha,np.ones((4,4),np.uint8))-alpha,0,1)
 back=shadow*.87+edge*.67
 halo=cv2.GaussianBlur(alpha,(0,0),8.6)
 u=np.clip((np.arange(len(alpha),dtype='f')-top)/max(1.,float(btm-top)),0,1)[:,None]
 colour=(1-u)*col('ffefc3' if sub else 'ffffff')+u*col('ffc473' if sub else 'ffebc6')
 return (alpha[:,:,None],np.minimum(1.,back)[:,:,None],halo[:,:,None],colour[:,None,:].astype('f'),left,right)
def letters(frame,q,y,level,t,sub=False):
 if level<.001:return
 fg,bg,halo,ink,l,r=q;top=y+round((1.-level)*(13 if sub else 9))
 zone=frame[top:top+len(fg)]
 zone*=1.-level*bg*.87
 zone+=level*halo*col('e8a75e')*.19
 frac=ease((t-.07)/.79)
 x0=-100+(r-l+200)*frac+l
 a=np.arange(1080,dtype='f')
 bright=np.exp(-((a-x0)/65.)**2)*.16
 shade=ink+bright[None,:,None]*col('fff7bb')
 zone*=1.-fg*level
 zone+=shade*fg*level
def under(frame,i,t,a):
 if a<.0001:return
 y=np.arange(frame.shape[0],dtype='f')
 bell=np.exp(-((y-(1538-1130))/218.)**2)
 v=bell*(.68 if i<=2 else .594)*a
 v+=.13*fade(y/547)*a
 v=v[:,None,None]
 frame*=1.-v;frame+=col('071c37')*v
def flanks(frame,q,y,weight,t):
 l,r=q[-2:]
 for sign in (-1,1):
  x=(r+106)if sign>0 else(l-106)
  stamp(frame,rule(sign),x,y,weight)
  flare(frame,x+47*sign,y,12,weight*(.72+.25*math.sin(t*.13+sign*1.68)))
def overlay(im,i,f):
 assert im.dtype==np.uint16 and im.shape==(1920,1080,3)
 if i>18:
  if i==65 and f>=704:return last(im,f)
  return im
 k,a,b=info[i,f];first=f-a;lastf=b-f
 level=ease(min(first/6.,lastf/6.));second=ease(min(first/9.,lastf/7.))
 if level<.001:return im
 dest=im[1130:];zone=dest.astype('f')/65535.
 under(zone,i,first,level)
 garland(zone,1431-1130,first,ease(min(first/5.,lastf/6.)))
 main,sub=textShape(i)
 letters(zone,main,1432-1130,level,first/24.)
 letters(zone,sub,1432-1130,second,(first-4)/24.,True)
 flanks(zone,sub,1617-1130,second,first)
 dest[:]=np.rint(np.clip(zone,0,1)*65535.).astype(np.uint16)
 return im
def last(im,f):
 t=f-704
 level=ending(min(f,724))[-1][:,:,3].max(initial=0.)
 if level<.001:return im
 dest=im[:760];zone=dest.astype('f')/65535.
 y=np.arange(len(dest),dtype='f')
 v=np.exp(-((y-224)/281)**2)[:,None,None]*level*.496
 zone*=1.-v;zone+=v*col('041329')
 garland(zone,142,t,ease(t/13.),True)
 letters(zone,textShape('last'),164,level,t/24.)
 opacity=ease((t-6)/16.)
 wish=textShape('wish')
 letters(zone,wish,331,opacity,(t-7)/24.,True)
 flanks(zone,wish,378,opacity,t)
 dest[:]=np.rint(np.clip(zone,0,1)*65535.).astype('uint16')
 return im
