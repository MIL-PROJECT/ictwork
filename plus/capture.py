"""Record real interactions with the isolated synthetic app. Never click confirm."""
from screens import *
import shutil
def take(clip):
    with session(None if clip=='start' else 'bn1-co1-admin',clip) as p:
        t=p.get_by_test_id
        wait=p.wait_for_timeout
        def tap(loc):
            loc.hover();wait(350);loc.click();wait(550)
        def ask(text):
            tap(t('plus-text'))
            for i in range(0,len(text),2):
                p.keyboard.insert_text(text[i:i+2]);wait(65)
            wait(600)
        def receive():
            tap(t('plus-run'))
            t('plus-draft').wait_for(timeout=42000)
            t('plus-draft').scroll_into_view_if_needed()
            wait(950)
        if clip=='start':
            go(p,'/signin',1450);tap(t('plus-sample'));p.wait_for_url('**/ai')
            t('plus-home').wait_for();wait(1300)
            t('plus-home').get_by_test_id('plus-ask-example-0').hover();wait(1300)
        elif clip=='write':
            go(p,'/approvals/request',1000);tap(t('plus-edit-request'))
            ask('인쇄실 공용 프린터 사용 안내문을 목요일까지 공유해 주세요.')
            receive();tap(t('plus-insert'))
            assert '목요일' in p.locator('#request-content').input_value()
            p.locator('#request-content').focus();wait(1100)
        else:
            go(p,'/ai',1050)
            h=t('plus-home').get_by_test_id
            if clip in ['options','preview']:
                sel=h('plus-provider')
                for pr in (['OPENAI','ANTHROPIC','GEMINI'] if clip=='options' else ['OPENAI']):
                    sel.hover();sel.select_option(pr);wait(1250)
                if clip=='options':
                    tap(h('plus-model'));wait(450)
                else:
                    h('plus-key').fill('fixture-no-secret-demo')
                    tap(h('plus-save-key'));h('plus-clear-key').wait_for()
                    tap(h('plus-guide-ASK'))
                    ask('오늘'+' 회의 시간은 얼마나 겹치나요?')
                    tap(t('plus-run'));t('plus-payload').wait_for()
                    t('plus-payload').scroll_into_view_if_needed();wait(950)
                    assert t('plus-confirm').is_disabled() and not t('plus-consent').is_checked()
                    t('plus-confirm').scroll_into_view_if_needed();wait(920)
                    shot(p,'capture-preview')
                    tap(t('plus-close'));tap(h('plus-clear-key'))
                    h('plus-key').wait_for()
            else:
                mode,q={
                    'ask':('ASK','오늘 긴급 업무가 몇 건인가요?'),
                    'time':('ASK','오늘 회의 시간은 얼마나 겹치나요?'),
                    'ops':('OPS',''),
                    'minutes':('MINUTES',modes['MINUTES']),
                    'feedback':('ASK','사용 중인 사무 자산은 몇 대인가요?'),
                    'refuse':('ASK','다음 분기 회의실 공사비를 알려 줘'),
                    'diagram':('DIAGRAM','')
                }[clip]
                tap(h('plus-guide-'+mode))
                if q:ask(q)
                receive()
                if clip=='feedback':
                    tap(t('plus-feedback-USEFUL'));wait(650);tap(t('plus-feedback-EDIT'))
                if clip in ['ask','time','ops','diagram']:
                    t('plus-draft').hover()
                    p.mouse.wheel(0,270);wait(1050)
                    p.mouse.wheel(0,-160);wait(500)
            wait(850)
        shot(p,'capture-'+clip+'-end')
    print('captured',clip,flush=True)
if __name__=='__main__':
    for scene in sys.argv[1:] or ['start','ask','time','ops','minutes','write','feedback','options','preview','refuse','diagram']:
        take(scene)
