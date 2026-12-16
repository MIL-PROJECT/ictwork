"""Isolated Plus harness. Runtime files remain private, outside evidence."""
from pathlib import Path
import os,sys,subprocess as sp,secrets,time,socket,json,urllib.request
P=Path(__file__).resolve().parents[1]
R=Path(os.environ.get('OMNIS_AI_WORK',Path(os.environ['W15_ROOT']).resolve()/'plus'))/'lab'
T=R/'runtime';D=R/'work';E=R/'evidence'
for path in (T,D,E):path.mkdir(parents=True,exist_ok=True)
BIN=Path(os.environ.get('W15_BIN',str(Path(os.environ['LOCALAPPDATA'])/'Programs/OMNIS Final/resources')))
O=Path(os.environ.get('W15_OLLAMA',str(Path.home()/'OMNIS-Tools/ollama')))
B=P/'src/backend'; F=P/'src/frontend'
base='http://127.0.0.1:18086'
def portopen(port):
    try:
        with socket.create_connection(('127.0.0.1',port),.3):return True
    except OSError:return False
def secret(name):
    path=T/(name+'.private')
    if not path.exists():
        with path.open('x') as f:f.write('K!8a'+secrets.token_hex(14))
    return path.read_text()
def spawn(name,cmd,env={},cwd=T,wait=False):
    log=T/(name+'.log')
    with log.open('ab') as f:
        p=sp.Popen([str(x) for x in cmd],cwd=cwd,env={**os.environ,**env},stdout=f,stderr=sp.STDOUT,stdin=sp.DEVNULL,creationflags=sp.CREATE_NO_WINDOW)
    if wait:return p.wait()
    print(name,p.pid); (T/(name+'.pid')).write_text(str(p.pid))
    return p
def stop(name):
    import psutil
    path=T/(name+'.pid')
    if not path.exists():return
    try:p=psutil.Process(int(path.read_text()))
    except psutil.NoSuchProcess:return
    if Path(p.cwd()).resolve()!=T or p.name().lower() not in ('java.exe','ollama.exe','mysqld.exe','python.exe'):raise ValueError('not a W15 process')
    if name=='mysql':
        with conn() as db: db.cursor().execute('SHUTDOWN')
    else:p.terminate()
    p.wait(15)
def mysql():
    if portopen(13386):raise RuntimeError('occupied')
    dbpath=T/'db'
    cmd=[BIN/'mysql/bin/mysqld.exe','--no-defaults','--basedir='+str(BIN/'mysql'),'--datadir='+str(dbpath),'--port=13386','--bind-address=127.0.0.1','--mysqlx=OFF','--skip-log-bin','--innodb-buffer-pool-size=64M','--max-connections=40','--console','--character-set-server=utf8mb4','--collation-server=utf8mb4_0900_ai_ci']
    fresh=not dbpath.exists()
    if fresh:
        assert spawn('init',cmd+['--initialize-insecure'],wait=True)==0
        init=T/'init.private'
        init.write_text("ALTER USER 'root'@'localhost' IDENTIFIED BY '"+secret('db')+"';\nCREATE DATABASE w15;\nCREATE DATABASE w15test;\nCREATE USER 'lab'@'localhost' IDENTIFIED BY '"+secret('lab')+"';\nGRANT ALL ON w15.* TO 'lab'@'localhost';\nGRANT ALL ON w15test.* TO 'lab'@'localhost';\n")
        cmd+=['--init-file='+str(init)]
    spawn('mysql',cmd)
def conn(db='w15'):
    import pymysql
    return pymysql.connect(host='127.0.0.1',port=13386,user='root',password=secret('db'),database=db,charset='utf8mb4',autocommit=True)
def spring(db='w15'):
    return dict(ICTWORK_INITIALPASSWORD=secret('initial')[:15],SPRING_DATASOURCE_URL=f'jdbc:mysql://127.0.0.1:13386/{db}?connectionTimeZone=%2B09:00&forceConnectionTimeZoneToSession=true&preserveInstants=false&characterEncoding=UTF-8&allowPublicKeyRetrieval=true&useSSL=false',SPRING_DATASOURCE_USERNAME='lab',SPRING_DATASOURCE_PASSWORD=secret('lab'),SPRING_DATASOURCE_HIKARI_MAXIMUMPOOLSIZE='6',SPRING_DATASOURCE_HIKARI_MINIMUMIDLE='1',ICTWORK_SCHEDULER_ENABLED='false')
def server(variant='A',model='qwen2.5:3b',port=12467):
    if portopen(18086):raise RuntimeError('occupied')
    war=BIN/'ictwork.war' if variant=='orig' else next((B/'build/libs').glob('*.war'))
    spawn('spring',[BIN/'java/bin/java.exe','-Dfile.encoding=UTF-8','-Xmx390m','-Xss512k','-XX:ActiveProcessorCount=3','-XX:+UseSerialGC','-jar',war,'--server.address=127.0.0.1','--server.port=18086',*(['--spring.web.resources.static-locations='+(F/'dist').as_uri()+'/,classpath:/static/'] if variant!='orig' else []),'--ictwork.ai.enabled=true','--ictwork.ai.provider=LOCAL','--ictwork.review.enabled='+str(variant in ('A','B','C')).lower(),'--ictwork.review.variant='+('A' if variant=='off' else variant),'--ictwork.review.model='+model,'--ictwork.review.port='+str(port),'--spring.flyway.locations=classpath:db/migration,classpath:db/seed,filesystem:'+(B/'src/main/resources/db/plus').as_posix(),'--spring.profiles.active=demo','--ictwork.plus.enabled=true','--ictwork.plus.cloud-enabled=true'],spring())
def ollama():
    if portopen(12467):raise RuntimeError('occupied')
    assert not os.getenv('OMNIS_E2E_AI_MOCK')
    spawn('ollama',[O/'ollama/ollama.exe','serve'],dict(OLLAMA_HOST='127.0.0.1:12467',OLLAMA_MODELS=str(O/'models'),OLLAMA_NO_CLOUD='1',OLLAMA_NUM_PARALLEL='1',OLLAMA_MAX_LOADED_MODELS='1',OLLAMA_CONTEXT_LENGTH='4096',OLLAMA_KEEP_ALIVE='5m',OLLAMA_NOPRUNE='1'))
if __name__=='__main__':
    action=sys.argv[1]
    if action=='mysql':mysql()
    if action=='server':server(*sys.argv[2:])
    if action=='ollama':ollama()
    if action=='stop':stop(sys.argv[2])
    if action=='gradle':
        env={**spring('w15test'),'JAVA_HOME':str(BIN/'java'),'GRADLE_USER_HOME':os.environ['GRADLE_USER_HOME']}
        args=['--max-workers=2','--no-daemon','-Dorg.gradle.jvmargs=-Xmx900m -XX:ActiveProcessorCount=3 -XX:+UseSerialGC','-Pkotlin.compiler.execution.strategy=in-process',*sys.argv[3:]]
        sys.exit(spawn(sys.argv[2],[B/'gradlew.bat',*args],env,B,True))
