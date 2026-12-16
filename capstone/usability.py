from journey import *
def make():
    return User('sender').request('회의실 접속 문의',desc)
desc='회의실 전체 인터넷을 지금 쓸 수 없어요. 모든 좌석 사용 불가, 회의 진행 불가'
def measure():
    rows=[];u=User()
    with take('compare') as p:
        for n in range(3):
            for path in (('manual','assisted') if n%2==0 else ('assisted','manual')):
                i=make();q=ticket(p,i);q('impact-input').wait_for()
                p.evaluate("()=>{window.taps=[];document.addEventListener('click',e=>{if(e.isTrusted) window.taps.push(e.target.closest('button,input')?.getAttribute('data-testid')||e.target.tagName)},true)}")
                start=time.perf_counter();r=None
                if path=='manual':
                    s=p.get_by_text(desc,exact=True).first;s.scroll_into_view_if_needed();assert desc in s.inner_text()
                    p.get_by_role('button',name='우선순위 바꾸기',exact=True).first.click()
                    p.locator('#item-priority-URGENT').check()
                    btn=p.get_by_role('button',name='저장',exact=True).last
                else:
                    r=run(p,'')
                    if r['result']['quote']!=desc:
                        q('impact-open-source').click();assert desc in q('impact-source-full').inner_text()
                    else: assert desc in q('impact-quote').inner_text()
                    if r['result']['decision']=='URGENT':btn=q('impact-accept')
                    else:
                        q('impact-edit').click()
                        q('impact-priority-URGENT').check()
                        q('impact-decision-note').fill('모든 좌석에서 회의를 진행할 수 없음을 확인했습니다.')
                        btn=q('impact-edit-confirm')
                with p.expect_response(lambda a:a.url.endswith(('/priority','/decide'))) as resp:btn.click()
                assert resp.value.ok
                end=round(1000*(time.perf_counter()-start))
                valid=u.item(i)['priority']=='URGENT'
                row=dict(id=i,case=desc,path=path,iteration=n+1,ok=valid,elapsed_ms=end,events=p.evaluate('window.taps'),retyped_fields=0,navigations=0,edits=int(bool(r and r['result']['decision']!='URGENT')),holds=0,reply=r)
                rows.append(row);js('usability.json',rows)
                print(i,path,end,valid,row['events'],flush=True)
def stale():
    with browser() as p:
        q=on(p,feeds()['demo']);r=run(p,extra);q('impact-input').fill('새 정보')
        logcase('INVALIDATE','previous decision unavailable',q('impact-decision').get_attribute('data-fresh'),not q('impact-accept').is_visible() or not q('impact-accept').is_enabled(),target=feeds()['demo'])
def updated():
    u=User('sender');i=u.request('회의실 인터넷 연결 문의','연결이 이상해요')
    with take('revised') as p:
        q=on(p,i);snap(p,'new-empty');p.wait_for_timeout(600)
        rr=run(p,'');align(p,q('impact-review'));snap(p,'new-neutral')
        raw=q('impact-model-raw');v=q('impact-text').inner_text()
        logcase('NEUTRAL','no unsupported impact in primary text',[rr,v],rr['result']['decision']=='REVIEW' and raw.get_attribute('open') is None and '확인' in v and not q('impact-model-text').is_visible(),target=i)
        p.wait_for_timeout(1200);raw.locator('summary').click();snap(p,'new-untrusted');p.wait_for_timeout(920);raw.locator('summary').click()
        q('impact-input').fill(extra);p.wait_for_timeout(1350)
        r=run(p,extra);align(p,q('impact-review'));snap(p,'new-clear');p.wait_for_timeout(1500)
        js('new-ui.json',dict(id=i,first=rr,second=r))
        q('impact-input').fill('응답 변경')
        logcase('INVALIDATE','prevent prior decision',q('impact-decision').get_attribute('data-fresh'),not q('impact-accept').is_visible() or not q('impact-accept').is_enabled(),target=i)
def testing():
    i=feeds()['demo']
    with take('timings') as p:
        q=on(p,i)
        rows=[]
        for n in range(11):
            r=run(p,extra)
            rows.append(dict(**r,warmup=(n==0),trial=n))
            js('timings.json',rows);print(n,r['e2e_ms'],r['result']['decision'],flush=True)
def partial():
    with take('edge') as p:
        i=feeds()['none'];p.route('**/support',lambda r:r.abort())
        q=on(p,i);v=run(p,'정상 이용 중')
        fold(q,'sources');snap(p,'new-partial')
        logcase('PARTIAL','support blocked, output and input intact',[v['result']['provider'],q('impact-input').input_value()],q('impact-support-error').is_visible() and q('impact-result').is_visible() and q('impact-input').input_value()=='정상 이용 중',target=i)
        p.unroute('**/support');q('impact-support-retry').click();p.wait_for_timeout(550);snap(p,'new-no-source')
        logcase('SUPPORT-RETRY','retry, no results',q('impact-sources').inner_text()[:180],not q('impact-support-error').is_visible() and q('impact-result').is_visible(),target=i)
        q('impact-input').fill('재확인');q('impact-input').press('Tab')
        key=q('impact-analyze').evaluate('e=>document.activeElement===e')
        if not key:q('impact-analyze').focus()
        mode('DELAY')
        try:
            p.keyboard.press('Enter');q('impact-cancel').wait_for();p.wait_for_timeout(370);q('impact-cancel').click()
            align(p,q('impact-review'));snap(p,'new-cancel')
        finally:mode('PASS')
        p.wait_for_timeout(1000);v=run(p,'정상 이용 중')
        p.wait_for_timeout(15500)
        logcase('CANCEL','cancel, retry, late response discarded',[key,v],v['result']['provider']=='OLLAMA' and q('impact-input').input_value()=='정상 이용 중' and q('impact-decision').get_attribute('data-fresh')=='true' and not q('impact-fallback-inline').is_visible(),target=i)
def more():
    with take('queue') as p:
        page(p,'/ai');p.locator('button[aria-pressed]').filter(has_text='분석').first.click()
        a=p.get_by_test_id('ai-review-queue-item').first;a.wait_for()
        align(p,p.get_by_test_id('ai-review-queue'));snap(p,'new-queue')
        h=a.get_attribute('href');a.click();p.wait_for_timeout(870)
        logcase('QUEUE','review link',p.url,h in p.url and p.get_by_test_id('impact-review').is_visible())
        q=on(p,feeds()['none']);p.set_viewport_size(dict(width=1093,height=614));p.evaluate("document.documentElement.style.fontSize='125%'")
        q('impact-input').fill('연결 확인 요청. '*145)
        align(p,q('impact-review'),70);snap(p,'new-zoom')
        bounds=q('impact-review').evaluate('el=>[el.scrollWidth,el.clientWidth,document.documentElement.scrollWidth,window.innerWidth]')
        logcase('ZOOM-CAP','no horizontal overflow, 1000 character UI limit',[bounds,len(q('impact-input').input_value())],bounds[0]<=bounds[1]+1 and bounds[2]<=bounds[3]+1 and len(q('impact-input').input_value())==1000)
if __name__=='__main__':
    for s in sys.argv[1:]:
        try:globals()[s]()
        except Exception:
            import traceback;traceback.print_exc()
