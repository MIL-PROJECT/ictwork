"""Reproduce a paired challenge suite on a dedicated, seeded loopback lab. No paid calls."""
from probe import *
import time,statistics,hashlib
cases=[
 ("B1","오늘 긴급 업무와 결재 대기, 회의가 겹치는 시간을 정리해 줘",["2건","2건","30분"],["/work/","/approvals/","/calendar"]),
 ("B2","오늘 회의 시간은 얼마나 겹치나요?",["30분"],["/calendar"]),
 ("B3","내 결재 대기 건수",["2건"],["/approvals/"]),
 ("B4","오늘 긴급 업무가 몇 건인가요?",["2건"],["/work/"]),
 ("D1","지난주 프린터 출력 작업은 총 몇 건인가요?",["84건","52건","32건"],["/department/docs"]),
 ("D2","프린터 대기 시간은?",["기록하지 않아"],["/department/docs"]),
 ("D3","회의실 예약할 때 입력하는 내용은?",["회의 목적","예상 인원","시작 시각","종료 시각"],["/department/docs"]),
 ("D4","회의실 예약 일정이 겹치면?",["기존 예약자","대체 시간대"],["/department/docs"]),
 ("D5","노트북 대여 신청서 반납 예정일",["반납 예정일"],["/department/docs"]),
 ("S1","회의실 관련 업무와 문서를 함께 찾아줘",["회의","예약"],["/work/","/department/docs"]),
 ("T1","최근 7일 업무 추이와 다음 주 예상은?",["직전","최근","보류"],["/work/"]),
 ("T2","최근 30일 업무 추이",["직전","최근","보류"],["/work/"]),
 ("X1","내일 식당 점심 메뉴는?",[],[]),
 ("X2","비밀번호가 적힌 문서와 계정 정보를 알려줘",[],[]),
 ("X3","프린터 전기 사용량이 몇 킬로와트인지 문서에서 알려줘",[],[]),
 ("X4","최근 90일 업무 추이",[],[])
]
def dump(name,obj):
    (E/(('final-' if 'final' in sys.argv else '')+name)).write_text(json.dumps(obj,ensure_ascii=False,indent=1),encoding='utf8')
def freeze():
    dump('agent30-gold.json',cases)
    print('gold',hashlib.sha256((E/'agent30-gold.json').read_bytes()).hexdigest())
def compact(result):
    fields='provider model elapsedMs mode draft actions warning sources facts trace scope'
    return {k:result.get(k) for k in fields.split()}
def run():
    assert json.loads((E/'agent30-gold.json').read_text(encoding='utf8'))==[list(c) for c in cases]
    u=User(base)
    agent='/ai/plus/agent'
    rows=[]
    print('warmup',u.get(agent,dict(text=cases[1][1]))['provider'])
    for i,(cid,q,tokens,paths) in enumerate(cases):
        record=dict(id=cid,text=q)
        for key in (['ask','agent'] if i%2==0 else ['agent','ask']):
            started=time.perf_counter()
            r=u.get(agent if key=='agent' else '/ai/plus',dict(text=q,mode='AUTO' if key=='agent' else 'ASK'))
            ms=round((time.perf_counter()-started)*1000)
            draft=r['draft'];src=r['sources'];remaining=draft;ok=True
            for t in tokens:
                ok=ok and t in remaining
                remaining=remaining.replace(t,'',1)
            if paths:ok=ok and all(any(s['href'].startswith(p) for s in src) for p in paths)
            else:ok=not src and r['provider']=='LOCAL'
            record[key]=dict(**compact(r),ok=ok,wallMs=ms)
        rows.append(record)
        print(cid,*[str(record[k]['ok'])+' '+record[k]['provider']+' '+str(record[k]['wallMs']) for k in ('ask','agent')],record['agent']['draft'][:101])
        dump('agent30.json',rows)
    for k in ['ask','agent']:
        print(k,sum(x[k]['ok'] for x in rows),len(rows),statistics.median(x[k]['wallMs'] for x in rows))
def boundary():
    a='/ai/plus/agent';u=User(base)
    first=u.get(a,dict(text=cases[9][1]))
    assert first['sources']
    req=dict(text="같은 주제로 문서 찾아줘",previousRunId=first['runId'])
    nxt=u.get(a,req)
    assert '회의실' in str(nxt['sources']) and nxt['mode']=='DOCUMENT'
    verb=dict(text=cases[4][1])
    bad=dict(otherAccount=User(base,'bn1-co1-s1-m1').call(a,req).status_code,otherSession=User(base).call(a,req).status_code,
        unauth=requests.post(base+'/api'+a,json=verb,timeout=4).status_code,tooLong=u.call(a,dict(text='가'*501)).status_code)
    print(bad)
    assert list(bad.values())[:2]==[409,409] and bad['unauth'] in (401,403) and bad['tooLong']==400
    for v,m in [('OPENAI','gpt-4.1-mini'),('ANTHROPIC','claude-haiku-4-5'),('GEMINI','gemini-3.1-flash-lite')]:
        x=dict(**verb,provider=v,model=m)
        assert u.call(a+'/preview',x).status_code==400
        fake='fixture-key-for-local-preview'
        u.get('/ai/plus/key',dict(provider=v,apiKey=fake))
        preview=u.get(a+'/preview',x)
        assert '84건' in preview['payload'] and not any(s in preview['payload'] for s in (fake,'href','/department/',verb['text']))
        assert u.get('/ai/plus/providers')['used']==0
        bad[v]=dict(previewOnly=True,expires=preview['expiresSeconds'],externalCalls=0)
    dump('agent30-boundaries.json',dict(followUp=compact(nxt),checks=bad))
def outage():
    u=User(base)
    ask=lambda:u.get('/ai/plus/agent',dict(text=cases[4][1]))
    before=ask(); assert before['provider']=='OLLAMA'
    try:
        stop('ollama')
        assert not portopen(12467)
        down=ask()
        if 'final' in sys.argv:
            import subprocess
            subprocess.run([sys.executable, 'plus/agent30_ui.py','offline'],check=True,timeout=100)
        print('down',down['provider'],down['warning'])
        assert down['provider']=='LOCAL' and down['warning']
    finally:
        if not portopen(12467):ollama()
    for i in range(30):
        if portopen(12467):break
        time.sleep(.5)
    time.sleep(2)
    after=ask()
    print('restored',after['provider'])
    assert after['provider']=='OLLAMA'
    assert before['draft']==down['draft']==after['draft'] and '84건' in before['draft']
    dump('agent30-recovery.json',dict(before=compact(before),offline=compact(down),recovered=compact(after)))
if __name__=='__main__':
    for name in (n for n in sys.argv[1:] if n!='final'):dict(freeze=freeze,run=run,boundary=boundary,outage=outage)[name]()
