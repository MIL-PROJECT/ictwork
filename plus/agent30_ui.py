from screens import *
from agent30_eval import cases
from playwright.sync_api import expect
import time
prefix='installed' if origin!=base else ('offline' if 'offline' in sys.argv else 'lab')
with session('bn1-co1-admin') as p:
    p.set_viewport_size(dict(width=1440,height=990))
    go(p,'/ai')
    def g(k):return p.get_by_test_id('office-agent-'+k)
    main=p.get_by_test_id('office-agent')
    main.wait_for()
    results=[]
    def ask(number):
        g('new').click() if g('new').is_enabled() else None
        q=cases[number][1]
        g('input').fill(q)
        with p.expect_response(lambda r:r.url==origin+'/api/ai/plus/agent' and r.request.method=='POST',timeout=45000) as res:
            g('run').click()
        r=res.value
        assert r.ok,(r.status,r.text()[:80])
        a=r.json()
        print(a['mode'],a['provider'],a['draft'][:120])
        assert a['provider']==('LOCAL' if prefix=='offline' else 'OLLAMA')
        g('answer').wait_for()
        p.wait_for_timeout(300)
        if number==4:assert '84건' in a['draft'] and a['sources'][0]['href'].startswith('/department/docs')
        if number==0:assert '30분' in a['draft'] and len(a['trace'])==3
        if prefix=='offline':g('warning').wait_for()
        g('trace').locator('summary').click()
        p.wait_for_timeout(300)
        main.screenshot(path=out/(prefix+'-'+a['mode']+'.png'))
        g('result').screenshot(path=out/(prefix+'-'+a['mode']+'-result.png'))
        results.append(dict(mode=a['mode'],provider=a['provider'],ms=a['elapsedMs'],sources=len(a['sources']),status=r.status))
        if number==4:
            p.set_viewport_size(dict(width=390,height=844))
            p.wait_for_timeout(600)
            width=p.evaluate('() => document.documentElement.scrollWidth')
            print('phone width',width)
            results[-1]['width390']=width
            main.screenshot(path=out/(prefix+'-phone.png'))
            p.set_viewport_size(dict(width=1440,height=990))
    for n in ([4] if prefix=='offline' else [0,10,9,4]):ask(n)
    (E/(prefix+'-agent-ui.json')).write_text(json.dumps(results,indent=1))
