"""相山初霁 · 航拍补镜。平衡远景空气透视和近处的墨绿色。"""
import argparse
import filmgrade as g
from filmgrade import cv2,np,grad,blur,luminance,sat,knee,Path
base=g.process
def canopy(raw,q,amt=1.):
 h,w=q.shape[:2]
 ht=np.linspace(0.,1.,h,dtype='f')[:,None]
 across=np.linspace(0.,1.,w,dtype='f')[None,:]
 low=grad(ht,.316,.59)
 original=raw.astype(np.float32)*(1./(65535. if raw.dtype==np.uint16 else 255.))
 b,g,r=cv2.split(original)
 y=luminance(q)
 rawy=luminance(original)
 pave=grad(b-g,.0,.027)*grad(b-r,.012,.071)*grad(rawy,.212,.338)*(1.-grad(rawy,.431,.565))
 green=grad(g-r,.012,.069)*grad(b-g,-.047,-.004)*grad(rawy,.156,.296)
 # 只对阴影中的路面和建筑屋顶补一点反射光，保留叶色、亮部和云层。
 floor=low*grad(across,.267,.722)
 shine=grad(y,.006,.133)*(1.-grad(y,.326,.727))
 detail=(.007+.039*low+.026*floor)*shine
 cold=blur(pave,.93*w/1080)*floor*grad(y,.125,.3)*(1.-grad(y,.57,.704))
 metal=blur(green,.77*w/1080)*low*shine
 bounce=detail+metal*.062
 a=1.0-grad(y,.58,.902)
 u,v,w1=cv2.split(q)
 cq=cv2.merge([u+(bounce+(.139*cold))*a,v+(.902*bounce+(.158*cold))*a,w1+(1.076*bounce+(.174*cold))*a])
 fog=low*grad(y,.053,.18)*(1.-grad(y,.304,.58))*.061
 bright=luminance(cq)
 cq=cq*(1.-fog[:,:,None])+bright[:,:,None]*fog[:,:,None]
 return sat(q+(cq-q)*amt)

def landscape(image,f,strength=1.,grain=1.):
 a=base(image,f,strength,grain)
 if not strength:return a
 h,w=a.shape[:2];k=w/1080
 y=luminance(a);b,gc,r=cv2.split(a)
 x=np.linspace(-1,1,w,dtype='f')[None,:]
 v=np.linspace(-1,1,h,dtype='f')[:,None]
 bg=np.clip((-v-.47)*2.,0,1)
 mid=np.exp(-2.66*x*x-7.8*(v+.165)**2).astype('f')
 forest=grad(gc-b,.008,.113)*grad(gc-r,-.053,.057)
 concrete=grad(y,.36,.596)*grad(.18-(r-b),-.03,.133)
 walls=grad(r-gc,.041,.24)*grad(y,.16,.5)
 shine=grad(y,.23,.651)
 contrast=knee(y,[2,7,21,45,98,162,210,237,249,253])
 contrast+=(y-blur(y,24.*k))*.24+(y-blur(y,2.2*k))*.126
 contrast+=mid*(.013+.055*shine)+.014*concrete
 contrast-=bg*.034+.007
 dark=1.-grad(y,.17,.53)
 green=forest*(.75+.25*dark)
 satlevel=.875+.22*walls+.097*mid
 rr=contrast+(r-y)*satlevel-.042*green-.019*bg-.021*dark+.003
 gg=contrast+(gc-y)*satlevel+.0096*green+.008*dark+.004*mid
 bb=contrast+(b-y)*satlevel+.047*green+.021*dark+.008*walls+.027*bg+.013*concrete
 q=cv2.merge([bb,gg,rr])
 result=sat(a+(q-a)*(.845*strength))
 return canopy(image,result,strength)
def preset():
 g.CUTS[8]=553;g.CUTS[9]=601
 g.CLIPS[8]='09B_Campus'
 g.process=landscape
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('frames',type=Path);p.add_argument('media',type=Path)
 p.add_argument('--png',type=Path)
 p.add_argument('--strength',type=float,default=1.)
 p.add_argument('--grain',type=float,default=1.)
 p.add_argument('--replace',action='store_true')
 a=p.parse_args();preset()
 g.export(a.frames,a.media,[9],a.strength,a.grain,a.png,a.replace)
