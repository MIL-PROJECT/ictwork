from lab import *
import shutil,zipfile,hashlib
p=shutil.which('pnpm.cmd')
pr=sp.run([p,'run','build'],cwd=F,capture_output=True,env={**os.environ,'NO_COLOR':'1','npm_config_offline':'true'})
(E/'frontend-retry.txt').write_text((pr.stdout+pr.stderr).decode('utf8','replace').replace(str(P),'[worktree]').replace(P.as_posix(),'[worktree]'),encoding='utf8')
print('FRONTEND EXIT',pr.returncode,flush=True)
assert pr.returncode==0
for _ in range(220):
    if (E/'verified-build.json').exists():break
    time.sleep(1)
assert json.loads((E/'verified-build.json').read_text())['exit']==0
cmd=[sys.executable,P/'capstone/lab.py','gradle','repack','bootWar','-x','buildFrontend']
r=sp.call(cmd);print('WAR EXIT',r,flush=True);assert r==0
war=next((B/'build/libs').glob('*.war'))
with zipfile.ZipFile(war) as z:
    assets=[p for p in (F/'dist').rglob('*') if p.is_file()]
    assert all(z.read('WEB-INF/classes/static/'+p.relative_to(F/'dist').as_posix())==p.read_bytes() for p in assets)
    assert 'WEB-INF/classes/kr/ictwork/ai/review/ReviewPolicy.class' in z.namelist()
(E/'repack.json').write_text(json.dumps(dict(frontend=pr.returncode,war=r,assets=len(assets),war_sha256=hashlib.sha256(war.read_bytes()).hexdigest()),indent=1),encoding='utf8')
sp.run([sys.executable,P/'capstone/policy.py','both'],check=True)
