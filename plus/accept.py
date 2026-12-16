"""No external calls: real isolated app, credential fixtures & preview only."""
from screens import *
from playwright.sync_api import expect
checks=[]
payloads=[]
def ok(title):
    print('PASS',title,flush=True);checks.append(title)
    (E/('accept.json' if origin==base else 'installed-accept.json')).write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf8')
def contract():
    u=User(origin)
    for provider,model in [('OPENAI','gpt-4.1-mini'),('ANTHROPIC','claude-haiku-4-5'),('GEMINI','gemini-3.1-flash-lite')]:
        api='/ai/plus'
        data={'provider':provider,'model':model,'mode':'ASK','text':'오늘 긴급 업무가 몇 건인가요?'}
        assert u.call(api+'/preview',data).status_code==400
        fake='fixture-no-secret-'+provider
        info=u.get(api+'/key',dict(provider=provider,apiKey=fake))
        assert provider in info['configured'] and info['used']==0
        other=User(origin,'bn1-co1-s1-m1' if origin==base else 'sysadmin')
        assert provider not in other.get(api+'/providers')['configured']
        t=u.get(api+'/preview',data)
        assert fake not in str(t) and '/work/' not in t['payload']
        assert u.get(api+'/providers')['used']==0
        data.update(mode='WRITE',text='내일 회의실 예약을 확인해 주세요.\npassword=DO_NOT_INCLUDE\n전화 010-1234-1234')
        masked=u.get(api+'/preview',data)
        for term in ('DO_NOT_INCLUDE','010-1234-1234',fake):assert term not in str(masked)
        assert provider not in u.get(api+'/key',dict(provider=provider,apiKey=''))['configured']
        payloads.append(dict(provider=provider,model=model,payload=t['payload'],used=0))
        ok(provider+' session isolation, preview, masking, clear')
    (E/('preview.json' if origin==base else 'installed-preview.json')).write_text(json.dumps(payloads,ensure_ascii=False,indent=1),encoding='utf8')
    for b in (dict(mode='BAD'),dict(mode='ASK',text=' '),dict(mode='WRITE',text='가'*2001),dict(mode='ASK',text='출처',provider='OTHER')):
        assert u.call('/ai/plus',b).status_code==400
    ok('unsupported mode, empty question, oversize, unsupported provider')
def interactive():
    with session() as p:
        quick(p)
        t=p.get_by_test_id
        try:
            home=t('plus-home');panel=t('plus-panel')
            home.wait_for()
            shot(p,'home')
            home.get_by_test_id('plus-ask-example-0').click()
            panel.get_by_test_id('plus-text').fill('오늘 긴급 업무가 몇 건인가요?')
            t('plus-run').click()
            t('plus-draft').wait_for(timeout=39000)
            assert '2건' in t('plus-draft').input_value()
            ok('ASK direct answer and evidence')
            shot(p,'answer')
            for mark in ('USEFUL','EDIT'):
                btn=t('plus-feedback-'+mark)
                with p.expect_response(lambda r:r.url.endswith('/api/ai/plus/feedback') and r.request.method=='POST') as resp:btn.click()
                assert resp.value.ok and resp.value.json()['total']==1
                expect(btn).to_have_attribute('aria-pressed','true')
                print('feedback',resp.value.json())
            ok('change vote without double counting')
            shot(p,'feedback')
            t('plus-close').click()
            for provider in ('OPENAI','ANTHROPIC','GEMINI'):
                home.get_by_test_id('plus-provider').select_option(provider)
                p.wait_for_timeout(250)
                home.get_by_test_id('plus-key').fill('no-live-key-test-only')
                home.get_by_test_id('plus-save-key').click()
                home.get_by_test_id('plus-clear-key').wait_for()
                shot(p,'picker-'+provider)
                home.get_by_test_id('plus-guide-ASK').click()
                t('plus-text').fill('오늘 회의 시간은 얼마나 겹치나요?')
                t('plus-run').click()
                t('plus-payload').wait_for()
                expect(t('plus-confirm')).to_be_disabled()
                t('plus-payload').scroll_into_view_if_needed()
                shot(p,'preview-'+provider)
                t('plus-close').click()
                home.get_by_test_id('plus-clear-key').click()
                home.get_by_test_id('plus-key').wait_for()
                ok(provider+' masked key form + unconfirmed preview only')
            home.get_by_test_id('plus-provider').select_option('OLLAMA')
            assert '0' in p.request.get(origin+'/api/ai/plus/providers').text()
            go(p,'/approvals/request')
            t('plus-edit-request').click()
            t('plus-text').fill('인쇄실 공용 프린터 사용 안내문을 목요일까지 공유해 주세요.')
            t('plus-run').click()
            t('plus-draft').wait_for(timeout=36000)
            d=t('plus-draft').input_value()
            assert '목요일까지' in d and '프린터' in d
            t('plus-insert').click()
            assert p.locator('#request-content').input_value()==d
            shot(p,'filled')
            ok('WRITE original deadline and exact draft insertion, no submission')
            go(p,'/work/items/850000')
            t('plus-reply-item').click()
            assert '회의실' in t('plus-text').input_value()
            t('plus-run').click()
            t('plus-draft').wait_for(timeout=36000)
            assert '회의실' in t('plus-draft').input_value()
            ok('REPLY carries original context and creates a draft, no sending')
            t('plus-close').click()
            p.set_viewport_size(dict(width=390,height=844))
            go(p,'/ai')
            home.get_by_test_id('plus-guide-ASK').click()
            t('plus-text').fill('구성도는 몇 개인가요?')
            t('plus-run').click()
            t('plus-draft').wait_for(timeout=36000)
            assert '5건' in t('plus-draft').input_value()
            t('plus-draft').scroll_into_view_if_needed()
            shot(p,'phone')
            ok('390px phone layout and diagram count')
        except Exception:
            shot(p,'ui-error');raise
if __name__=='__main__':
    contract()
    interactive()
