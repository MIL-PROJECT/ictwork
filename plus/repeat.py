"""Repeat fixed added questions, alternate order. Compare ASK even with inference offline."""
import measure as test
from probe import *
import math,statistics
test.file=P/'plus/extra.json'
def read(tag):return json.loads((E/(tag+'.json')).read_text(encoding='utf8'))
def summary(items):
    a=sorted(r['ms'] for r in items)
    return dict(n=len(items),matches=sum(r['passCheck'] for r in items),median=statistics.median(a),p95=a[math.ceil(.95*len(a))-1],nominalSerialRps=round(1000*len(a)/sum(a),2))
if __name__=='__main__':
    res={}
    for cycle in range(1,4):
        for method in (['legacy','ask'] if cycle%2 else ['ask','legacy']):
            test.measure(method+'-run'+str(cycle))
    for method in ['legacy','ask']:
        batches=[read(method+'-run'+str(n)) for n in range(1,4)]
        rows=[row for batch in batches for row in batch]
        res[method]=dict(**summary(rows),stable=sum(len(set(x['answer'] for x in group))==1 for group in zip(*batches)),batches=[summary(b) for b in batches])
    stop('ollama')
    try:
        assert not portopen(12467)
        test.measure('no-inference')
        off=read('no-inference')
        assert all(r['provider']=='LOCAL' for r in off)
        res['noInference']=summary(off)
    finally:ollama()
    for _ in range(60):
        if portopen(12467):break
        time.sleep(.3)
    check=User(base).get('/ai/plus',dict(mode='ASK',text='오늘 긴급 업무가 몇 건인가요?'))
    assert check['provider']=='OLLAMA'
    res['restored']=check['runId']
    print(res)
    (E/'repeat.json').write_text(json.dumps(res,ensure_ascii=False,indent=1),encoding='utf8')
