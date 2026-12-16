from harness import *
import csv,wave,shutil,math,hashlib,re,imageio_ffmpeg
ff=imageio_ffmpeg.get_ffmpeg_exe()
v=T/'video';v.mkdir(exist_ok=True)
key='deck'
def row(n,record):
    k,title,script=record
    end,skip=25,0
    if not k.isdigit():
        clip=max((T/'clips'/k).glob('*.webm'),key=lambda f:f.stat().st_mtime)
        header=sp.run([ff,'-i',str(clip)],capture_output=True).stderr.decode('utf8','replace')
        end=float(re.search(r'Duration: 00:00:([0-9.]+)',header)[1])-.05
        skip=1.15 if k!='start' else .95
    return dict(길이=25,화면=k,시작=skip,끝=end,표제=title,대본=script,쪽=str(n))
rows=[row(n,record) for n,record in enumerate(json.loads((P/'plus/narration.json').read_text(encoding='utf8')),1)]
assert sum(int(r['길이']) for r in rows)==300
def cmd(args):
    c=sp.run([ff,'-v','error','-nostdin','-y',*map(str,args)],cwd=v,capture_output=True)
    if c.returncode:raise RuntimeError(c.stderr.decode('utf-8','replace')[:1024])
def tc(s):return '%02d:%02d'%(int(s)//60,int(s)%60)
def st(s):return '00:'+tc(s)+',%03d'%int(s*1000%1000)
def scene(n,r):
    sec=int(r['길이']);k=r['화면'];movie=(T/'clips'/k).is_dir()
    skip=float(r['시작']); last=float(r['끝'])
    if movie:src=max((T/'clips'/k).glob('*.webm'),key=lambda f:f.stat().st_mtime)
    elif k.isdigit():src=D/'previews'/key/(k.zfill(2)+'.png')
    else:src=E/'screens'/(k+'.png')
    path=T/'voice'/f'{n}.wav'
    with wave.open(str(path)) as wav: orig=wav.getnframes()/wav.getframerate()
    tempo=max(.93,orig/(sec-1.05))
    used=orig/tempo
    name=f'{n:02d}'
    dest=v/(name+'.mp4'); (v/(name+'.txt')).write_text(r['표제'],encoding='utf8')
    (v/'credit.txt').write_text('OMNIS   /   합성 업무 · 자동 조작 · 속도 편집 · 합성 음성',encoding='utf8')
    srcArgs=(['-ss',skip,'-t',last-skip,'-i',src] if movie else ['-framerate','24','-loop','1','-i',src])
    dt=(sec-.4)/(last-skip) if movie else 1
    fil=f"setpts={dt:.6f}*(PTS-STARTPTS),scale=1440:900:force_original_aspect_ratio=decrease:flags=lanczos,setsar=1,fps=24,pad=1440:972:0:(900-ih)/2:color=0x102842"
    font="fontfile='C\\:/Windows/Fonts/malgun.ttf'"
    fil+=f",drawtext={font}:textfile={name}.txt:x=32:y=923:fontsize=24:fontcolor=white,drawtext={font}:textfile=credit.txt:x=w-tw-30:y=927:fontsize=18:fontcolor=0x87E3D2,tpad=stop_mode=clone:stop_duration={sec},trim=duration={sec}"
    af=f'atempo={tempo:.6f},adelay=340:all=1,aresample=48000,apad,atrim=duration={sec}'
    sig=hashlib.sha256(src.read_bytes()+path.read_bytes()+(fil+af+r['표제']+'-v2').encode()).hexdigest()
    flag=v/(name+'.sha')
    if not (flag.exists() and dest.exists() and flag.read_text()==sig):
        cmd([*srcArgs,'-i',path,'-vf',fil,'-af',af,'-c:v','libx264','-preset','veryfast','-threads',4,'-crf',17,'-pix_fmt','yuv420p','-c:a','aac','-ar',48000,'-b:a','128k','-t',sec,dest]);flag.write_text(sig)
    print(n,k,sec,round(tempo,2),flush=True)
    return name,used
def main():
    elapsed=0;ls=[];subs=[];sc=['# OMNIS AI+ Studio · 5분 시연 대본','', '김경은 · 개인 발표용. 영상은 Microsoft Heami 합성 음성으로 읽은 시연본이다. 실제 화면 녹화를 편집하고 속도를 조절했다. 시간을 비교할 때는 원시 로그를 사용한다. 본인 낭독 시간과 청중 반응은 미확인이다.','']
    for i,r in enumerate(rows,1):
        sec=int(r['길이'])
        name,used=scene(i,r)
        sc+=['## '+tc(elapsed)+'–'+tc(elapsed+sec)+'  /  영상 장면 '+r['쪽']+'  /  '+r['표제'],'',r['대본'],'']
        ls.append("file '"+name+".mp4'")
        fragments=re.split('(?<=[.?]) ',r['대본']);count=sum(len(x) for x in fragments)
        off=elapsed+.34
        for f in fragments:
            end=off+used*len(f)/count
            subs.append(f'{len(subs)+1}\n{st(off)} --> {st(end)}\n{f}\n')
            off=end
        elapsed+=sec
    (v/'files.txt').write_text('\n'.join(ls),encoding='utf8')
    (D/'발표대본_5분.md').write_text('\n'.join(sc),encoding='utf8')
    (D/'OMNIS_시연_5분.srt').write_text('\n'.join(subs),encoding='utf-8-sig')
    dest=D/'OMNIS_시연_5분.mp4'
    # One continuous audio stream avoids priming delay at segment boundaries.
    cmd(['-f','concat','-safe',0,'-i','files.txt','-c:v','copy','-an','-movflags','+faststart',v/'frames.mp4'])
    af=[];inputs=[]
    for n,r in enumerate(rows,1):
        sec=int(r['길이']);p=T/'voice'/f'{n}.wav';inputs+=['-i',p]
        with wave.open(str(p)) as w:tempo=max(.93,w.getnframes()/w.getframerate()/(sec-1.05))
        af.append(f'[{n}:a]atempo={tempo:.6f},adelay=340:all=1,aresample=48000,apad,atrim=duration={sec},asetpts=PTS-STARTPTS[a{n}]')
    af.append(''.join(f'[a{i}]' for i in range(1,len(rows)+1))+f'concat=n={len(rows)}:v=0:a=1,alimiter=limit=0.95[a]')
    cmd(['-i','frames.mp4',*inputs,'-filter_complex',';'.join(af),'-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','128k','-t',300,'-movflags','+faststart',dest])
if __name__=='__main__':
    if len(sys.argv)>1:
        for z in sys.argv[1:]:scene(int(z),rows[int(z)-1])
    else:main()
