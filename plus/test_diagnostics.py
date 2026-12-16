"""Run against local demo only. Never forward an approved cloud call."""
from screens import *
from playwright.sync_api import expect
stage='studio' if origin!=base else 'lab'
report=[]
def passed(name,**data):
    print('PASS',name,data,flush=True)
    report.append(dict(case=name,**data))
    (E/(stage+'-diagnostics.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
def check():
    u=User(origin)
    api='/ai/plus/diagnostics'
    for provider in ('OPENAI','ANTHROPIC','GEMINI'):
        assert u.call(api,dict(action='LIST',provider=provider)).status_code==400
    assert u.call(api,dict(action='LIST',provider='OLLAMA')).status_code==400
    passed('blocked requests without keys and invalid local listing')
    with session('bn1-co1-admin') as p:
        t=p.get_by_test_id
        h=t('plus-home').get_by_test_id
        captured=[]
        def intercept(r):
            body=r.request.post_data_json
            if body['provider']=='OLLAMA' or not body.get('ticket'):
                r.continue_()
                return
            # Simulate only the UI completion. Real transport and consent are tested by JVM tests.
            captured.append(body['action'])
            if body['action']=='LIST':
                r.fulfill(json=dict(provider=body['provider'],action='LIST',model='',models=dict(ids=['gpt-6.3-astra','gpt-test-account'],partial=False),elapsedMs=58))
            elif body['model']=='gpt-test-account':
                r.fulfill(status=409,json=dict(code='PLUS_API_AUTH',message='API 키와 접근 권한을 확인하세요.'))
            else:r.fulfill(json=dict(provider=body['provider'],action='ECHO',model=body['model'],elapsedMs=89))
        p.route('**/api/ai/plus/diagnostics',intercept)
        go(p,'/ai',1200)
        try:
            h('plus-test').click()
            expect(h('plus-check-result')).to_contain_text('OK',timeout=38000)
            message=h('plus-check-result').inner_text()
            assert 'qwen2.5:3b' in message
            passed('live local echo',message=message)
            shot(p,'local-test')
            for vendor,top in [('OPENAI','gpt-6.3-astra'),('ANTHROPIC','claude-fable-5-2'),('GEMINI','gemini-4-carbon')]:
                h('plus-provider').select_option(vendor)
                expect(h('plus-model')).to_have_value(top)
                count=h('plus-model').locator('option').count()-1
                assert count>=8
                expect(h('plus-test')).to_be_disabled()
                expect(h('plus-check-result')).to_have_count(0)
                if vendor=='OPENAI':shot(p,'keys')
                h('plus-model').select_option('__custom')
                h('plus-custom-model').fill('custom-model')
                h('plus-model').select_option(top)
                h('plus-key').fill('mock-key-for-local-test')
                h('plus-save-key').click()
                h('plus-clear-key').wait_for()
                h('plus-test').click()
                expect(h('plus-check-preview')).to_contain_text('Connection test.')
                expect(h('plus-check-preview')).not_to_contain_text('mock-key')
                shot(p,'check-'+vendor)
                h('plus-model').select_option(index=1)
                expect(h('plus-check-preview')).to_have_count(0)
                h('plus-model').select_option(top)
                h('plus-models').click()
                expect(h('plus-check-preview')).to_contain_text('GET models')
                if vendor=='OPENAI':
                    h('plus-check-confirm').click()
                    expect(h('plus-check-result')).to_contain_text('목록 조회 성공')
                    h('plus-model').select_option('gpt-test-account')
                    h('plus-test').click()
                    h('plus-check-confirm').click()
                    expect(h('plus-check-error')).to_contain_text('API 키')
                    h('plus-model').select_option(top)
                    h('plus-test').click()
                    h('plus-check-confirm').click()
                    expect(h('plus-check-result')).to_contain_text('OK')
                else:
                    h('plus-check-cancel').click()
                    expect(h('plus-check-preview')).to_have_count(0)
                h('plus-clear-key').click()
                h('plus-key').wait_for()
                assert h('plus-model').locator('option').count()==count+1
                expect(h('plus-usage')).to_contain_text('0/12')
                passed('external preview only, selection and revocation',provider=vendor,models=count,default=top)
            assert captured==['LIST','ECHO','ECHO']
            passed('UI only intercepted list + auth error + successful echo',mocked=len(captured))
            p.set_viewport_size(dict(width=390,height=844))
            p.wait_for_function('document.documentElement.scrollWidth <= window.innerWidth',timeout=2600)
            assert p.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            shot(p,'mobile-check')
            h('plus-provider').select_option('OLLAMA')
            h('plus-guide-ASK').click()
            panel=t('plus-panel').get_by_test_id
            panel('plus-provider').select_option('GEMINI')
            expect(panel('plus-model')).to_have_value('gemini-4-carbon')
            expect(panel('plus-key')).to_be_visible()
            p.wait_for_function('document.documentElement.scrollWidth <= window.innerWidth',timeout=2600)
            assert p.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            passed('390 px viewport and launcher picker')
        except Exception:
            shot(p,'error-diag');raise
if __name__=='__main__':check()
