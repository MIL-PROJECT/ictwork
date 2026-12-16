from screens import *
from agent30_eval import cases
from time import monotonic,sleep
import re
home=Path(os.environ['OMNIS_FILM_DIR']).resolve()
clips=home/'clips';clips.mkdir(exist_ok=True)
import imageio_ffmpeg,shutil
recorder=home/'recorder'/'ffmpeg-1013'/'ffmpeg-win64.exe'
recorder.parent.mkdir(parents=True,exist_ok=True)
if not recorder.exists():shutil.copyfile(imageio_ffmpeg.get_ffmpeg_exe(),recorder)
os.environ['PLAYWRIGHT_BROWSERS_PATH']=str(recorder.parents[1])
seg=sys.argv[1]
site=base.replace('18086','18087') if seg in ['overview','send','receipt','accept','history','done'] else base
USER='bn1-co1-s1-m1' if seg in ['send','history'] else 'bn1-co1-admin'
W,H=1520,760
data=dict(scene=seg,marks={},events={})
def mark(k):
    data['marks'][k]=round(monotonic()-t,3)
    print(seg,k,data['marks'][k],flush=True)
def snap(k,wait=500):
    p.wait_for_timeout(wait)
    p.screenshot(path=clips/(k+'.png'))
    txt=p.locator('body').inner_text()
    (clips/(k+'.txt')).write_text(txt,encoding='utf8')
    mark(k)
def visit(url,selector='main',ms=720):
    p.goto(site+url,wait_until='domcontentloaded')
    p.locator(selector).first.wait_for(state='visible',timeout=9000)
    p.wait_for_timeout(ms)
    p.evaluate("document.fonts.ready")
def focus(el,ms=420):
    el.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})")
    p.wait_for_timeout(ms)
def tap(el,ms=550):
    el.hover();p.wait_for_timeout(240);el.click();p.wait_for_timeout(ms)
def typein(el,s,step=3):
    el.click()
    for i in range(0,len(s),step):
        p.keyboard.insert_text(s[i:i+step]);p.wait_for_timeout(75)
    p.wait_for_timeout(320)
def nav():
    visit('/board')
    snap('board',900)
    p.wait_for_timeout(1200)
    visit('/operations?view=systems')
    snap('systems',900)
    p.wait_for_timeout(1150)
    field=p.get_by_placeholder(re.compile('체계명|코드 검색')).first
    if field.count():
        typein(field,'프린터',1);snap('printer',800)
    p.wait_for_timeout(2100)
    for tag,url in [('calendar','/calendar'),('people','/department/people'),('equipment','/department/equipment'),('docs','/department/docs'),('approval','/approvals/todo?tab=myTurn'),('tasks','/tasks?tab=department')]:
        visit(url);snap(tag,850);p.wait_for_timeout(1350)
def send():
    visit('/approvals/request','#request-content')
    snap('create')
    tap(p.get_by_text('조직도에서 부서 직접 찾기',exact=True))
    typein(p.get_by_placeholder('부서 찾기'),'유선반',1)
    tap(p.locator('button:visible').filter(has_text='추가').last)
    tap(p.get_by_text('기타',exact=True).first)
    focus(p.locator('#request-place'));snap('form')
    typein(p.locator('#request-place'),'가상 사무실 인쇄실')
    typein(p.locator('#request-content'),'공용 프린터 출력 지연 문의입니다. 대기열 상태를 확인하고 이용 안내를 부탁드립니다.')
    snap('entry',740)
    tap(p.locator('button:visible').filter(has_text='다음').last)
    snap('confirm',750)
    tap(p.locator('button:visible').filter(has_text='보내기 (본인 결재)').last,1350)
    snap('sent',850)
    print('sent',p.url,p.locator('body').inner_text()[-330:])
    visit('/tasks?tab=mine')
    snap('mine',1100);p.wait_for_timeout(1800)
def rcpt():
    visit('/approvals/receipts')
    snap('pending')
    print(p.locator('body').inner_text()[:620])
    print(p.locator('tr').nth(1).inner_html()[:1100])
def allow(route):
    req=route.request
    if not req.url.startswith((site+'/','data:','blob:')):return route.abort()
    if '/api/ai/plus' in req.url and req.method=='POST':
        path=req.url.split('/api/ai/plus',1)[1]
        if path in ('','/agent') and req.post_data_json.get('provider','OLLAMA') not in ('OLLAMA','LOCAL'):return route.abort()
        if path not in ('','/agent','/preview','/agent/preview','/key','/feedback'):return route.abort()
    route.continue_()
def response(res):
    if res.request.method=='POST' and '/api/' in res.url:
        k=res.url.split('/api/')[1].split('?')[0]
        data['events'][str(round(monotonic()-t,3))]=[k,res.status]
def run():
    global p,t,ctx,u
    with sync_playwright() as pw:
        exe=next((Path(os.environ['LOCALAPPDATA'])/'ms-playwright').glob('chromium-*/chrome-win64/chrome.exe'))
        b=pw.chromium.launch(executable_path=str(exe),headless=True,args=['--disable-background-networking','--disable-gpu','--no-first-run'])
        size={'width':W,'height':H}
        ctx=b.new_context(viewport=size,record_video_dir=str(clips/'raw'),record_video_size=size,locale='ko-KR',timezone_id='Asia/Seoul')
        ctx.route('**/*',allow)
        u=User(site,USER)
        ctx.add_cookies([dict(name=k,value=v,url=site) for k,v in u.s.cookies.items()])
        p=ctx.new_page();t=monotonic()
        p.on('response',response)
        p.on('dialog',lambda dia:dia.accept())
        p.set_default_timeout(5400)
        try:
            actions[seg]()
            mark('end')
        except Exception:
            snap('error-'+seg);print(p.url,p.locator('body').inner_text()[-440:]);raise
        finally:
            ctx.close();p.video.save_as(clips/(seg+'.webm'));b.close()
            (clips/(seg+'.json')).write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')
actions={'overview':nav,'send':send,'receipt':rcpt}

def accept():
    visit('/approvals/receipts')
    row=p.locator('tr',has_text='가상 사무실 인쇄실')
    assert row.count()==1
    focus(row);row.hover();snap('found',850)
    print('item',row.locator('a').first.get_attribute('href'))
    tap(row.get_by_text('바로 접수',exact=True))
    snap('acceptStep',780)
    assert p.locator('#item-receive-priority-NORMAL').is_checked()
    tap(p.get_by_role('button',name='바로 접수',exact=True).last,1200)
    snap('received',1200)
    visit('/tasks?tab=department')
    snap('aftertasks',850)
    link=p.get_by_text(re.compile('가상 사무실 인쇄실')).first
    if link.count():
        focus(link);snap('foundDetail')
        tap(link,900);snap('receivedDetail',1200)
    p.wait_for_timeout(1700)
    print(p.locator('body').inner_text()[-400:])
    print(p.locator('button:visible').all_inner_texts()[-9:])
    print(p.locator('input:visible,textarea:visible,select:visible').evaluate_all('els=>els.map(e=>[e.type,e.id,e.value.slice(0,35),e.placeholder])'))
def history():
    visit('/tasks?tab=mine');p.wait_for_timeout(790)
    row=p.locator('tr',has_text='가상 사무실 인쇄실').first
    focus(row);snap('historyList')
    tap(row.locator('a').first,1200);snap('historyDetail',1350);p.wait_for_timeout(1700)
    print('history',p.url)
actions.update(accept=accept,history=history)

def ai():
    get=p.get_by_test_id
    z=lambda key:get('office-agent-'+key)
    def runq(idx,key,follow=False,off=False):
        if not follow:
            if z('new').is_enabled():tap(z('new'),230)
            focus(z('input'));typein(z('input'),cases[idx][1],4)
        focus(z('run'));snap(key+'Q',460)
        provider=get('plus-home').get_by_test_id('plus-provider')
        assert provider.input_value()=='OLLAMA'
        with p.expect_response(lambda r:r.url.endswith('/ai/plus/agent') and r.request.method=='POST',timeout=62000) as event:
            tap(z('run'),220)
        res=event.value.json()
        assert res['provider']==('LOCAL' if off else 'OLLAMA'),res['provider']
        data.setdefault('results',{})[key]=[res['provider'],res['elapsedMs'],res['draft'],res['actions']]
        z('answer').wait_for()
        focus(z('result'));snap(key,680)
        if off:assert z('warning').is_visible()
        p.wait_for_timeout(1450)
    if seg=='compose':
        visit('/approvals/request','#request-content')
        focus(get('plus-edit-request'));tap(get('plus-edit-request'))
        typein(get('plus-text'),'인쇄실 공용 프린터 이용 안내문을 목요일까지 공유해 주세요.')
        snap('composeQ')
        with p.expect_response(lambda r:r.url.endswith('/ai/plus') and r.request.method=='POST',timeout=58000) as resp:tap(get('plus-run'))
        assert resp.value.ok
        draft=get('plus-draft');draft.wait_for();focus(draft);snap('composeDraft')
        old=draft.input_value()
        if '목요일' in old:draft.fill(old.replace('목요일','금요일 오전'))
        else:draft.fill(old+'\\n금요일 오전까지 확인 바랍니다.')
        snap('edited');tap(get('plus-insert'))
        field=p.locator('#request-content')
        assert '금요일 오전' in field.input_value()
        focus(field);snap('insert',950);p.wait_for_timeout(1300)
        return
    visit('/ai','[data-testid=office-agent]')
    if seg=='brief':
        snap('aiHome');runq(0,'brief')
        tap(z('answer').get_by_role('button').first)
        snap('cited',750)
        tap(z('trace').locator('summary'));focus(z('trace'));snap('trace')
        tap(z('followup-0'));assert z('context').is_checked()
        runq(0,'follow',follow=True)
    if seg=='details':
        for n,key in [(4,'document'),(5,'missing'),(10,'trend')]:
            runq(n,key)
            if n in (4,5):
                tap(z('answer').get_by_role('button').first)
                focus(z('sources'));snap(key+'Source',650);p.wait_for_timeout(1800)
    if seg=='preview':
        provider=get('plus-home').get_by_test_id('plus-provider')
        snap('localMode')
        provider.select_option('OPENAI')
        get('plus-key').first.fill('fixture-key-for-local-preview')
        tap(get('plus-save-key').first,650)
        snap('provider')
        focus(z('input'));typein(z('input'),cases[4][1],3)
        with p.expect_response(lambda r:r.url.endswith('/agent/preview'),timeout=16000) as resp:tap(z('run'))
        assert resp.value.ok
        preview=get('plus-preview');focus(preview);snap('preview',700)
        assert get('plus-confirm').is_disabled()
        p.wait_for_timeout(2100)
        tap(p.get_by_text('입력으로 돌아가기',exact=True))
        assert not get('plus-preview').is_visible()
        assert u.get('/ai/plus/providers')['used']==0
        data['externalCalls']=0
        get('plus-clear-key').first.click()
        p.wait_for_timeout(350)
        provider.select_option('OLLAMA')
        snap('cancelled',900)
    if seg=='baseline':
        tap(get('plus-guide-ASK'))
        typein(get('plus-text'),cases[0][1])
        with p.expect_response(lambda r:r.url.endswith('/ai/plus') and r.request.method=='POST',timeout=45000) as resp:tap(get('plus-run'))
        assert resp.value.ok
        focus(get('plus-draft'));snap('baseline',1000);p.wait_for_timeout(1800)
    if seg=='outage':
        assert (T/'ollama.pid').exists() and portopen(12467)
        runq(4,'normal')
        try:
            stop('ollama');assert not portopen(12467)
            runq(4,'offline',off=True)
            focus(z('warning'));snap('warning',800)
            p.wait_for_timeout(1800)
        finally:
            if not portopen(12467):ollama()
        for _ in range(60):
            if portopen(12467):break
            sleep(.4)
        sleep(2)
        runq(4,'recovered')
        assert len(set(row[2] for row in data['results'].values()))==1
actions.update({k:ai for k in ['brief','details','compose','preview','baseline','outage']})

run()
