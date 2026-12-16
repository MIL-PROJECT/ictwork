from harness import *
import imageio_ffmpeg,hashlib,re,shutil
from PIL import Image
f=D/'OMNIS_시연_5분.mp4'
ff=imageio_ffmpeg.get_ffmpeg_exe()
def run(a):
    p=sp.run([ff,'-v','info','-xerror','-y','-nostdin',*map(str,a)],capture_output=True)
    s=p.stderr.decode('utf-8','replace')
    assert p.returncode==0,s[-750:]
    return s
data=run(['-i',f,'-af','volumedetect','-f','null','-'])
rows=[x.strip() for x in data.replace('\r','\n').splitlines() if any(k in x for k in ['Duration:','Stream #0:0','Stream #0:1','mean_volume','max_volume','frame=','error during'])]
print(rows[:3],rows[-3:],flush=True)
assert 'Duration: 00:05:00.00' in data and 'Video: h264' in data and 'Audio: aac' in data and '1440x972' in data
assert 'frame= 7200' in data
samples=Image.new('RGB',(3*430,4*294),'#b9cbdc')
for i in range(12):
    path=T/('sample-'+str(i)+'.png')
    run(['-ss',i*25+16,'-i',f,'-frames:v',1,'-vf','scale=426:288',path])
    samples.paste(Image.open(path),(i%3*430,i//3*294))
samples.save(R.parent/'video-review.png')
subs=(D/'OMNIS_시연_5분.srt').read_text(encoding='utf-8-sig')
t=re.findall(r'00:(\d\d):(\d\d),(\d\d\d)',subs)
seconds=[int(m)*60+int(s)+int(ms)/1000 for m,s,ms in t]
assert len(seconds)>60 and max(seconds)<=300 and seconds==sorted(seconds)
(E/'video-check.json').write_text(json.dumps(dict(sha256=hashlib.sha256(f.read_bytes()).hexdigest(),decode_exit=0,log=rows[:3]+rows[-4:],samples=12,cues=len(t)//2),indent=1))
for x in (f,D/'OMNIS_시연_5분.srt'):shutil.copyfile(x,R.parent/'dist'/x.name)
