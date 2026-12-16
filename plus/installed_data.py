"""Read-only count and restart checks for the AI+ demo installed by Setup.cs."""
from probe import *
import pymysql
s=Path(os.environ['APPDATA'])/'OMNIS AI Plus/service'
assert (Path(os.environ['LOCALAPPDATA'])/'Programs/OMNIS AI Plus/resources/plus.flag').read_bytes()==b'omnis-ai-plus-1'
port=int(re.search(r'(?m)^port=(\d+)',(s/'omnis-mysql.ini').read_bytes().decode('ascii',errors='ignore'))[1])
origin=installed()
u=User(origin)
assert u.get('/ai/plus/config')['enabled']
counts={}
with pymysql.connect(host='127.0.0.1',port=port,user='ictwork',database='ictwork',password=json.loads((s/'credentials.json').read_text())['app'],charset='utf8mb4') as db:
    c=db.cursor()
    c.execute('SET TRANSACTION READ ONLY')
    c.execute("select script,success from flyway_schema_history where script like 'R__z%'")
    assert len([row for row in c.fetchall() if row[1]])==2
    c.execute('show tables')
    for table, in c.fetchall():
        c.execute('select count(*) from '+table)
        counts[table]=c.fetchone()[0]
    c.execute('select count(*) from diagram where id between 840000 and 840004 and last_version_no=2')
    assert c.fetchone()[0]==5
    db.rollback()
stage=sys.argv[1]
if stage=='restart':
    first=json.loads((E/'first.json').read_text())
    compare='department personnel equipment diagram diagram_version diagram_version_scene ict_box work_request work_item approval_doc approval_step calendar_event directive doc_node duty_placement operation_system operation_history signup_request ai_message ai_conversation ai_review_event'.split()
    assert all(first[key]==counts[key] for key in compare)
    print('unchanged',len(compare))
    assert len(u.get('/ai/review/850000')['history'])==1
    b=u.get('/ai/plus',dict(mode='SCHEDULE',text='회의'))
    assert b['provider']=='OLLAMA' and '30분' in str(b['sources'])
    print(b['provider'],b['runId'],b['elapsedMs'])
    (E/'restart-model.json').write_text(json.dumps(b,ensure_ascii=False,indent=2),encoding='utf8')
(E/(stage+'.json')).write_text(json.dumps(counts,indent=2))
print(stage,len(counts), {k:counts[k] for k in ('personnel','equipment','work_request','diagram','operation_system','approval_doc','signup_request','ai_message')})
