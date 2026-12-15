"""全尺寸无字母版，供另配片名或二次剪辑。使用 16 位调色后画面。"""
import argparse,subprocess,time
from pathlib import Path
from master import frame_path,image,np
W,H=1440,2560
def main(a):
 count=a.end-a.start+1
 assert count>0 and a.start>0
 paths=[frame_path(a.frames,a.campus,f) for f in range(a.start,a.end+1)]
 for p in paths:assert p.is_file(),p
 assert a.audio.is_file()
 target=a.out.resolve()
 target.parent.mkdir(exist_ok=True,parents=True)
 tmp=target.with_name(target.stem+'.partial.mp4')
 # Use a small thread pool when rendering in parallel, keep timeline precision and a closed GOP.
 opts='pools=%d:frame-threads=3:log-level=warning:colorprim=bt709:transfer=bt709:colormatrix=bt709:open-gop=0:keyint=48:min-keyint=8:aq-mode=3:aq-strength=0.83:deblock=-1,-1:rc-lookahead=34:repeat-headers=0'%(a.workers)
 cmd=['ffmpeg','-nostdin','-nostats','-y','-hide_banner','-loglevel','warning','-f','rawvideo',
      '-pix_fmt','bgr48le','-s',f'{W}x{H}','-framerate','24','-i','pipe:0',
      '-ss',f'{(a.start-1)/24:.10f}','-i',str(a.audio),
      '-map','0:v:0','-map','1:a:0','-map_metadata','-1','-metadata','title=相山初霁 · 中山大学深圳校区 · 无字母版',
      '-vf','scale=out_color_matrix=bt709:in_range=pc:out_range=tv:flags=accurate_rnd+full_chroma_int+lanczos,format=yuv420p10le,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709',
      '-c:v','libx265','-tag:v','hvc1','-profile:v','main10','-pix_fmt','yuv420p10le','-preset',a.preset,
      '-crf',str(a.crf),'-x265-params',opts,'-maxrate','85M','-bufsize','128M',
      '-color_range','tv','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
      '-movie_timescale','24000','-video_track_timescale','24000',
      '-c:a','aac','-b:a','320k','-ar','48000','-ac','2','-t',f'{count/24:.10f}','-movflags','+faststart',str(tmp)]
 print('start',count,'frames',flush=True)
 start=time.monotonic()
 encoder=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 complete=0
 try:
  for p in paths:
   im=image(p)
   assert im.shape==(H,W,3) and im.dtype==np.uint16,p
   encoder.stdin.write(memoryview(np.ascontiguousarray(im,dtype='<u2')))
   complete+=1
   if complete%24==0 or complete==count:print('frames',complete,count,'seconds',round(time.monotonic()-start,2),flush=True)
 finally:
  encoder.stdin.close()
  status=encoder.wait()
 if status or complete!=count:raise RuntimeError((status,complete,count))
 tmp.replace(target)
 print('OK',target,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--frames',type=Path,required=True)
 p.add_argument('--campus',type=Path)
 p.add_argument('--audio',type=Path,required=True)
 p.add_argument('--out',type=Path,required=True)
 p.add_argument('--preset',default='slow')
 p.add_argument('--crf',type=int,default=13)
 p.add_argument('--workers',type=int,default=8)
 p.add_argument('--start',type=int,default=1)
 p.add_argument('--end',type=int,default=768)
 main(p.parse_args())
