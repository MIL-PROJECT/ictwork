"""Exercise the WAR from a fresh private clone on this Windows host, with isolated services."""
from harness import *
import re,shutil,runpy,hashlib
clone=R.parent/'mac-clone/mac'
war=clone/'omnis.war'
assert hashlib.sha256(war.read_bytes()).hexdigest()==json.loads((clone/'release.json').read_text())['sha256']
def ready(name,port):
    for _ in range(165):
        if portopen(port):return
        time.sleep(1)
    raise TimeoutError(name)
if 'start' in sys.argv:
    stop('spring')
    stop('ollama')
    models=T/'mac-models'
    path=Path('manifests/registry.ollama.ai/library/qwen2.5/3b')
    dest=models/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    (models/'blobs').mkdir(exist_ok=True)
    shutil.copyfile(O/'models'/path,dest)
    m=json.loads(dest.read_bytes())
    for v in m['layers']+[m['config']]:
        blob=Path('blobs')/v['digest'].replace(':','-')
        if not (models/blob).exists():shutil.copyfile(O/'models'/blob,models/blob)
    env=dict(OLLAMA_HOST='127.0.0.1:12467',OLLAMA_MODELS=str(models),OLLAMA_NO_CLOUD='1',OLLAMA_NUM_PARALLEL='1',OLLAMA_MAX_LOADED_MODELS='1',OLLAMA_CONTEXT_LENGTH='4096',OLLAMA_KEEP_ALIVE='5m',OLLAMA_NOPRUNE='1')
    spawn('ollama',[O/'ollama/ollama.exe','serve'],env)
    ready('ollama',12467)
    code=spawn('bge-pull',[O/'ollama/ollama.exe','pull','bge-m3'],env,wait=True)
    print('BGE',code)
    if code:sys.exit(code)
if 'web' in sys.argv:
    with conn() as db:
        c=db.cursor()
        c.execute('CREATE DATABASE ictwork CHARACTER SET utf8mb4')
        c.execute("GRANT ALL ON ictwork.* TO 'lab'@'localhost'")
    env=spring('ictwork')
    env.update(ICTWORK_SCHEDULER_ENABLED='true')
    spawn('spring',[BIN/'java/bin/java.exe','-Dfile.encoding=UTF-8','-Xmx640m','-XX:ActiveProcessorCount=4','-jar',war,'--server.address=127.0.0.1','--server.port=18086','--spring.profiles.active=demo','--spring.flyway.locations=classpath:db/migration,classpath:db/seed,classpath:db/plus','--ictwork.ai.enabled=true','--ictwork.ai.provider=OLLAMA','--ictwork.ai.base-url=http://127.0.0.1:12467','--ictwork.ai.chat-model=qwen2.5:3b','--ictwork.ai.embed-model=bge-m3','--ictwork.review.enabled=true','--ictwork.review.variant=A','--ictwork.review.model=qwen2.5:3b','--ictwork.review.port=12467','--ictwork.plus.enabled=true','--ictwork.plus.cloud-enabled=true'],env)
    ready('spring',18086)
    time.sleep(3)
    with conn('ictwork') as db:
        raw=(clone/'launcher.py').read_text(encoding='utf8')
        token=lambda k:re.search(k+' = "([^"]+)"',raw)[1]
        c=db.cursor()
        c.execute("UPDATE account SET password_hash=%s,password_change_required=0 WHERE login_id='bn1-co1-admin' AND password_hash=%s",(token('DEMO'),token('SEED')))
        assert c.rowcount==1
if 'check' in sys.argv:
    def query(sql):
        assert sql.startswith('SELECT')
        with conn('ictwork') as db:
            c=db.cursor()
            c.execute(sql)
            return '\t'.join(str(v) for v in c.fetchone())
    check=runpy.run_path(str(clone/'selfcheck.py'))['diagnose']
    ports={'mysql':13386,'web':18086,'ollama':12467}
    result=check({n:dict(port=p) for n,p in ports.items()},lambda s:portopen(ports[s]),query,'qwen2.5:3b','bge-m3',re.search('DEMO = "([^"]+)"',(clone/'launcher.py').read_text(encoding='utf8'))[1])
    result.update(host='Windows isolated lab',actualMac=False,sha256=hashlib.sha256(war.read_bytes()).hexdigest())
    (E/'mac-clone-win-smoke.json').write_text(json.dumps(result,indent=1),encoding='utf8')
    assert result['ok']
