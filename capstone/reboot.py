from e2e import *
import hashlib
def digest(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def switch(a):
    before=inspect(feeds()['main'])
    assert before==json.loads((E/'final-state.json').read_text('utf8'))
    mode('PASS');start=stamp();clock=time.perf_counter()
    stop('spring');server(a,'qwen2.5:3b',12466)
    for _ in range(110):
        try:
            if requests.get(base+'/signin',timeout=2).ok:break
        except:pass
        time.sleep(.5)
    ready=round(1000*(time.perf_counter()-clock))
    after=inspect(feeds()['main'])
    i=feeds()['demo'];u=User();b=dict(version=u.item(i)['version'],serviceImpact='모든 좌석 사용 불가, 회의 진행 불가')
    uri=f'/ai/review/{i}/analyze'
    r=u.get(uri,b)
    def n():return len((E/'transport.jsonl').read_text('utf-8').splitlines())
    old=n();s=User('outsider').call(uri,b).status_code;delta=n()-old
    check=round(1000*(time.perf_counter()-clock))
    result=dict(operator='W15 runner',start=start,ready_ms=ready,verification_ms=check,before=digest(before),after=digest(after),answer=r,deny=s,model_delta_denied=delta)
    js('restart-'+a+'.json',result)
    logcase('RESTART-'+a,'#5 unchanged, D03 OLLAMA URGENT, denial no calls',result,before==after and r['result']['decision']=='URGENT' and r['result']['provider']=='OLLAMA' and r['result']['promptVersion'].endswith(a) and s in (403,404) and not delta,'restart variant '+a,5)
if __name__=='__main__':switch(sys.argv[1])
