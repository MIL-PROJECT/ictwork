"""Run only against the isolated lab. Simulate loss of its own inference service."""
from probe import *
u=User(base)
results={}
def ask(mode,text):
    return u.get('/ai/plus',{'mode':mode,'text':text})
def compact(b):
    return {k:b[k] for k in ('provider','elapsedMs','warning','runId')}
before=ask('OPS','회의실')
results['before']=compact(before)
stop('ollama')
try:
    assert not portopen(12467)
    lost=ask('OPS','회의실')
    results['stopped']=compact(lost)
    assert lost['provider']=='LOCAL' and lost['warning'] and lost['sources']==before['sources']
finally:ollama()
for _ in range(60):
    if portopen(12467):break
    time.sleep(.3)
time.sleep(1)
after=ask('OPS','회의실')
results['recovered']=compact(after)
assert before['provider']==after['provider']=='OLLAMA'
results['cached']=[compact(ask('OPS','')) for _ in range(2)]
assert '90초' in results['cached'][1]['warning']
other=User(base,'bn1-co1-s1-m1')
assert not other.get('/ai/plus',dict(mode='APPROVAL',text='회의실 예약 안내문 검토'))['sources']
results['otherApproval']='not visible'
focus=u.get('/ai/plus',dict(mode='TODAY',focusId=850000))
assert len(focus['sources'])==1
results['focus']=focus['sources']
outside=u.get('/ai/plus',dict(mode='TODAY',focusId=99999999))
assert not outside['sources']
assert u.call('/ai/plus',dict(mode='TODAY',focusId=-1)).status_code==400
results['invalidFocus']='no evidence / 400'
results['queries']={}
for mode,text in zip(list(modes)[:8],['긴급','회의실','회의','문서','노트북','교육','회의실','사무']):
    b=ask(mode,text)
    results['queries'][mode]=dict(count=len(b['sources']),provider=b['provider'])
print(results)
(E/'recovery.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
assert all(o['count'] for o in results['queries'].values())
