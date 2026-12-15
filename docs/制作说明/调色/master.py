"""《相山初霁》高精度合成与发布拷贝。与 filmgrade.py 同目录。

python master.py --frames Graded --campus GradedWide --titles Titles --audio After_Rain.wav --out Xiangshan.mp4
"""
import argparse,time,sys,subprocess
from pathlib import Path
from filmgrade import cv2,np,image
def frame_path(d,w,f):
 return (w if w and 553<=f<=600 else d)/('D_%04d.png'%f)
def composite(q,plate=None):
 assert q.ndim==3 and q.shape[2]==3
 h,w=q.shape[:2]
 assert w*16==h*9,('9:16',w,h)
 if q.dtype==np.uint8:q=q.astype(np.uint16)*257
 assert q.dtype==np.uint16
 if w!=1080:
  # At 1440 px use a gentle optical low-pass ahead of Lanczos reduction.
  if w>1080:
   r=.356*w/1080
   q=cv2.GaussianBlur(q,(0,0),r,borderType=cv2.BORDER_REFLECT)
  q=cv2.resize(q,(1080,1920),interpolation=cv2.INTER_LANCZOS4)
 if plate is not None:
  p=cv2.imdecode(np.fromfile(str(plate),np.uint8),cv2.IMREAD_UNCHANGED)
  assert p is not None and p.shape==(1920,1080,4),str(plate)
  if p.dtype==np.uint8:p=p.astype(np.uint16)*257
  x,y,w,h=cv2.boundingRect((p[:,:,3]>0).astype(np.uint8))
  if w and h:
   p=p[y:y+h,x:x+w]
   dest=q[y:y+h,x:x+w]
   a=p[:,:,3:4].astype(np.float32)/65535.
   dest[:]=np.rint(dest*(1.-a)+p[:,:,:3]*a).clip(0.,65535.).astype(np.uint16)
 return np.ascontiguousarray(q,dtype='<u2')
def encode(stream,audio,n,output,seek=0.,crf=15,preset='slow',nthreads=6):
 output=output.resolve()
 output.parent.mkdir(parents=True,exist_ok=True)
 tmp=output.with_name(output.stem+'.partial.mp4')
 cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','warning','-stats_period','30','-y',
      '-f','rawvideo','-pix_fmt','bgr48le','-s','1080x1920','-framerate','24','-i','pipe:0',
      '-ss',f'{seek:.9f}','-i',str(audio),
      '-map','0:v:0','-map','1:a:0','-map_metadata','-1','-metadata','title=相山初霁 · 中山大学深圳校区',
      '-vf','scale=out_color_matrix=bt709:in_range=pc:out_range=tv:flags=accurate_rnd+full_chroma_int+lanczos,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
      '-c:v','libx264','-preset',preset,'-crf',str(crf),'-threads',str(nthreads),
      '-profile:v','high','-level:v','4.2','-g','48','-keyint_min','12','-bf','3',
      '-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709:aq-mode=3:aq-strength=0.86:deblock=-1,-1:rc-lookahead=45',
      '-maxrate','45M','-bufsize','52M','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-color_range','tv',
      '-movie_timescale','24000','-video_track_timescale','24000',
      '-c:a','aac','-b:a','256k','-ar','48000','-ac','2','-t',f'{n/24:.9f}','-movflags','+faststart',str(tmp)]
 t0=time.monotonic()
 print('encode',n,'frames to',output,flush=True)
 enc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 count=0
 try:
  for q in stream:
   assert q.shape==(1920,1080,3) and q.dtype==np.uint16
   enc.stdin.write(memoryview(q))
   count+=1
   if count%24==0 or count==n:print(count,n,'elapsed',round(time.monotonic()-t0,1),flush=True)
 finally:
  enc.stdin.close()
  status=enc.wait()
 if status or count!=n:raise RuntimeError((status,count,n))
 tmp.replace(output)
 print('OK',output,flush=True)
def make(args):
 numbers=range(args.start,args.end+1)
 for f in numbers:
  path=frame_path(args.frames,args.campus,f)
  assert path.is_file(),path
  if f>=704 and args.titles:assert (args.titles/('T_%04d.png'%f)).is_file()
 def stream():
  for f in numbers:
   q=image(frame_path(args.frames,args.campus,f))
   yield composite(q,(args.titles/('T_%04d.png'%f)) if args.titles and f>=704 else None)
 encode(stream(),args.audio,len(numbers),args.out,(args.start-1)/24,args.crf,args.preset,args.threads)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--frames',required=True,type=Path)
 p.add_argument('--campus',type=Path)
 p.add_argument('--titles',type=Path)
 p.add_argument('--audio',required=True,type=Path)
 p.add_argument('--out',required=True,type=Path)
 p.add_argument('--start',type=int,default=1);p.add_argument('--end',type=int,default=768)
 p.add_argument('--crf',type=int,default=15);p.add_argument('--preset',default='slow')
 p.add_argument('--threads',type=int,default=6)
 make(p.parse_args())
