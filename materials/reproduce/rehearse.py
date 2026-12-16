from pathlib import Path
import os,hashlib,zipfile,json,xml.etree.ElementTree as ET,subprocess,sys
a=Path(os.environ['OMNIS_AI_WORK'])
test=a/'rehearsal'
test.mkdir(exist_ok=True)
exe=next((a/'dist').glob('*.exe'))
out=a/'lab/evidence'
def sha(path):
    with path.open('rb') as x:return hashlib.file_digest(x,'sha256').hexdigest()
def manifest(z):return {s[66:]:s[:64] for s in z.read('SHA256SUMS').decode().splitlines()}
old=Path(os.environ['LOCALAPPDATA'])/'Programs/OMNIS AI Plus Studio'
assert sha(exe)==Path(str(exe)+'.sha256').read_text().split()[0]
checks={}
with zipfile.ZipFile(exe) as z:
 data=manifest(z)
 assert len(data)==len(z.namelist())-1==938
 with zipfile.ZipFile(next((a.parent/'studio-v21/dist').glob('*.exe'))) as prev:
    base=manifest(prev)
    changes=sorted(n for n in data if data[n]!=base.get(n))
    assert changes==['resources/app/package.json','resources/ictwork.war']
    for file in changes:
        prev.extract(file,test/'base');z.extract(file,test/'next')
    assert sha(test/'next/resources/ictwork.war')==sha(next(Path('src/backend/build/libs').glob('*.war')))
 checks.update(sha256=sha(exe),entries=len(data),updates=changes)
 for name,h in data.items():
    with z.open(name) as r:assert hashlib.file_digest(r,'sha256').hexdigest()==h
 print('Archive entries checked',len(data),flush=True)
 assert not any(name.endswith(('.private','credentials.json','.log','.env')) for name in data)
xmls=[ET.parse(p).getroot() for p in Path('src/backend/build/test-results/test').glob('*.xml')]
checks['tests']=[dict(suite=s.get('name'),cases=[t.get('name') for t in s.findall('testcase')]) for s in xmls]
assert sum(int(x.get('tests')) for x in xmls)==63
assert not any(int(x.get(k)) for x in xmls for k in ('skipped','errors','failures'))
checks['externalTransport']='mock only'
checks['liveLocal']='qwen2.5:3b'
checks['acceptance']=json.loads((out/'accept.json').read_text(encoding='utf8'))
checks['diagnostics']=json.loads((out/'lab-diagnostics.json').read_text(encoding='utf8'))
(out/'release-30.json').write_text(json.dumps(checks,ensure_ascii=False,indent=1),encoding='utf8')
print('Saved evidence.',flush=True)
src=Path('plus/SetupStudio.cs').read_text(encoding='utf8')
src=src.replace('Path.Combine(local,"Programs","OMNIS AI Plus Studio")','Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"base")').replace('Path.Combine(local,"OMNIS-AI-Plus-Studio-setup.log")','Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"dry.log")')
src=src[:src.index('    static void Install()')]+'''    static void Main() {
        var next=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"next");
        var changed=new List<string> { "resources/app/package.json","resources/ictwork.war" };
        var exe=Path.Combine(root,"OMNIS.exe");
        string target=Check(root,changed[1]);
        bool failed=false;
        using(var x=File.Open(target,FileMode.Open,FileAccess.Read,FileShare.None)) {
            try { Upgrade(exe,next,changed); } catch(IOException){ failed=true; }
        }
        if(!failed || changed.Any(n=>FileHash(Check(root,n))!=previous[n]))throw new Exception("rollback failed");
        Console.WriteLine("File lock rollback passed");
        Upgrade(exe,next,changed);
        Console.WriteLine("Upgrade completed");
    }
}
'''
assert 'Path.Combine(local' not in src
(test/'test.cs').write_text(src,encoding='utf-8-sig')
cc=Path(os.environ['windir'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
subprocess.run([cc,'/nologo','/target:exe','/platform:x64','/r:System.IO.Compression.dll','/r:System.IO.Compression.FileSystem.dll','/r:Microsoft.CSharp.dll','/out:test.exe','test.cs'],cwd=test,check=True)
subprocess.run([test/'test.exe'],cwd=test,check=True)
for file in changes:
 assert sha(test/'base'/file)==data[file] and sha(test/'next.backup'/file)==base[file]
checks['dryRun']='upgrade and rollback OK in a disposable copy'
(out/'release-30.json').write_text(json.dumps(checks,ensure_ascii=False,indent=1),encoding='utf8')
print('Dry run succeeded')
