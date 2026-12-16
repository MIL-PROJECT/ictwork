from trial import *
from concurrent.futures import ThreadPoolExecutor
def mode(v):
    assert v in ('PASS','DOWN','BAD','DELAY')
    (T/'mode').write_text(v)
def feeds():
    f=E/'fixture.json'
    if f.exists():return json.loads(f.read_text('utf-8'))
    sender=User('sender')
    cases={'source':sender.request('회의실 인터넷 점검 이력','지난달 예약 시간에 연결을 확인했습니다. 지금 모든 좌석이 정상입니다.'),
    'restricted':User('outsider').request('회의실 인터넷 비공개대조','비공개대조 시설실에만 보이는 가상 요청입니다',3),
    'none':sender.request('견적서 글꼴 수리','문서 서식이 불규칙합니다.'),
    'main':sender.request('회의실 인터넷 연결 문의','연결이 이상해요'),
    'fault':sender.request('회의실 네트워크 문의','회의실 네트워크 중단 없음. 정기 점검 문의'),
    'edit':sender.request('회의실 인터넷 상태','어제는 불통이었고 지금은 정상입니다'),
    'demo':sender.request('회의실 접속 문의','회의실 전체 인터넷을 지금 쓸 수 없어요')}
    js('fixture.json',cases);return cases
def logcase(n,expected,observed,ok,conditions='',target=None):
    row=dict(case_id=n,time=stamp(),version='a72a71e+W15 V46',expected=expected,observed=observed,passed=bool(ok),conditions=conditions,item_id=target)
    with (E/'integration.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps(row,ensure_ascii=False,default=str)+'\n')
    print(n,bool(ok),str(observed)[:134],flush=True)
def inspect(i,user=None):
    u=user or User(); it=u.item(i)
    d={k:it[k] for k in ['id','version','status','approvalInProgress','priority','receivedByName','plannedByName','completedAt','plan']}
    d['docs']=[{k:v for k,v in x.items() if k in ('id','docType','type','status','round','version','steps','rounds','reason')} for x in it['docs']]
    d['history']=u.get(f'/ai/review/{i}')['history']
    return d
def checks():
    f=feeds();u=User();o=User('outsider');m=User('manager');mode('PASS')
    i=f['edit'];p=f'/ai/review/{i}'; body=dict(version=u.item(i)['version'],serviceImpact='모두 이용 가능')
    before=len((E/'transport.jsonl').read_text('utf-8').splitlines()) if (E/'transport.jsonl').exists() else 0
    out=[o.call(p).status_code,o.call(p+'/analyze',body).status_code,u.call('/ai/review/%s/support'%f['restricted']).status_code,u.call('/work/items/%s'%f['restricted']).status_code,u.call('/ai/review/%s/analyze'%f['restricted'],body).status_code]
    after=len((E/'transport.jsonl').read_text('utf-8').splitlines()) if (E/'transport.jsonl').exists() else 0
    logcase('DENY','5x403/404, 0 model calls', [out,after-before],all(x in [403,404] for x in out) and before==after,'other department',i)
    spath='/ai/review/%s/support'%f['main']
    support=u.get(spath);js('support.json',support)
    ids=[r['id'] for r in support['similar']]
    opened=[u.get(x['href'])['request']['title']==x['title'] for x in support['similar']]
    logcase('SOURCE','visible source opens, no canary',[ids,opened],f['source'] in ids and f['restricted'] not in ids and all(opened),'title overlap',f['main'])
    no=u.get('/ai/review/%s/support'%f['none'])
    logcase('NO-SOURCE','no match',no['similar'],no['similar']==[],'unrelated title',f['none'])
    original=u.item(f['main']);logcase('DRAFT','current title, ID, assignee, missing receipt & plan',support['draft'],all(x in support['draft'] for x in (original['request']['title'],'#'+str(original['id']),original['request']['assignees'][0]['name'],'접수자','작업 계획')),'before receipt',f['main'])
    bad=u.call(p+'/analyze',dict(body,serviceImpact='가'*2001))
    logcase('BOUND','400',bad.status_code,bad.status_code==400,'2001 characters',i)
    r=u.get(p+'/analyze',body)
    response=u.item(i)
    logcase('NO-AUTO','priority and version unchanged',[response['version'],response['priority'],r['result']['provider']],response['version']==body['version'] and response['priority']=='NORMAL','generated only',i)
    d=dict(version=r['version'],runId=r['runId'],action='EDIT',priority='URGENT',note='전화 확인으로 현재 사무실 전체 연결 중단을 확인했습니다.')
    wrong=m.call(p+'/decide',d)
    alt=u.call('/ai/review/%s/decide'%f['fault'],d)
    logcase('RUN-SCOPE','reject other actor and target',[wrong.status_code,alt.status_code],all(x.status_code in [400,403,409] for x in [wrong,alt]),target=i)
    r2=u.get(p+'/analyze',body)
    stale=u.call(p+'/decide',d)
    logcase('STALE','409',stale.status_code,stale.status_code==409,'newer analysis issued',i)
    d['runId']=r2['runId']
    with ThreadPoolExecutor(2) as pool:
        replies=sorted(pool.map(lambda x:x.call(p+'/decide',d).status_code,[u,User()]))
    saved=inspect(i,u)
    js('edit.json',saved)
    logcase('RACE','204+409 and 1 EDIT',[replies,saved['priority']],replies==[204,409] and saved['priority']=='URGENT' and len([x for x in saved['history'] if x['action']=='EDIT' and x['runId']==r2['runId']])==1,'two sessions, same user',i)
    logcase('OLDVERSION','409',(v:=u.call(p+'/analyze',body).status_code),v==409,'stale version',i)
    for feature in ('SUMMARY','PRIORITY','SIMILAR'):
        a=u.get('/ai/analysis',dict(feature=feature,title='회의실 인터넷'))
        js('existing-'+feature+'.json',a)
        safe='비공개대조' not in json.dumps(a,ensure_ascii=False)
        vis=u.get('/work/items')
        if feature=='SUMMARY':safe &= a['metrics'][2]['value']==len(vis) and a['metrics'][3]['value']==sum(x['priority']=='URGENT' for x in vis)
        if feature=='PRIORITY':safe &= a['items'][0]['priority']=='URGENT'
        logcase(feature,'visible records only, check counts or ranking',[a['summary'],len(a['items'])],safe,target=i)
    # genuine service failure through local transport; invalid response is a labelled test double.
    k=f['fault'];p=f'/ai/review/{k}'
    try:
        for status,err in [('BAD','INVALID_JSON'),('DELAY','TIMEOUT')]:
            mode(status); a=u.get(p+'/analyze',dict(version=u.item(k)['version'],serviceImpact='정상 이용 중'))
            x=a['result']
            logcase(status,err+' then manual review',a,x['fallback'] and x['decision']=='REVIEW' and x['errorCode']==err and x['latencyMs']<20000,'loopback fault injection',k)
    finally:mode('PASS')
def flow(i):
    u=User();m=User('manager')
    path='/work/items/'+str(i);prefix='/ai/review/'+str(i);steps=[dict(kind='REVIEW',accountId=1),dict(kind='APPROVE',accountId=2)]
    def current():return u.item(i)
    def state(k,exp):
        s=inspect(i,u);js(k+'.json',s);logcase(k,exp,s['status'],s['status']==exp,'same ticket',i)
        return s
    def act(endpoint,**kw):
        return u.get(path+'/'+endpoint,dict(version=current()['version'],**kw))
    a=current()
    if a['status']=='RECEIVED':
        act('receive',priority=a['priority']);state('RECEIVE','APPROVED')
    if current()['status']=='APPROVED':
        act('plan',plan=dict(slots=[dict(startDate=str(datetime.date.today()),personnelIds=[1])]))
        state('PLAN','PLANNED')
    if current()['status']=='PLANNED' and not current()['docs']:
        for name,endpoint,kw in [('SELF','complete-approval',dict(steps=[dict(kind='APPROVE',accountId=1)])),('AUTO','auto-complete',dict(autoComplete=True))]:
            r=u.call(path+'/'+endpoint,dict(version=current()['version'],**kw))
            logcase(name,'400 and no status change',[r.status_code,r.text],r.status_code==400 and current()['status']=='PLANNED','separate reviewer mode',i)
        act('complete-approval',steps=steps);state('SEND','IN_APPROVAL')
    def doc():return current()['docs'][-1]
    ep='/approvals/docs/'+str(doc()['id'])
    print('doc keys',list(doc()),flush=True)
    def verdict(actor,suffix,**kw):
        return actor.call(ep+'/'+suffix,dict(version=doc().get('version'),**kw))
    if doc()['status']=='IN_PROGRESS' and doc().get('round',1)==1:
        r=verdict(u,'approve');logcase('WRONG-ACTOR','not approved',r.status_code,not r.ok,'drafter tries manager step',i)
        r=verdict(m,'reject',reason='회의실 사용자의 정상 연결 확인이 빠졌습니다. 결과를 보완하세요.')
        if not r.ok:raise RuntimeError(r.text[:230])
        state('REJECT','PLANNED')
    if doc()['status']=='REJECTED':
        note='보완 · 전 좌석 연결과 회의 재개를 요청자와 확인했습니다. 재확인 결과를 인계합니다.'
        u.get(prefix+'/handoff',dict(version=current()['version'],note=note))
        r=u.call(ep+'/resubmit',dict(steps=steps))
        if not r.ok:raise RuntimeError(r.text[:270])
        state('RESUBMIT','IN_APPROVAL')
    if doc()['status']=='IN_PROGRESS':
        r=verdict(m,'approve')
        if not r.ok:raise RuntimeError(r.text[:270])
        state('APPROVE','DONE')
        dupe=verdict(m,'approve')
        logcase('DUPLICATE-APPROVE','second request denied',dupe.status_code,not dupe.ok,'repeat final approval',i)
if __name__=='__main__':
    mode('PASS')
    if sys.argv[1]=='checks':checks()
    if sys.argv[1]=='flow':flow(feeds()['main'])
    if sys.argv[1]=='fixture':print(feeds())