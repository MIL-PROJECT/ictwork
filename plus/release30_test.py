"""Wait for the named dedicated build, verify packaged UI content, then run on the synthetic lab only."""
from harness import *
import time, zipfile, subprocess
def wait(log,term,limit=550):
    f=T/(log+'.log')
    for _ in range(limit):
        data=f.read_text(encoding='utf8',errors='replace')
        if 'BUILD FAILED' in data:raise RuntimeError(log)
        if term in data:return
        time.sleep(1)
    raise TimeoutError(log)
wait('b31','> Task :bootWar\n')
war=next((B/'build/libs').glob('*.war'))
with zipfile.ZipFile(war) as z:
    assert z.read('WEB-INF/classes/static/index.html')==(F/'dist/index.html').read_bytes()
server()
wait('spring','Tomcat started on port',155)
time.sleep(2)
for spec in ('agent30_eval.py final run boundary outage','agent30_ui.py','test_diagnostics.py','accept.py'):
    print('RUN',spec,flush=True)
    ret=subprocess.run([sys.executable,'-u','plus/'+spec.split()[0],*spec.split()[1:]],timeout=300)
    print('EXIT',spec,ret.returncode,flush=True)
