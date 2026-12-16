"""Playwright acceptance checks on this machine's isolated profile."""
from probe import *
from playwright.sync_api import sync_playwright
from contextlib import contextmanager
origin=installed() if 'installed' in sys.argv else base
out=E/('app' if origin!=base else 'lab')
out.mkdir(exist_ok=True)
@contextmanager
def session(login=None,clip=None):
    with sync_playwright() as pw:
        exe=next((Path(os.environ['LOCALAPPDATA'])/'ms-playwright').glob('chromium-*/chrome-win64/chrome.exe'))
        b=pw.chromium.launch(executable_path=str(exe),headless=True,args=['--disable-background-networking','--disable-gpu','--no-first-run'])
        size=dict(width=1440,height=900) if clip else dict(width=1470,height=940)
        opts=dict(record_video_dir=str(T/'clips'/clip),record_video_size=size) if clip else {}
        ctx=b.new_context(**opts,viewport=size,locale='ko-KR',timezone_id='Asia/Seoul')
        ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith((origin+'/','data:','blob:')) else r.abort())
        p=ctx.new_page();p.set_default_timeout(8500)
        if login:
            u=User(origin,login)
            ctx.add_cookies([dict(name=k,value=v,url=origin) for k,v in u.s.cookies.items()])
        try:yield p
        finally:ctx.close();b.close()
def go(p,path,delay=900):
    p.goto(origin+path,wait_until='domcontentloaded')
    p.wait_for_timeout(delay)
    return p.locator('body').inner_text()
def shot(p,name):
    p.screenshot(path=out/(name+'.png'),timeout=9500)
def quick(p):
    go(p,'/signin',500)
    shot(p,'signin')
    p.get_by_test_id('plus-sample').click()
    p.wait_for_url('**/ai')
    p.wait_for_timeout(1300)
    shot(p,'ai')
    print('ai',p.locator('body').inner_text()[-270:])
def testAI():
    with session() as p:
        quick(p)
        t=p.get_by_test_id
        t('plus-open').click()
        for mode in ['TODAY','APPROVAL','PEOPLE','SCHEDULE','DOCS','ASSET','OPS','DIAGRAM','MINUTES','REPLY','WRITE']:
            p.locator('[data-testid="plus-panel"] [data-testid="plus-'+mode+'"]:visible').first.click()
            if modes[mode]:t('plus-text').fill(modes[mode])
            with p.expect_response(lambda r:r.url.endswith('/api/ai/plus') and r.request.method=='POST',timeout=40000) as resp:
                t('plus-run').click()
            assert resp.value.ok,(mode,resp.value.status,resp.value.text()[:120])
            t('plus-result').wait_for()
            text=t('plus-draft').input_value()
            assert len(text)>10 and text==resp.value.json()['draft']
            print(mode,resp.value.json()['provider'],len(text),flush=True)
            t('plus-draft').scroll_into_view_if_needed()
            shot(p,'plus-'+mode)
        t('plus-close').click()
        go(p,'/approvals/request')
        t('plus-edit-request').click()
        t('plus-text').fill(modes['WRITE'])
        t('plus-run').click()
        t('plus-draft').wait_for(timeout=38000)
        t('plus-draft').fill('회의실 예약 문의 초안 편집 확인')
        t('plus-insert').click()
        print('insert',p.locator('#request-content').count(),p.locator('body').inner_text()[-140:])
        assert p.locator('#request-content').input_value()=='회의실 예약 문의 초안 편집 확인'
        shot(p,'insert')
        go(p,'/work/items/850000')
        t('plus-reply-item').click()
        assert '회의실' in t('plus-text').input_value()
        t('plus-close').click()
        p.set_viewport_size(dict(width=390,height=844))
        go(p,'/ai')
        p.locator('[data-testid="plus-guide-TODAY"]:visible').first.click()
        t('plus-run').click()
        t('plus-draft').wait_for(timeout=38000)
        t('plus-draft').scroll_into_view_if_needed()
        shot(p,'mobile')
        print('mobile',p.locator('[data-testid="plus-panel"]').bounding_box())
paths=['/ai','/status','/board','/operations','/directives','/duty','/duty/edit','/ict-status','/tasks',
       '/work/items/850000','/work/requests/850004','/approvals/new','/approvals/request','/approvals/receipts','/approvals/todo','/approvals/in-progress','/approvals/docs/850008',
       '/department/services','/department/org-chart','/department/people','/department/equipment','/department/diagrams','/department/diagrams/840000','/department/docs','/calendar','/settings/me']
admins=['/admin/'+v for v in ('organization','personnel','equipment','work-types','attributes/equipment','attributes/personnel','approval-routes','system')]
def audit():
    data=[]
    for account,routes in [('bn1-co1-admin',paths),('sysadmin',admins)]:
        with session(account) as p:
            errors=[]
            p.on('pageerror',lambda err:errors.append(str(err)[:120]))
            p.on('response',lambda r:errors.append((r.status,r.url.replace(origin,''))) if r.status>=400 and origin+'/api/' in r.url else None)
            for path in routes:
                errors.clear()
                page=go(p,path,1450 if 'diagram' in path else 850)
                name=path.strip('/').replace('/','-')
                shot(p,name)
                entry=dict(path=path,url=p.url.replace(origin,''),count=len(page),body=page[-500:],errors=errors[:])
                data.append(entry)
                print(path,len(page),page[-50:].replace('\n',' '),str(errors[:2])[:130],flush=True)
                (out/'routes.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':
    if 'audit' in sys.argv:audit()
    if 'test' in sys.argv:testAI()
