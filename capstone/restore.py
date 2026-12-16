"""Local synthetic w15 clone only. Does not overwrite or drop a database."""
from trial import *
import psutil,collections
ours=psutil.Process(int((T/'mysql.pid').read_text()))
assert Path(ours.cwd()).resolve()==T and ours.name().lower()=='mysqld.exe'
with conn() as db:
    cur=db.cursor()
    cur.execute('select @@port, @@datadir')
    port,path=cur.fetchone()
    assert port==13385 and Path(path).resolve()==(T/'db').resolve()
    cur.execute('select count(*) from ai_review_event where work_item_id=5')
    assert cur.fetchone()[0]==7
dest='w15_verify_'+secrets.token_hex(4)
bin=BIN/'mysql/bin'
common=['--no-defaults','-u','root','--protocol=tcp','--host=127.0.0.1','--port=13385','--default-character-set=utf8mb4']
env={**os.environ,'MYSQL_PWD':secret('db')}
start=time.perf_counter()
dump=sp.run([bin/'mysqldump.exe',*common,'--single-transaction','--set-gtid-purged=OFF','--skip-add-drop-table','--no-tablespaces','--hex-blob','w15'],env=env,capture_output=True,check=True).stdout
assert b'USE ' not in dump and b'DROP DATABASE' not in dump
with conn() as db:db.cursor().execute(f'CREATE DATABASE {dest} CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci')
restore=time.perf_counter()
sp.run([bin/'mysql.exe',*common,dest],env=env,capture_output=True,input=dump,check=True)
elapsed=time.perf_counter()
def state(name):
    tables={}
    with conn(name) as db:
        cur=db.cursor();cur.execute("SHOW FULL TABLES WHERE Table_type='BASE TABLE'")
        for table,_ in cur.fetchall():
            assert table.replace('_','').isalnum()
            cur.execute('select * from '+chr(96)+table+chr(96))
            data=sorted(hashlib.sha256(repr(x).encode()).digest() for x in cur.fetchall())
            tables[table]=[len(data),hashlib.sha256(b''.join(data)).hexdigest()]
    return tables
a,b=state('w15'),state(dest)
r=dict(at=stamp(),source='w15',isolated_copy=dest,source_tables=len(a),rows=sum(x[0] for x in a.values()),matches=a==b,differences=[k for k in a if a[k]!=b.get(k)],snapshot_bytes=len(dump),restore_ms=round((elapsed-restore)*1000),backup_and_restore_ms=round((elapsed-start)*1000),state_sha256=hashlib.sha256(json.dumps(a,sort_keys=True).encode()).hexdigest(),review_events=a['ai_review_event'][0])
print(r)
js('restore-db.json',r)
assert r['matches']
