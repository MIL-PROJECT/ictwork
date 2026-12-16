from harness import *
from package import digest,dist,out,studio
import zipfile
root=Path(os.environ['LOCALAPPDATA'])/'Programs'/('OMNIS AI Plus Studio' if studio else 'OMNIS AI Plus')
with zipfile.ZipFile(out) as z:
    entries=z.read('SHA256SUMS').decode().splitlines()
    assert len(entries)==len(z.namelist())-1
    assert not any('final-db' in n or n.endswith(('.log','.private','credentials.json')) for n in z.namelist())
    if root.exists():
        failures=[]
        for e in entries:
            hx,path=e.split('  ',1)
            if not (root/path).is_file() or digest(root/path)!=hx: failures.append(path)
        assert not failures,failures
    raw=sum(e.file_size for e in z.infolist())
war=next((B/'build/libs').glob('*.war'))
with zipfile.ZipFile(war) as z:
    for path in [B/'src/main/resources/db/plus/R__zy_plus.sql', B/'src/main/resources/db/plus/R__zz_plus.sql', F/'dist/index.html']:
        item=next(n for n in z.namelist() if n.endswith('/'+path.name) and (path.suffix!='.html' or 'static/index.html' in n))
        assert z.read(item)==path.read_bytes(),item
    for f in (B/'build/classes/kotlin/main/kr/ictwork/ai/plus').glob('*.class'):
        assert z.read('WEB-INF/classes/kr/ictwork/ai/plus/'+f.name)==f.read_bytes()
result=dict(installed=root.exists(),verifiedFiles=len(entries),archiveBytes=out.stat().st_size,unpackedBytes=raw,sha256=digest(out),war=digest(war))
assert result['sha256']==(dist/(out.name+'.sha256')).read_text().split()[0]
print(result)
(E/'package.json').write_text(json.dumps(result,indent=2))
