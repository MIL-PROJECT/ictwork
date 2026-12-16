"""Build AI+ exclusively from an allowlist of local binaries, a clean demo WAR and one model."""
from harness import *
import hashlib,shutil,zipfile
A=R.parent
dist=A/'dist'
dist.mkdir(exist_ok=True)
studio=bool(os.environ.get('OMNIS_AI_WORK'))
out=dist/('OMNIS-AI-Plus-Studio-Setup.exe' if studio else 'OMNIS-AI-Plus-Setup.exe')
cache=A/'runtime.zip'
def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def add(z,src,dst,sha=None):
    actual=digest(src)
    if sha and actual!=sha:raise ValueError('bad hash '+dst)
    z.write(src,dst,compress_type=zipfile.ZIP_STORED if dst.startswith('resources/models/blobs/') else zipfile.ZIP_DEFLATED,compresslevel=2)
    manifest[dst]=actual
def tree(z,src,dst):
    for f in sorted(src.rglob('*')):
        if f.is_file() and 'cuda_v12' not in f.parts:
            add(z,f,dst+'/'+f.relative_to(src).as_posix())
def basezip(z):
    for f in sorted(BIN.parent.iterdir()):
        if f.name in ('OMNIS.exe','version','LICENSE','LICENSES.chromium.html','vk_swiftshader_icd.json') or f.suffix in ('.pak','.dll','.bin','.dat'):
            add(z,f,f.name)
    tree(z,BIN.parent/'locales','locales')
    for d in ('java','mysql'):
        tree(z,BIN/d,'resources/'+d)
    add(z,BIN/'app/windows-ansi.exe','resources/app/windows-ansi.exe')
    tree(z,O/'ollama','resources/ollama')
    model='models/manifests/registry.ollama.ai/library/qwen2.5/3b'
    m=O/model
    spec=json.loads(m.read_bytes())
    add(z,m,'resources/'+model)
    for item in [spec['config'],*spec['layers']]:
        rel='models/blobs/'+item['digest'].replace(':','-')
        add(z,O/rel,'resources/'+rel,item['digest'].split(':')[1])
        if 'license' in item['mediaType']:add(z,O/rel,'resources/QWEN-LICENSE.txt')
def finish(z):
    for name in ('omnis.ico','main.cjs','legacy-schema.cjs','final-dataset.cjs'):
        add(z,P/'desktop'/name,'resources/app/'+name)
    metadata={'name':'omnis-ai-plus','version':'1.0.0','productName':'OMNIS AI+','main':'main.cjs','private':True}
    def inline(name,b):
        z.writestr(name,b);manifest[name]=hashlib.sha256(b).hexdigest()
    if studio:
        metadata.update(name='omnis-ai-plus-studio',version='3.0.0',productName='OMNIS AI+ Studio')
        inline('resources/studio.flag',b'omnis-studio-2')
    inline('resources/app/package.json',json.dumps(metadata).encode())
    inline('resources/plus.flag',b'omnis-ai-plus-1')
    war=next((B/'build/libs').glob('*.war'))
    with zipfile.ZipFile(war) as w:
        for suffix in ('PlusController.class','R__zz_plus.sql','R__zy_plus.sql','static/index.html'):
            assert any(n.endswith(suffix) for n in w.namelist()),suffix
        assert not any(n.endswith(('.private','.log','.env')) for n in w.namelist())
    add(z,war,'resources/ictwork.war')
    z.writestr('SHA256SUMS',''.join(v+'  '+k+'\n' for k,v in manifest.items()).encode())
if __name__=='__main__':
    manifest={}
    if sys.argv[1]=='base':
        with zipfile.ZipFile(cache,'w') as z:basezip(z)
        (A/'base.json').write_text(json.dumps(manifest))
        print(len(manifest),cache.stat().st_size)
    else:
        if studio and not cache.exists():cache=A.parent/'plus/runtime.zip'
        manifest=json.loads((cache.parent/'base.json').read_text())
        # Leave the PE stub at the front. Rebuild central directory offsets for .NET.
        shutil.copyfile(A/'setup-stub.exe',out)
        with zipfile.ZipFile(cache) as old,zipfile.ZipFile(out,'a') as z:
            offset=z.fp.tell()
            old.fp.seek(0)
            left=old.start_dir
            while left:
                block=old.fp.read(min(left,4*1024*1024))
                assert block
                z.fp.write(block);left-=len(block)
            z.start_dir=z.fp.tell()
            for info in old.infolist():
                info.header_offset+=offset
                z.filelist.append(info);z.NameToInfo[info.filename]=info
            finish(z)
        sha=digest(out)
        (dist/(out.name+'.sha256')).write_text(sha+'  '+out.name+'\n')
        print(sha,len(manifest),out.stat().st_size)
