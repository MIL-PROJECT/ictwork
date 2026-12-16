from journey import *
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import math
def rule():
    u=User();rows=[]
    for src in ('heldout','confirm'):
        for line in (E/(src+'.jsonl')).read_text('utf8').splitlines():
            case=json.loads(line);st=time.perf_counter();res=u.get('/ai/analysis',dict(feature='TRIAGE',**case['input']))
            rows.append(dict(case_id=case['caseId'],run_id=uuid.uuid4().hex,time=stamp(),build='release + unchanged ai/analysis',variant='LEXICAL',expected=case['expected']['decision'],observed=res['advice']['priority'],latency_ms=round((time.perf_counter()-st)*1000),reason=res['advice']['rationale']))
        js('lexical.json',rows)
        s=rows[-36:]
        print(src,sum(r['expected']==r['observed'] for r in s),sum(r['expected']=='URGENT' and r['observed']!='URGENT' for r in s),sum(r['expected']=='NORMAL' and r['observed']=='URGENT' for r in s),flush=True)
def extraUX():
    results=[]
    with take('effort') as p:
        for k in ['hold','edit']*2:
            case=dev()[5 if k=='hold' else 0]['input'];i=User('sender').request(case['title'],case['description'])
            q=on(p,i)
            p.evaluate("()=>{window.taps=0;document.addEventListener('click',e=>{if(e.isTrusted)window.taps++},true)}")
            start=time.perf_counter();a=run(p,case['serviceImpact']);q('impact-'+k).click()
            if k=='edit':q('impact-priority-URGENT').check()
            q('impact-decision-note').fill('현재도 연결이 중단되는지 확인이 필요합니다.' if k=='hold' else '통화에서 현재 모든 좌석이 중단돼 회의를 열 수 없다고 확인했습니다.')
            with p.expect_response(lambda r:r.url.endswith('/decide')) as req:q('impact-'+k+'-confirm').click()
            dt=round((time.perf_counter()-start)*1000);taps=p.evaluate('window.taps');state=inspect(i)
            row=dict(item=i,task=k,reply=a,ms=dt,clicks=taps,action=state['history'][-1]['action'],priority=state['priority'],saved=req.value.ok)
            results.append(row);js('effort.json',results);print(k,dt,taps,row['action'],row['priority'],flush=True)
def concurrent():
    u=User('sender');users=[User() for _ in range(3)];ids=[u.request('회의실 접속 문의','회의실 전체 인터넷을 지금 쓸 수 없어요') for _ in range(3)]
    rows=[]
    def make(n):
        gate.wait();start=time.perf_counter()
        r=users[n].get(f'/ai/review/{ids[n]}/analyze',dict(version=0,serviceImpact=extra))
        return dict(item=ids[n],batch=batch,ms=round((time.perf_counter()-start)*1000),at=stamp(),response=r)
    for batch in range(4):
        gate=Barrier(3)
        with ThreadPoolExecutor(3) as pool:rows+=list(pool.map(make,range(3)))
        js('concurrent.json',rows)
        print([r['ms'] for r in rows[-3:]],flush=True)
if __name__=='__main__':
    for name in sys.argv[1:]:
        try:globals()[name]()
        except Exception:
            import traceback;traceback.print_exc()
