"""Populate the fresh local demo's history through normal application flows, once. No approvals."""
from probe import *
origin=installed() if 'installed' in sys.argv else base
u=User(origin)
assert u.me['accountId']==108 and u.get('/ai/plus/config').get('enabled')
assert len(u.get('/operations')['items'])>=16 and u.get('/ai/review/config')['enabled']
report={}
# Never insert invented AI results. Capture an actual question & actual suggestion.
talks=u.get('/ai/conversations')
if not talks:
    chat=u.get('/ai/conversations',{})
    conversation=chat['id']
    answer=u.call('/ai/conversations/'+str(conversation)+'/ask',dict(question='우리 부서 회의실 예약 관련 업무를 찾아줘'))
    answer.raise_for_status()
    report['events']=[v[6:].strip() for v in answer.content.decode('utf8').splitlines() if v.startswith('event:')]
else:conversation=talks[0]['id']
detail=u.get('/ai/conversations/'+str(conversation))
report['chatMessages']=len(detail['messages'])
review='/ai/review/850000'
history=u.get(review)
if not history['history'] and history['canAnalyze']:
    body=u.get(review+'/analyze',dict(version=0,serviceImpact='공용 회의실 한 곳의 예약 두 건이 겹쳤습니다. 대체 공간은 아직 확인 전입니다.'))
    report['analysis']={k:body['result'].get(k) for k in ('provider','fallback','decision','latencyMs','tokensIn','tokensOut')}
    report['reviewEvents']=[event['action'] for event in u.get(review)['history']]
# Example pending requests only. Random credentials are discarded, no account is approved.
sample=requests.Session()
sample.trust_env=False
sample.get(origin+'/signin',timeout=8)
r=sample.post(origin+'/api/registrations',json=dict(loginId='demo-office-guest',password='D!1z'+secrets.token_hex(5),serviceNo='00-00000000',displayName='예시온',rankCode='CPL',unitName='사무지원실(가상)',reason='[합성 예시] 신규 사용자 교육 신청 화면 시연용입니다. 승인하지 마세요.'),headers={'X-XSRF-TOKEN':sample.cookies.get('XSRF-TOKEN','')},timeout=15)
report['pendingDemoRegistration']=r.status_code
if not r.ok:print(r.text[:100])
print(report)
(E/('sample-app.json' if origin!=base else 'sample-lab.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
