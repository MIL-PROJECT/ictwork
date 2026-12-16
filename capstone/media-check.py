from lab import *
import imageio_ffmpeg,hashlib,re,csv
f=D/'OMNIS_시연_5분.mp4'; ff=imageio_ffmpeg.get_ffmpeg_exe()
d=T/'screening';d.mkdir(exist_ok=True)
def run(a):
    r=sp.run([ff,'-v','info','-y','-nostdin',*a],capture_output=True)
    assert r.returncode==0
    return r.stderr.decode('utf8','replace')
s=run(['-i',str(f),'-af','volumedetect','-f','null','-'])
out=[r.strip() for r in s.replace('\r','\n').splitlines() if any(k in r for k in ['Duration:','Stream #0:0','Stream #0:1','mean_volume','max_volume','frame=','error during'])]
print(out[:3],out[-3:],flush=True)
assert 'Audio: aac' in s and 'Video: h264' in s
elapsed=0
for i,r in enumerate(csv.DictReader((D/'장면.tsv').open(encoding='utf8'),delimiter='\t'),1):
    length=int(r['길이'])
    run(['-ss',str(elapsed+length*.58),'-i',str(f),'-frames:v','1','-vf','scale=640:390',str(d/f'{i:02d}.png')])
    elapsed+=length
(E/'video-check.json').write_text(json.dumps(dict(sha256=hashlib.sha256(f.read_bytes()).hexdigest(),decode_exit=0,log=out[:7]+out[-4:],samples=14),indent=1),encoding='utf8')
