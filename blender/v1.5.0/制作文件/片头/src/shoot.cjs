// Offline capture of the opening. usage: node shoot.cjs <outdir> still <beat|fNNN> ...   |   node shoot.cjs <outdir> frames <from> <to> <step> <offset> <minSamples> <maxSamples>
// No profile, no network: the page is a local file.
const fs=require('fs'),path=require('path'),{pathToFileURL}=require('url');
const {chromium}=require(process.env.PW_CORE || 'playwright');
function writeFrame(pathname, data) {
 const tmp = pathname + '.' + process.pid + '.tmp';
 try { fs.writeFileSync(tmp, data); fs.renameSync(tmp, pathname); }
 finally { if (fs.existsSync(tmp)) fs.unlinkSync(tmp); }
}
const gpuFlags=JSON.parse(process.env.SYSU_CHROMIUM_FLAGS || '["--force_high_performance_gpu"]');
const dir=__dirname,out=process.argv[2],mode=process.argv[3],args=process.argv.slice(4);
const J=f=>JSON.parse(fs.readFileSync(path.join(dir,f),'utf8'));
(async()=>{
 fs.mkdirSync(out,{recursive:true});
 const b=await chromium.launch({executablePath:process.env.CHROME,args:[...gpuFlags,'--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist','--enable-gpu-rasterization','--disable-lcd-text','--force-color-profile=srgb','--allow-file-access-from-files','--font-render-hinting=none']});
 const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:2,offline:true});
 p.on('pageerror',e=>{console.error('PAGE ERROR',e.stack||e);process.exitCode=2});p.on('console',m=>console.log('page:',m.text()));
 await p.goto(pathToFileURL(path.join(dir,'page.html')).href);await p.addScriptTag({path:path.join(dir,'scene.js')});
 const data={timeline:J('timeline.json'),whale:J('whale.json').d,lines:J('lines.json')};
 if(fs.existsSync(path.join(dir,'track.json')))data.track=J('track.json');
 const film=process.env.FILM || path.join(dir,'..','film');if(film)data.film=fs.readdirSync(film).filter(f=>/^film_\d+\.png$/.test(f)).sort().map(f=>pathToFileURL(path.join(film,f)).href);
 const info=await p.evaluate(d=>init(d),data);if(mode==='still')console.log(JSON.stringify(info));
 const cut=process.env.CUT?{clip:{x:0,y:0,width:1080,height:1920,scale:+process.env.CUT}}:{};
 const cdp=await p.context().newCDPSession(p);await cdp.send('Emulation.setDeviceMetricsOverride',{width:1080,height:1920,deviceScaleFactor:2,mobile:false}); // without this the second session hands back a 1x picture
 const shot=async f=>{const r=await cdp.send('Page.captureScreenshot',{format:'png',optimizeForSpeed:true,...cut});writeFrame(f,Buffer.from(r.data,'base64'))};
 const T=data.timeline,b2t=x=>T.t0+x*T.beat;
 if(mode==='still'){for(const a of args){const n=a[0]==='f'?+a.slice(1):Math.round(b2t(+a)*T.fps),t=a[0]==='f'?n/T.fps:b2t(+a);await p.evaluate(([t,n])=>render(t,n),[t,n]);await shot(path.join(out,`s_${a}.png`))}}
 else{
  const [from,to,step,off,lo,hi]=args.map(Number),half=.5/T.fps*.92; // shutter open for most of the 1/48 s, split evenly around the frame time
  const list=[];
  for(let n=from+off;n<to;n+=step){
   const t=n/T.fps,m=await p.evaluate(([t,h])=>motion(t,h),[t,half/2]),k=Math.max(lo,Math.min(hi,Math.ceil(m/1.7)));if(process.env.COUNT){list.push([n,k,+m.toFixed(1)]);continue} // one sample per 1.7 px of the fastest movement
   for(let j=0;j<k;j++){const u=k===1?0:((j+.5)/k*2-1)*half/2;await p.evaluate(([t,n])=>render(t,n),[Math.max(0,t+u),n]);await shot(path.join(out,`f_${String(n).padStart(4,'0')}_${String(j).padStart(2,'0')}.png`))}
   writeFrame(path.join(out,`f_${String(n).padStart(4,'0')}.ok`),String(k));list.push([n,k,+m.toFixed(1)]);
  }
  console.log(JSON.stringify(list));
 }
 await b.close();
})().catch(e=>{console.error(e);process.exit(1)});
