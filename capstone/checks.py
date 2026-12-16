from lab import *
import shutil,datetime
pnpm=shutil.which('pnpm.cmd'); assert pnpm
rows=[]
for a in ['run typecheck','run test','run test:e2e:finals','run test:e2e:incident-maintenance','exec tsc -b','exec eslint src/components/review src/api/review.ts src/components/ai/AiWorkbench.tsx src/components/ai/ReviewQueue.tsx src/pages/Work/ItemDetail.tsx','run lint','run build']:
    start=time.perf_counter()
    cmd='pnpm '+a
    if a.startswith('run ') and a not in ('run lint','run build'):
        assert a.split()[1] not in json.loads((F/'package.json').read_text('utf-8'))['scripts']
    r=sp.run([pnpm,*a.split()],cwd=F,capture_output=True,env={**os.environ,'npm_config_offline':'true','NO_COLOR':'1'})
    log=(r.stdout+r.stderr).decode('utf8','replace').replace(str(P),'[worktree]').replace(str(Path.home()),'[home]')
    out='frontend-'+str(len(rows)+1)+'.txt'
    (E/out).write_text(log,encoding='utf8')
    rows.append(dict(command=cmd,exit=r.returncode,log=out,elapsed_sec=round(time.perf_counter()-start,2),time=datetime.datetime.now().astimezone().isoformat()))
    (E/'frontend.json').write_text(json.dumps(rows,indent=2),encoding='utf8')
    print(cmd,r.returncode,flush=True)
