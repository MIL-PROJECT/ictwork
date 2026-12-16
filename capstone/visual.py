from trial import *
os.environ['PLAYWRIGHT_BROWSERS_PATH']=str(T/'browser')
from playwright.sync_api import sync_playwright
from contextlib import contextmanager
shots=E/'screens';shots.mkdir(exist_ok=True)
@contextmanager
def browser(user='reviewer',size=(1366,768),video=None,headed=False):
    with sync_playwright() as pw:
        exe=next((Path(os.environ['LOCALAPPDATA'])/'ms-playwright').glob('chromium-*/chrome-win64/chrome.exe'))
        b=pw.chromium.launch(executable_path=str(exe),headless=not headed,args=['--disable-background-networking','--disable-gpu','--no-first-run'])
        dim=dict(width=size[0],height=size[1])
        ctx=b.new_context(viewport=dim,locale='ko-KR',timezone_id='Asia/Seoul',**(dict(record_video_dir=str(video),record_video_size=dim) if video else {}))
        ctx.route('**/*',lambda r: r.continue_() if r.request.url.startswith((base+'/','data:','blob:')) else r.abort())
        p=ctx.new_page();p.set_default_timeout(7000)
        sess=User(user)
        ctx.add_cookies([dict(name=k,value=v,url=base) for k,v in sess.s.cookies.items()])
        try:yield p
        finally:ctx.close();b.close()
def snap(p,n):
    p.evaluate('document.fonts.ready');p.wait_for_timeout(350)
    p.screenshot(path=shots/(n+'.png'),animations='disabled')
def page(p,path):
    p.goto(base+path,wait_until='domcontentloaded')
    p.wait_for_timeout(900)
    return p.locator('body').inner_text()
if __name__=='__main__':
    with browser() as p:
        print(page(p,'/ai')[-340:])
        print(p.locator('button[aria-pressed]').all_text_contents()[:8])
        snap(p,'orig-start')
        p.locator('button[aria-pressed]').filter(has_text='분석').first.click()
        p.locator('.ai-analysis-features button').nth(1).click()
        for idx in (0,2,5):
            row=dev()[idx];box=p.locator('.ai-analysis-input')
            for j,v in enumerate(row['input'].values()):box.locator('input,textarea').nth(j).fill(v)
            box.locator('button[type=submit]').click()
            p.wait_for_timeout(500)
            print(p.locator('.ai-analysis-output').inner_text()[:136])
            snap(p,'orig-'+row['caseId'])
        print(page(p,'/work/items/1?from=department')[-345:]);snap(p,'orig-item')
