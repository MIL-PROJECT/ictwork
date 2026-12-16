from journey import *
from reboot import digest
def startup(variant):
    mode('PASS');server(variant,'qwen2.5:3b',12466)
    for i in range(125):
        try:
            if requests.get(base+'/signin',timeout=2).ok:break
        except:pass
        time.sleep(.5)
    assert inspect_disabled_if_needed(variant)
def inspect_disabled_if_needed(variant):
    u=User();on=variant!='off'
    cfg=u.get('/ai/review/config')
    assert cfg['enabled']==on,cfg
    before=json.loads((E/'final-state.json').read_text('utf8'))
    with browser() as p:
        calls=[]
        p.on('request',lambda r:calls.append(r.url.split('?')[0]) if '/api/work/receipts' in r.url else None)
        page(p,'/ai')
        p.locator('button[aria-pressed]').filter(has_text='분석').first.click()
        p.wait_for_timeout(550)
        q=p.get_by_test_id('ai-review-queue')
        if on:q.wait_for()
        snap(p,'switch-'+variant)
        logcase('QUEUE-'+variant,'entry visible only when enabled',[cfg,q.is_visible(),len(calls)],q.is_visible()==on and bool(calls)==on)
        page(p,'/work/items/8?from=department')
        if on:p.get_by_test_id('impact-review').wait_for()
        visible=p.get_by_test_id('impact-review').is_visible()
        logcase('DETAIL-'+variant,'card and protected endpoint gated',[visible,u.call('/ai/review/8').status_code],visible==on and u.call('/ai/review/8').status_code==(200 if on else 404),target=8)
        if on:
            r=run(p,extra);assert r['result']['provider']=='OLLAMA'
            logcase('FINAL-REAL','D03 is real URGENT',r,r['result']['decision']=='URGENT' and not r['result']['fallback'],target=8)
            logcase('FINAL-RESTART','preserve #5 after switching',digest(inspect(5)),before==inspect(5),target=5)
    return True
def flowtest():
    u=User();s=User('sender');m=User('manager')
    for typ in ['ordinary','generated','reviewed']:
        i=s.request('업무 확인 '+typ,'정상 이용 중이며 점검 일정만 확인합니다.')
        a=f'/work/items/{i}/';b=f'/ai/review/{i}/'
        def call(act,**kwargs):return u.call(a+act,dict(version=u.item(i)['version'],**kwargs))
        if typ!='ordinary':
            r=u.get(b+'analyze',dict(version=0,serviceImpact='정상 이용 중'))
            if typ=='reviewed':u.get(b+'decide',dict(version=0,runId=r['runId'],action='HOLD',note='담당자가 현황을 한 번 더 확인합니다.'))
        assert call('receive',priority='NORMAL').ok
        slots=[dict(startDate=str(datetime.date.today()),personnelIds=[1])]
        plan=call('plan',plan=dict(slots=slots,autoComplete=True))
        if typ=='reviewed':assert call('plan',plan=dict(slots=slots,autoComplete=False)).ok
        auto=call('auto-complete',autoComplete=True)
        if typ!='reviewed':
            assert call('auto-complete',autoComplete=False).ok
        one=call('complete-approval',steps=[dict(kind='APPROVE',accountId=1)])
        numbers=[plan.status_code,auto.status_code,one.status_code]
        expect=[400]*3 if typ=='reviewed' else [204]*3
        logcase('POLICY-'+typ,str(expect),numbers,numbers==expect,'plan auto, switch auto, single actor completion',i)
        if typ=='reviewed':
            rc=call('complete-approval',steps=[dict(kind='REVIEW',accountId=1),dict(kind='APPROVE',accountId=2)])
            doc=u.item(i)['docs'][-1]
            ap=m.call('/approvals/docs/'+str(doc['id'])+'/approve',dict(version=doc['version']))
            logcase('POLICY-TWO','second actor approves',[rc.status_code,ap.status_code,u.item(i)['status']],rc.ok and ap.ok and u.item(i)['status']=='DONE',target=i)
        js('policy-'+typ+'.json',inspect(i))
    oo=User('outsider');n=lambda:len((E/'transport.jsonl').read_text('utf8').splitlines())
    before=n();denied=oo.call('/ai/review/8/analyze',dict(version=0,serviceImpact='격리 확인'))
    logcase('FINAL-DENY','404, 0 calls',[denied.status_code,n()-before],denied.status_code==404 and n()==before,target=8)
if __name__=='__main__':
    if 'both' in sys.argv:
        startup('off');stop('spring');startup('C');flowtest()
    elif 'start' in sys.argv:startup('C');flowtest()
    else:flowtest()
