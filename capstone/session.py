"""Control only the local, isolated W15 services. Never attach to arbitrary listeners."""
from lab import *
import psutil
services={'mysql':13385,'ollama':12465,'relay':12466,'spring':18085}
def own(name):
    path=T/(name+'.pid')
    if not path.exists():return False
    try:
        proc=psutil.Process(int(path.read_text()))
        return Path(proc.cwd()).resolve()==T and any(c.status=='LISTEN' and c.laddr.port==services[name] and c.laddr.ip=='127.0.0.1' for owner in [proc]+[p for p in proc.children() if name=='mysql' and p.name().lower()=='mysqld.exe'] for c in owner.net_connections(kind='tcp'))
    except psutil.NoSuchProcess:return False
def wait(name):
    for _ in range(140):
        if own(name):
            if name!='spring':return
            try:
                if urllib.request.urlopen(base+'/signin',timeout=2).status==200:return
            except Exception:pass
        time.sleep(.5)
    raise RuntimeError(name+' unavailable')
def start():
    if not (T/'db').exists() or not (E/'fixture.json').exists():raise RuntimeError('use a prepared synthetic W15 lab')
    for key,port in services.items():
        if portopen(port) and not own(key):raise RuntimeError(f'foreign port {port}')
    for name,svc in [('mysql',mysql),('ollama',ollama),('relay',lambda:spawn('relay',[sys.executable,P/'capstone/relay.py'])),('spring',lambda:server('C','qwen2.5:3b',12466))]:
        if not own(name):svc()
        wait(name)
    if (T/'mode').read_text().strip()!='PASS':raise RuntimeError('test injection in progress')
    sp.run([sys.executable,P/'capstone/demo.py'],check=True)
if __name__=='__main__':
    if sys.argv[1]=='demo':start()
    elif sys.argv[1]=='stop':
        for name in reversed(services):
            if own(name):stop(name)
    else:
        state={k:own(k) for k in services};print(state);sys.exit(int(not all(state.values())))
