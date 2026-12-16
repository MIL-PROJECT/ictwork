from visual import *
from e2e import feeds
def ticket(p,i):
    page(p,f'/work/items/{i}?from=department')
    p.get_by_test_id('impact-review').wait_for()
    return p.get_by_test_id
def align(p, el,top=90):
    el.evaluate("""(node,top)=>{let el=node.parentElement;while(el&&el!==document.body){if(/auto|scroll/.test(getComputedStyle(el).overflowY)&&el.scrollHeight>el.clientHeight){el.scrollTop+=node.getBoundingClientRect().top-top;return}el=el.parentElement} window.scrollBy(0,node.getBoundingClientRect().top-top)}""",top)
    p.wait_for_timeout(220)
def run(p,extra):
    q=p.get_by_test_id
    q('impact-input').fill(extra)
    start=time.perf_counter()
    with p.expect_response(lambda r:r.url.endswith('/analyze'),timeout=22000) as response:q('impact-analyze').click()
    r=response.value
    if not r.ok:raise RuntimeError((r.status,r.text()[:150]))
    q('impact-result').wait_for()
    p.wait_for_function("""()=>document.querySelector('[data-testid="impact-decision"][data-fresh="true"]')!==null""")
    p.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
    elapsed=round((time.perf_counter()-start)*1000)
    return dict(**r.json(),e2e_ms=elapsed,at=stamp())
if __name__=='__main__':
    with browser(headed=True,size=(1440,880)) as p:
        try:
            ident=feeds()['demo']
            q=ticket(p,ident)
            r=run(p,'모든 좌석 사용 불가, 회의 진행 불가')
            align(p,q('impact-review'),150)
            print(r,flush=True)
            out='demo-release-'+str(int(time.time()))
            js(out+'.json',r)
            snap(p,out)
        except Exception as ex:
            print(str(ex)[:340],p.locator('body').inner_text()[-315:],flush=True);snap(p,'demo-check')
        while not p.is_closed():p.wait_for_timeout(1500)