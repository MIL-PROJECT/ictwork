from lab import *
import csv,datetime,hashlib,shutil,zipfile,platform,pymupdf as fitz,xml.etree.ElementTree as ET,re,importlib.metadata as meta
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def js(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
def load(name):return json.loads((E/name).read_text('utf-8-sig'))
def release():
    src=next((R/'submit').glob('*.pdf'))
    assert len(list((R/'submit').iterdir()))==1
    standalone=T/('independent-'+secrets.token_hex(5))
    standalone.mkdir()
    duplicate=standalone/src.name
    shutil.copy2(src,duplicate)
    assert sha(duplicate)==sha(src)
    doc=fitz.open(duplicate)
    assert not doc.needs_pass and doc.page_count==12
    pages=[]
    for i,page in enumerate(doc,1):
        pix=page.get_pixmap(matrix=fitz.Matrix(4/3,4/3),alpha=False)
        assert hashlib.sha256(pix.tobytes('png')).hexdigest()==sha(D/'previews/v5'/f'{i:02}.png')
        text=page.get_text()
        assert not any(m in text for m in ['@','202524201','C:\\','localhost','�','127.0.0.1','/Users/','http://','https://'])
        assert not page.get_links()
        assert re.search('[가-힣]',text)
        assert f'{i:02}/12' in ''.join(text.split())
        pages.append(''.join(text.split()))
    s=load('metrics.json')
    for k,p in [('B',6),('C',7)]:
        for v in ('A',k):
            a=s[k][v]
            for row,d in [('correct',36),('miss',12),('support',36),('normal',12),('questions',12),('false',12)]:assert str(a[row])+'/'+str(d) in pages[p-1]
    assert all(x in pages[7] for x in ['447ms','1,140ms','904ms','954ms'])
    assert all(x in pages[8] for x in ['151ms','1.23초','503'])
    assert all(x in pages[9] for x in ['15.23초','795행','3.26초','82건','92개'])
    assert all(x in pages[10] for x in ['135,142','19,882','357c53fb659c'])
    assert all(x in pages[11] for x in ['9건일치','11건일치','2,268ms','23건'])
    deck=next(D.glob('*.pptx')); video=next(D.glob('*.mp4'))
    assert sha(video)==load('video-check.json')['sha256']
    receipt=json.loads((D/'previews/v5/v5.validation.json').read_text('utf8'))
    assert sha(deck)==receipt['finalSha256']
    with zipfile.ZipFile(deck) as z:
        assert z.testzip() is None
        tables=[n for n in range(1,13) if b'<a:tbl>' in z.read(f'ppt/slides/slide{n}.xml')]
        assert tables==[2,5,6,7,8,10,12],tables
    record=dict(checked=datetime.datetime.now().astimezone().isoformat(),pdf_sha256=sha(src),standalone_copy=True,matched_renders=len(pages),external_links=0,page_numbers=True,table_values=True,pptx_sha256=sha(deck),table_pages=tables,video_sha256=sha(video))
    js(E/'submission-check.json',record);print('Standalone PDF and media',record)
def clean():
    for p in E.glob('test-*/*.xml'):
        doc=ET.parse(p);suite=doc.getroot()
        suite.attrib.pop('hostname',None)
        for node in list(suite):
            if node.tag in ('system-err','system-out','properties'):suite.remove(node)
        doc.write(p,encoding='utf-8',xml_declaration=True)
    for f in E.glob('frontend-*.txt'):
        c=f.read_text(encoding='utf-8-sig').replace(P.as_posix(),'[worktree]').replace(str(P),'[worktree]').replace(str(Path.home()),'[home]')
        f.write_text(c,encoding='utf8')
    for name in ['freeze.json','confirm-freeze.json']:
        for rec in load(name):
            assert sha(E/rec['filename'])==rec['Hash'].lower()
    for f in E.rglob('*'):
        if f.is_file() and f.suffix not in ('.png','.jpg'):
            c=f.read_text('utf-8-sig',errors='replace')
            if re.search(r'(?i)JSESSIONID=|XSRF-TOKEN=|password\s*[:=]\s*\S|Bearer\s+[a-z0-9\._]{10}|\$2[aby]\$\d+\$|-----BEGIN .*PRIVATE KEY|C:\\Users\\',c):print('CHECK FILE',f.name)
    assert not any(r['restricted_canary'] for r in map(json.loads,(E/'transport.jsonl').read_text('utf8').splitlines()))
    tests=load('verified-build.json')
    assert tests['exit']==0 and sum(int(x['tests']) for x in tests['suites'])==82
    assert all(x[k]=='0' for x in tests['suites'] for k in ['failures','skipped','errors'])
    assert load('repack.json')['war_sha256']==sha(next((B/'build/libs').glob('*.war')))
    assert load('restore-db.json')['matches']
    print('frozen data and rebuild verified')
def package():
    head='a72a71eb25375b4a7625752ea12dac6b34852b25'
    def git(*a,env=None):return sp.check_output(['git',*a],cwd=P,env=env,stderr=sp.PIPE)
    assert git('rev-parse','HEAD').decode().strip()==head
    raw=git('ls-files','-m','-o','--exclude-standard','-z').decode().split('\0')
    paths=sorted({f for f in raw if f.startswith(('src/backend/src/','src/frontend/src/','capstone/')) and not f.endswith('.pyc')})
    assert all((P/f).is_file() and not (P/f).is_symlink() for f in paths)
    idx=T/('index-'+secrets.token_hex(4))
    env={**os.environ,'GIT_INDEX_FILE':str(idx)}
    git('read-tree',head,env=env)
    git('add','--',*paths,env=env)
    patch=D/'OMNIS-W15.patch'
    patch.write_bytes(git('diff','--cached','--no-ext-diff','--binary','--full-index',head,env=env))
    check={**env,'GIT_INDEX_FILE':str(idx)+'-proof'}
    git('read-tree',head,env=check)
    git('apply','--cached','--check',str(patch),env=check)
    git('apply','--cached',str(patch),env=check)
    assert git('write-tree',env=env)==git('write-tree',env=check)
    (D/'변경파일.txt').write_text('\n'.join(paths),encoding='utf8')
    with zipfile.ZipFile(D/'OMNIS-W15-변경파일.zip','w',zipfile.ZIP_DEFLATED) as z:
        for path in paths:z.write(P/path,path)
    js(E/'versions.json',dict(head=head,branch=git('branch','--show-current').decode().strip(),patch_sha256=sha(patch),apply_to_temporary_index_verified=True,changed_files=len(paths),java=sp.run([BIN/'java/bin/java.exe','-version'],capture_output=True).stderr.decode(errors='replace').splitlines()[0],pnpm='12.6.0',node='22.18.0',lock_sha256=sha(F/'pnpm-lock.yaml'),gradle='8.6',os=platform.platform(),python=platform.python_version(),packages={n:meta.version(n) for n in ('requests','psutil','bcrypt','PyMySQL','playwright','PyMuPDF','imageio-ffmpeg')},ollama=load('confirm-paired-info.json'),packaging=load('repack.json'),feature_default=False))
    print('Patch verified on a separate index',len(paths))
if __name__=='__main__':
    clean();release();package()
    lst=sorted(f for f in E.rglob('*') if f.is_file() and f.name!='SHA256SUMS.txt')
    (E/'SHA256SUMS.txt').write_text('\n'.join(sha(f)+'  '+f.relative_to(E).as_posix() for f in lst)+'\n',encoding='utf8')
    print('evidence files',len(lst))
