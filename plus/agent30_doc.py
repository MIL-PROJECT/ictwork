"""Create, query, remove from active view, and restore a unique synthetic TXT. Lab only."""
from probe import *
from agent30_eval import compact,dump
import uuid
u=User(base)
assert base=="http://127.0.0.1:18086"
dept=u.me['departmentId']
name='사내 IT 로컬 사무실 좌석 '+uuid.uuid4().hex[:6]+'.txt'
needle='자작나무'
line='자작나무 회의실의 예약 가능 좌석은 18석입니다.'
r=u.s.post(base+'/api/doc-boxes/'+str(dept)+'/files',files={'file':(name,(line+'\n다음 예약 시간은 14시입니다.').encode(),'text/plain')},headers=u.headers(),timeout=12)
assert r.ok,(r.status_code,r.text[:128])
doc=r.json()
id=doc['id']
a='/ai/plus/agent'
request=dict(mode='DOCUMENT',text='자작나무 좌석')
ask=lambda:u.get(a,request)
def found(answer):
    return any(s['detail']==line and s['href'].endswith('file='+str(id)) for s in answer['sources'])
first=ask()
assert found(first),first
print('new file',id,first['draft'])
u.get('/ai/plus/key',dict(provider='OPENAI',apiKey='fixture-key-no-charge'))
external=u.call(a+'/preview',dict(**request,provider='OPENAI',model='gpt-4.1-mini'))
assert external.status_code==400 and needle not in external.text and u.get('/ai/plus/providers')['used']==0
url='/doc-nodes/'+str(id)
assert u.s.post(base+'/api'+url+'/trash',headers=u.headers(),timeout=10).ok
try:
    hidden=ask()
    assert not found(hidden)
finally:
    assert u.s.post(base+'/api'+url+'/restore',headers=u.headers(),timeout=10).ok
back=ask()
assert found(back)
dump('doc-lifecycle.json',dict(name=name,first=compact(first),external=external.status_code,hidden=compact(hidden),restored=compact(back)))
print('opt-in, preview refused, hidden, restored OK')
