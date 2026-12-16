"""Recompute paired QA scores after reviewing answer bodies. Never export legacy source text."""
from harness import *
import csv,statistics,math,hashlib,collections,xml.etree.ElementTree as ET
load=lambda n:json.loads((E/(n+'.json')).read_text(encoding='utf8'))
def stats(rows,hit='passCheck'):
    a=sorted(r['ms'] for r in rows)
    return dict(n=len(a),passed=sum(r[hit] for r in rows),p50=statistics.median(a),p95=a[math.ceil(.95*len(a))-1],max=max(a),mean=round(statistics.mean(a),1),providers=dict(collections.Counter(r['provider'] for r in rows)))
report={}
details=[]
for tag,prev,current in [('regression','legacy2','qa2'),('additional','legacy-extra','held')]:
    old=load(prev);new=load(current)
    notes={1:'긴급 2건, 당일 신청 기준',6:'다른 자료의 30분. 회의 겹침에 대한 답이 없음',17:'긴급 2건, 월 신청 기준'} if tag=='regression' else {2:'긴급 2건, 월 신청 기준'}
    for b,a in zip(old,new,strict=True):
        assert a['question']==b['question'] and a['expected']==b['expected']
        n=a['n']
        b['automatic']=b['passCheck']
        if tag=='regression' and n==6:
            assert '30분' in b['answer'] and '부하 시험' in b['answer']
            b['passCheck']=False
        assert b['passCheck']==(n in ([1,17] if tag=='regression' else [2]))
        if a['expected'] is not None:
            assert a['expected'] in a['answer'].splitlines()[0] and a['sources']>0
        else:assert a['sources']==0 and a['provider']=='LOCAL' and '질문해 주세요' in a['answer']
        note=notes.get(n,'조회값 대신 발췌 또는 조회 실패' if a['expected'] else '질문과 무관한 검색 발췌를 제시')
        details.append([tag,n,a['split'],a['question'],a['expected'] or '보류',int(b['automatic']),int(b['passCheck']),note,b['ms'],b['id'],int(a['passCheck']),a['ms'],a['provider'],a['sources'],a['id'],a['answer']])
    report[tag]={k:stats(r) for k,r in [('old',old),('current',new)]}
    for split in dict.fromkeys(a['split'] for a in new):
        report[split]=[sum(r['passCheck'] for r in seq if r['split']==split) for seq in (old,new)]+[sum(r['split']==split for r in new)]
with (E/'qa-comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
    wr=csv.writer(f)
    wr.writerow('세트 번호 구분 질문 기준 기존숫자검사 기존맥락판정 기존검토의견 기존ms 기존id 신규판정 신규ms 신규제공자 관련자료수 실행id 신규답변'.split())
    wr.writerows(details)
report['initial']=stats(load('qa1'))
report['initialMiss']=[r['n'] for r in load('qa1') if not r['passCheck']]
report['testSuites']=[]
for xml in (B/'build/test-results/test').glob('TEST-*.xml'):
    r=ET.parse(xml).getroot()
    assert all(int(r.get(k))==0 for k in ['failures','errors','skipped'])
    report['testSuites'].append({'name':r.get('name'),'passed':int(r.get('tests')),'tests':[x.get('name') for x in r.findall('testcase')]})
report['hashes']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (P/'plus/questions.json',P/'plus/extra.json',P/'plus/applied.py',P/'plus/measure.py',P/'plus/quality.py',*sorted((B/'src/main/kotlin/kr/ictwork/ai/plus').glob('*.kt')))}
for tag in ['lab-ai','installed-ai']:
    results=load(tag)
    assert len(results)==12 and all(r['draft'] and r['provider']=='OLLAMA' for r in results)
    report[tag]=[dict(mode=r['mode'],ms=r['elapsedMs'],provider=r['provider'],id=r['runId']) for r in results]
report['installed-ui']=len(load('installed-accept'))
for key in ('hybrid','fallback'):
    if not (E/(key+'-work.json')).exists():continue
    jobs=load(key+'-work')
    report[key]={k:stats([r for r in jobs if k in [r['mode'],'ALL']],'check') for k in ['ALL','MINUTES','WRITE','REPLY']}
(E/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print({k:r for k,r in report.items() if k not in ['lab-ai','installed-ai','testSuites','hashes']})
print('Tests',sum(x['passed'] for x in report['testSuites']))
