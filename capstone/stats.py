"""Aggregate frozen synthetic paired runs. Usage: python stats.py [evidence-dir]."""
from pathlib import Path
import os,sys,math,json,csv,re,hashlib,statistics,collections
e=Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ['W15_ROOT'])/'evidence'
def read(n):return [json.loads(x) for x in (e/(n+'.jsonl')).read_text('utf-8-sig').splitlines() if x.strip()]
def pct(arr,p):return sorted(arr)[math.ceil(len(arr)*p)-1]
def quant(arr):return [pct(arr,.5),pct(arr,.95)]
def grams(row):
    x=re.sub(r'\s+','',''.join(row['input'].values()))
    return set(zip(x,x[1:],x[2:]))
def sim(a,b):
    x,y=grams(a),grams(b)
    return (round(len(x&y)/len(x|y),4),a['caseId'],b['caseId'])
audit=list(csv.DictReader((e/'claim-audit.csv').open(encoding='utf-8-sig')))
out={};seen=read('triage-dev')
for name,src,b in (('paired','heldout','B'),('confirm-paired','confirm','C')):
    rows=read(name);cases=read(src);d={r['caseId']:r for r in cases}
    assert len(rows)==72 and len(d)==36
    sha=hashlib.sha256((e/(src+'.jsonl')).read_bytes()).hexdigest()
    for r in rows:
        c=d[r['case_id']]
        assert r['dataset_hash']==sha and r['expected']==c['expected']['decision']
        assert r['match']==(r['expected']==r['observed'] and not r['fallback'] and r['actual_provider']=='OLLAMA')
        assert r['quote_exact']==any(r['response']['quote'] in v for v in c['input'].values())
    pair=collections.defaultdict(list)
    for i in d:
        a,y=[[r for r in rows if r['case_id']==i and r['variant']==v][0] for v in ('A',b)]
        pair[('both' if y['match'] else 'a') if a['match'] else ('cand' if y['match'] else 'miss')].append(i)
    m,n=len(pair['a']),len(pair['cand'])
    pv=min(1,2*sum(math.comb(m+n,i) for i in range(min(m,n)+1))/2**(m+n))
    out[b]=dict(exclusive=pair,p=round(pv,5),max_overlap=max(sim(a,z) for a in cases for z in seen))
    seen+=cases
    for v in ['A',b]:
        s=[r for r in rows if r['variant']==v]
        counts=collections.Counter((r['expected'],r['observed']) for r in s)
        matched=[r for r in audit if r['case_id'] in d and r['variant']==v]
        assert len(matched)==len(s)==36
        out[b][v]=dict(correct=sum(r['match'] for r in s),miss=12-counts['URGENT','URGENT'],false=counts['NORMAL','URGENT'],normal=counts['NORMAL','NORMAL'],review=counts['REVIEW','REVIEW'],questions=sum(r['question_ok'] for r in s if r['expected']=='REVIEW'),quote=sum(r['quote_exact'] for r in s),support=sum(int(a['supported']) for a in matched),ms=quant([r['latency_ms'] for r in s]),tokens=[sum(r[x] for r in s) for x in ('tokens_in','tokens_out')],valid5=sum(not r['fallback'] and r['latency_ms']<=5000 and r['actual_provider']=='OLLAMA' for r in s),fallback=sum(r['fallback'] for r in s))
if (e/'timings.json').exists():
    t=json.loads((e/'timings.json').read_text('utf8'))[1:]
    out['ui']=dict(n=len(t),ms=quant([r['e2e_ms'] for r in t]),success=sum(r['e2e_ms']<=5000 and not r['result']['fallback'] for r in t))
if (e/'usability.json').exists():
    for typ in ['manual','assisted']:
        t=[r for r in json.loads((e/'usability.json').read_text('utf8')) if r['path']==typ]
        if t:out[typ]=dict(n=len(t),ms=statistics.median(r['elapsed_ms'] for r in t),clicks=[len(r['events']) for r in t],ok=sum(r['ok'] for r in t))

def load(n):return json.loads((e/(n+'.json')).read_text('utf8'))
if (e/'blind-audit.csv').exists():
    blind={int(r['n']):r['supported'] for r in csv.DictReader((e/'blind-audit.csv').open(encoding='utf-8-sig'))}
    primary={(r['case_id'],r['variant']):r['supported'] for r in audit}
    keys=load('blind-key')
    assert len(blind)==len(keys)==24
    out['blind']=dict(agree=sum(blind[r['n']]==primary[r['case_id'],r['variant']] for r in keys),n=24,supported=sum(int(i) for i in blind.values()),other=sum(int(primary[r['case_id'],r['variant']]) for r in keys))
if (e/'lexical.json').exists():
    for s in 'HJ':
        z=[r for r in load('lexical') if r['case_id'].startswith(s)]
        out['lexical-'+s]=dict(n=len(z),ok=sum(r['observed']==r['expected'] for r in z),miss=sum(r['expected']=='URGENT' and r['observed']!='URGENT' for r in z),false=sum(r['expected']=='NORMAL' and r['observed']=='URGENT' for r in z))
if (e/'concurrent.json').exists():
    z=load('concurrent')
    out['concurrent']=dict(n=len(z),ms=quant([r['ms'] for r in z]),real=sum(r['response']['result']['provider']=='OLLAMA' for r in z))
out['tokens']=[sum(out[k][v]['tokens'][i] for k in 'BC' for v in ('A',k)) for i in (0,1)]
if (e/'integration.jsonl').exists():
    z=read('integration');out['integration']=dict(total=len(z),passed=sum(r['passed'] for r in z),failed=[r['case_id'] for r in z if not r['passed']])
(e/'metrics.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(out,ensure_ascii=False,indent=2))
