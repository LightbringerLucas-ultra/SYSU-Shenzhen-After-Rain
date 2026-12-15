"""相山初霁 · 后期调色
输入为 Blender AgX 输出的 sRGB PNG 序列。保留 16 位精度，色相调节在显示空间进行。
用法见随附说明。需要 Python 3、Numpy、OpenCV 及可用的 FFmpeg 命令。
"""
from pathlib import Path
import os,sys,time,subprocess,argparse,math
from functools import lru_cache
import numpy as np
import cv2
cv2.setNumThreads(3)
FPS=24
CUTS=[1,65,137,181,233,313,385,449,513,577,665,769]
CLIPS=['01_Meadow','02_Steps','03_Tile','04_Ripple','05_Arcade','06_Library','07_Desk','08_Dome','09_Roof','10_Dusk','11_Lights']
def shot(f):return max(i for i,v in enumerate(CUTS) if f>=v)
def smooth(x):
 x=np.clip(x,0.,1.)
 return (3.-2.*x)*x*x
def sat(x):return np.clip(x,0.,1.)
def grad(x,lo,hi):return smooth((x-lo)/(hi-lo))
def luminance(a):return cv2.transform(a,np.array([[.0722,.7152,.2126]],dtype=np.float32))
def blur(a,r):
 n=max(1,int(r/3.8))
 h,w=a.shape[:2]
 if n>1:a=cv2.resize(a,(w//n,h//n),interpolation=cv2.INTER_AREA)
 a=cv2.GaussianBlur(a,(0,0),r/n,borderType=cv2.BORDER_REFLECT)
 return cv2.resize(a,(w,h),interpolation=cv2.INTER_LINEAR) if n>1 else a
def knee(y,curve):
 return np.interp(y,[0,.048,.135,.235,.39,.55,.71,.875,.958,1],np.asarray(curve)/255).astype(np.float32)
@lru_cache(maxsize=2)
def field(h,w):
 x=np.linspace(-1,1,w,dtype='f')[None,:]
 y=np.linspace(-1,1,h,dtype='f')[:,None]
 dist2=.47*x*x+.61*y*y
 vignette=dist2*(.52+.48*dist2)
 return vignette,smooth((.19-y)*.92)
def process(im,f,strength=1.,grain=1.):
 idx=shot(f)
 h,w=im.shape[:2];factor=w/1080
 size=w
 q=im.astype(np.float32)*(1./(65535. if im.dtype==np.uint16 else 255.))
 if strength==0:return q
 b,g,r=cv2.split(q)
 y=luminance(q)
 vignette,top=field(h,w)
 indoor=1. if idx in (6,7) else 0.
 sky=1. if idx in (0,1,4,5) else 0.
 aerial=1. if idx in (8,9,10) else 0.
 evening=0. if idx<10 else float(grad(float(f),670.,745.))
 sunset=1. if idx==9 else (.84*(1.-evening) if idx==10 else .0)
 depth=1. if idx in (2,3) else 0.
 # 曲线 • 每个场景有自己的趾部和高光肩部
 if idx in (0,1,4,5):
  out=knee(y,[3,13,31,54,96,140,184,228,243,252])
 elif idx==2:out=knee(y,[3,13,32,59,103,146,188,227,245,251])
 elif idx==3:out=knee(y,[5,14,38,67,113,156,197,230,247,252])
 elif indoor:out=knee(y,[4,12,28,51,92,140,185,227,244,250])
 elif idx==8:out=knee(y,[3,9,24,50,98,147,196,233,247,252])
 elif idx==9:out=knee(y,[3,9,25,52,96,151,196,231,247,252])
 else:
  out=knee(y,[3,11,29,57,98,145,192,232,247,251])*(1.-evening)+knee(y,[4,16,39,67,109,155,201,236,248,253])*evening
 # 颜色分离。石材的低饱和灰阶维持中性，红陶、琉璃瓦与植被各自调整。
 warm=grad(r-g,.027,.203)*grad(r-b,.035,.18)
 brick=warm*grad(y,.19,.5)
 leaf=grad(g-b,.033,.177)*grad(g-r,-.051,.036)
 cool=grad(b-r,.028,.177)
 daylight=cool*grad(y,.422,.71)*sky
 amount=(1.032-.062*indoor+.082*aerial+.087*sunset+.035*depth-.16*evening)
 if idx==2:amount=1.067
 if idx==3:amount=1.112
 amount=amount+.16*daylight-.06*warm-.11*leaf
 # selective density and local contrast
 out-=brick*(.041*sky+.006*indoor)*(1.-grad(y,.81,.94))
 out-=daylight*(.017+.033*top)
 out+=.017*evening*warm
 out+=.006*sunset
 out+=(y-blur(y,8.2*factor))*(.076+.108*aerial-.032*indoor-.041*evening)
 if idx==7:out+=(y-blur(y,26*factor))*.108
 if idx==9:out+=(y-blur(y,68*factor))*.088
 shade=(1.-grad(y,.067,.575))*(.86+.46*aerial)
 vivid=grad(y,.375,.86)*(1.-grad(y,.778,.998))
 wgt=(.38+.62*(1.-evening))
 # Film emulsion. The solar highlights soften to a honey tint while deep shadows tend to blue.
 rr=out+(r-y)*amount
 gg=out+(g-y)*amount
 bb=out+(b-y)*amount
 rr-=.011*shade*wgt+(.076-.027*aerial)*leaf+.022*daylight
 rr+=.018*vivid+.017*sunset-.012*evening
 gg+=.0049*shade-.012*leaf+.009*daylight+.0047*vivid
 gg+=.004*sunset+.018*cool*evening
 bb+=.011*shade+leaf*.041+daylight*.022
 bb-=.016*vivid+.047*sunset*grad(y,.09,.83)+.007*evening
 if idx==10:
  tungsten=evening*grad(y,.261,.72)*grad(r-b,.03,.21)
  rr+=.053*tungsten
  gg-=.006*tungsten
  bb-=.074*tungsten
  rr+=.006*cool*evening
  gg-=.006*cool*evening
 if indoor:
  rr-=warm*.01
  gg+=.0058
  bb+=.021*warm-.007*vivid
 # Low diffusion around practical lights, high-sheen tile and sky
 threshold=.712-.16*evening+.015*indoor
 bright=grad(y,threshold,.977)
 glow=blur(bright,12.*factor)*.041+blur(bright,47.*factor)*.033
 if idx==9:glow+=blur(grad(y,.886,.997),53*factor)*.058
 glow*=1.04+.64*evening
 rr+=glow*(1.-rr*.79)*(1.+.41*sunset)
 gg+=glow*.744*(1.-gg*.78)
 bb+=glow*.494*(1.-bb*.83)
 # mild peripheral falloff
 v=(1.-(.082+.021*depth+.013*indoor-.019*evening)*vignette)
 light=cv2.merge((bb*v,gg*v,rr*v))
 light=sat(q+(light-q)*strength)
 if grain>0:
  rg=np.random.default_rng(72737+f)
  n=rg.standard_normal((h,w),dtype=np.float32)
  if size>1100:n=cv2.GaussianBlur(n,(3,3),.49)*1.364
  noise=n*(.00258+.00165*(1.-np.abs(y-.5)*2.))*grain
  light+=noise[...,None]
 return sat(light)
def image(path):
 src=cv2.imdecode(np.fromfile(str(path),np.uint8),cv2.IMREAD_UNCHANGED)
 if src is None:raise FileNotFoundError(str(path))
 if src.shape[2]==4:src=src[:,:,:3]
 return src
def export(raw,dest,shots=range(1,12),strength=1.,grain=1.,png=None,replace=False,preset='slow',crf=11):
 dest.mkdir(parents=True,exist_ok=True)
 if png:png.mkdir(parents=True,exist_ok=True)
 for number in shots:
  i=number-1
  if i not in range(11):raise ValueError('shots 1–11')
  first,last=CUTS[i],CUTS[i+1]-1
  fn=dest/(CLIPS[i]+'.mp4')
  tmp=dest/(CLIPS[i]+'.partial.mp4')
  if fn.exists() and not replace:
   print('SKIP',fn);continue
  assert all((raw/('F_%04d.png'%f)).is_file() for f in range(first,last+1)),('Missing frames',first,last)
  t0=time.time()
  q=image(raw/('F_%04d.png'%first));h,w=q.shape[:2]
  cmd=['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr48le','-s',f'{w}x{h}','-framerate','24','-i','pipe:0','-vf','scale=out_color_matrix=bt709:in_range=pc:out_range=tv:flags=accurate_rnd+full_chroma_int+lanczos,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709','-c:v','libx264','-preset',preset,'-crf',str(crf),'-threads','4','-g','12','-keyint_min','12','-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709:aq-mode=3:aq-strength=0.85:deblock=-1,-1:scenecut=0','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-color_range','tv','-movie_timescale','24000','-movflags','+faststart','-an',str(tmp)]
  encoder=subprocess.Popen(cmd,stdin=subprocess.PIPE)
  try:
   for f in range(first,last+1):
    q=image(raw/('F_%04d.png'%f))
    assert q.shape[:2]==(h,w)
    out=(process(q,f,strength,grain)*65535+.5).astype('<u2')
    if png:cv2.imencode('.png',out,[cv2.IMWRITE_PNG_COMPRESSION,1])[1].tofile(str(png/('D_%04d.png'%f)))
    encoder.stdin.write(memoryview(out))
    if f%12==0 or f==last:print('frame',f,'/',last,'seconds',round(time.time()-t0,2),flush=True)
  finally:
   encoder.stdin.close()
   result=encoder.wait()
  if result:raise RuntimeError('ffmpeg error '+str(result))
  tmp.replace(fn);print('OK',fn,flush=True)
if __name__=='__main__':
 ap=argparse.ArgumentParser()
 ap.add_argument('raw',type=Path);ap.add_argument('out',type=Path)
 ap.add_argument('--shots',nargs='+',type=int,default=range(1,12))
 ap.add_argument('--png',type=Path);ap.add_argument('--strength',type=float,default=1.)
 ap.add_argument('--grain',type=float,default=1.);ap.add_argument('--replace',action='store_true')
 ap.add_argument('--preset',default='slow');ap.add_argument('--crf',type=int,default=11)
 a=ap.parse_args();export(a.raw,a.out,a.shots,a.strength,a.grain,a.png,a.replace,a.preset,a.crf)
