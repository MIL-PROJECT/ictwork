from demo import *
from e2e import *
from contextlib import contextmanager
extra='모든 좌석 사용 불가, 회의 진행 불가'
@contextmanager
def take(name):
    folder=T/'clips'/name;folder.mkdir(exist_ok=True,parents=True)
    with browser(video=folder) as p:
        try: yield p
        except:
            snap(p,name+'-issue');print(p.locator('body').inner_text()[:400],flush=True);raise
        finally:
            p.wait_for_timeout(600)
def on(p,i):
    q=ticket(p,i);q('impact-input').wait_for()
    align(p,q('impact-review'),87);return q
def save(p,button,endpoint):
    with p.expect_response(lambda r:r.url.endswith('/'+endpoint) and r.request.method=='POST',timeout=8500) as resp:
        p.get_by_test_id('impact-'+button).click()
    assert resp.value.ok,(resp.value.status,resp.value.text()[:125]);p.wait_for_timeout(950)
def fold(q,name,top=125):
    el=q('impact-'+name)
    if el.get_attribute('open')==None:el.locator('summary').click()
    align(el.page,el,top)
def flowUI():
    f=feeds();i=f['main'];u=User()
    with take('journey') as p:
        q=on(p,i);snap(p,'input')
        first=run(p,'');js('main-1.json',first)
        align(p,q('impact-review'),86);snap(p,'ambiguity')
        print('first',first,flush=True);p.wait_for_timeout(1250)
        if not q('impact-last-decision').count() and not any(x['action']=='HOLD' for x in inspect(i,u)['history']):
            q('impact-hold').click();q('impact-decision-note').fill('현재도 연결이 끊기는지, 모든 좌석에 영향이 있는지 확인합니다.')
            p.wait_for_timeout(900);save(p,'hold-confirm','decide')
        old=inspect(i,u); logcase('HOLD','NORMAL unchanged, only HOLD event',[old['priority'],old['history'][-1]['action']],old['priority']=='NORMAL' and old['history'][-1]['action']=='HOLD',target=i)
        align(p,q('impact-review'),81);q('impact-input').fill(extra);p.wait_for_timeout(1450)
        r=run(p,extra);js('main-2.json',r)
        print('second',r,flush=True);align(p,q('impact-review'),89);snap(p,'supplement')
        p.wait_for_timeout(1300); q('impact-open-source').click();p.wait_for_timeout(900);snap(p,'original-expanded')
        if r['result']['decision']=='URGENT' and not r['result']['fallback']:
            save(p,'accept','decide')
        else:
            q('impact-edit').click();q('impact-priority-URGENT').click();q('impact-decision-note').fill('전 좌석 중단과 회의 차질을 확인해 긴급으로 정합니다.');save(p,'edit-confirm','decide')
        check=inspect(i,u);js('main-decided.json',check)
        logcase('DECIDE','URGENT, not automatically received',[check['priority'],check['status'],check['history'][-1]['action']],check['priority']=='URGENT' and check['status']=='RECEIVED',target=i)
        align(p,q('impact-review'),120);snap(p,'decided')
        fold(q,'sources');snap(p,'sources')
        anchors=q('impact-similar').locator('a')
        print('related',anchors.all_text_contents(),flush=True)
        if anchors.count():
            anchor=anchors.first
            href=anchor.get_attribute('href')
            with p.expect_popup(timeout=3000) if anchor.get_attribute('target')=='_blank' else nullcontext() as pg:
                anchor.click()
            pop=pg.value if pg else p
            pop.wait_for_timeout(1100);snap(pop,'open-source')
            logcase('OPEN','opens referenced work',href,href in pop.url and '비공개대조' not in pop.locator('body').inner_text(),target=i)
            if pop!=p:pop.close()
            else:q=on(p,i)
        fold(q,'handoff',94); draft=q('impact-handoff-draft')
        print('draft',draft.input_value(),flush=True)
        draft.fill(draft.input_value()+'\n확인 사항 · 전 좌석에서 회의 진행이 불가능합니다. 대체 회의실을 함께 확인해 주세요.')
        snap(p,'handoff');p.wait_for_timeout(1500)
        save(p,'handoff-record','handoff')
        fold(q,'history',80);snap(p,'history')
        logcase('HANDOFF','edited draft persisted',inspect(i,u)['history'][-1]['action'],inspect(i,u)['history'][-1]['action']=='HANDOFF',target=i)
def closeUI():
    i=feeds()['main']; u=User()
    with take('closing') as p:
        q=ticket(p,i);fold(q,'close-fold')
        q('impact-close-note').fill('요청자와 모든 좌석의 정상 연결 및 회의 재개를 재확인했습니다.')
        snap(p,'prior-close');p.wait_for_timeout(950)
        save(p,'close','close')
        fold(q,'history',81);snap(p,'closed')
        s=inspect(i,u);js('final-state.json',s)
        r=u.call('/ai/review/%s/close'%i,dict(version=s['version'],note='재입력'))
        logcase('CLOSE','one confirmation and repeat conflict',[s['status'],r.status_code],s['status']=='DONE' and sum(x['action']=='CLOSE' for x in s['history'])==1 and r.status_code==409,target=i)
        p.get_by_text('결재 이력',exact=True).last.scroll_into_view_if_needed();p.wait_for_timeout(650);snap(p,'approvals')
def faults():
    i=feeds()['fault'];u=User()
    with take('recovery') as p:
        q=on(p,i); answer='정상 이용 중'
        mode('DOWN');start=stamp()
        try:
            err=run(p,answer);align(p,q('impact-review'),88);snap(p,'failure')
            logcase('FAIL-UI','503, LOCAL, unchanged input',err,err['result']['errorCode']=='HTTP_503' and err['result']['fallback'] and q('impact-input').input_value()==answer and err['e2e_ms']<20000,'controlled proxy returns 503',i)
            fold(q,'sources',78);snap(p,'failure-source');p.wait_for_timeout(1450)
        finally:mode('PASS')
        back=stamp();clock=time.perf_counter();align(p,q('impact-review'),86)
        r=run(p,answer);elapsed=round((time.perf_counter()-clock)*1000);align(p,q('impact-review'),89)
        snap(p,'recovered');p.wait_for_timeout(1200)
        if r['result']['decision']=='NORMAL':save(p,'accept','decide')
        s=inspect(i,u);js('recovery.json',dict(injected_at=start,restored_at=back,restoration_ms=elapsed,error=err,retry=r,after=s))
        logcase('RESTORE','OLLAMA NORMAL, one ACCEPT under 30s',[r,elapsed],r['result']['provider']=='OLLAMA' and elapsed<30000 and sum(x['action']=='ACCEPT' for x in s['history'])==1,'same input, manual retry',i)
from contextlib import nullcontext
if __name__=='__main__':
    {'main':flowUI,'close':closeUI,'fault':faults}[sys.argv[1]]()