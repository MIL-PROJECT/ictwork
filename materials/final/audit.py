"""Offline check of the recorded OMNIS observations. Requires Python 3.9+."""
import hashlib, json, statistics
from pathlib import Path
E=Path(__file__).resolve().parent/'evidence'
def read(n):return json.loads((E/(n+'.json')).read_bytes())
for line in (E/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines():
    h,p=line.split('  ',1)
    assert hashlib.sha256((E/p).read_bytes()).hexdigest()==h,p
gold=read('agent30-gold')
obs=read('final-agent30')
assert len(gold)==len(obs)==len(set(x['id'] for x in obs))==16
for path,want in [('ask',(7,6)),('agent',(16,219.5))]:
    passed=0
    for row,(key,q,tokens,paths) in zip(obs,gold):
        assert key==row['id'] and q==row['text']
        rec=row[path];text=rec['draft'];refs=[s['href'] for s in rec['sources']]
        ok=True
        for token in tokens:
            ok=ok and token in text
            text=text.replace(token,'',1)
        if paths:ok=ok and all(any(ref.startswith(p) for ref in refs) for p in paths)
        else:ok=not refs and rec['provider']=='LOCAL'
        assert ok==rec['ok']
        passed+=int(ok)
    r=(passed,statistics.median(row[path]['wallMs'] for row in obs))
    print(path,'pass, median ms',r)
    assert r==want
byid={x['id']:x['agent'] for x in obs}
assert all(t in byid['B1']['draft'] for t in ('미완료 긴급 2건','내 차례 2건','30분'))
def printer(x):
    assert '3행' in x['sources'][0]['title'] and all(t in x['sources'][0]['detail'] for t in ('52건','32건','84건'))
    assert '84건' in x['draft']
printer(byid['D1'])
assert '기록하지 않아' in byid['D2']['sources'][0]['detail'] and '4행' in byid['D2']['sources'][0]['title']
assert '5행' in byid['D2']['actions'][0]
fault=read('final-agent30-recovery')
for x in fault.values():printer(x)
assert len(set(v['draft'] for v in fault.values()))==1
assert [(x['provider'],x['elapsedMs']) for x in fault.values()]==[('OLLAMA',189),('LOCAL',34),('OLLAMA',2114)]
assert fault['offline']['warning']
print('D1 = 84, D2 top 5 vs direct 4, outage = 189 / 34 / 2114 ms')
check=read('final-agent30-boundaries')['checks']
assert [check[k] for k in ['otherAccount','otherSession','unauth','tooLong']]==[409,409,403,400]
assert all(check[v]['externalCalls']==0 and check[v]['previewOnly'] for v in ['OPENAI','ANTHROPIC','GEMINI'])
assert read('film-preview')['externalCalls']==0
assert ['work/requests',201] in read('film-send')['events'].values()
assert ['work/items/850008/receive',204] in read('film-accept')['events'].values()
assert len(set(s[2] for s in read('film-outage')['results'].values()))==1
paired=[json.loads(x) for x in (E/'confirm-paired.jsonl').read_text(encoding='utf8').splitlines()]
assert len(paired)==72
for k in ('build','model_digest','dataset_hash','policy_version','schema_version'):
    assert len({r[k] for r in paired})==1
base={r['case_id']:r['expected'] for r in paired if r['variant']=='A'}
assert len(base)==36
for v,want in [('A',(23,0)),('C',(24,4))]:
    rows=[r for r in paired if r['variant']==v]
    assert len(rows)==36 and {r['case_id']:r['expected'] for r in rows}==base
    assert sum(x['expected']=='URGENT' for x in rows)==12
    pair=(sum(x['expected']==x['observed'] for x in rows),sum(x['expected']=='URGENT' and x['observed']!='URGENT' for x in rows))
    print(v,'match /36, missed /12',pair)
    assert pair==want
tests=read('tests')
assert sum(t['tests'] for t in tests)==63 and not sum(t['failures']+t['errors']+t['skipped'] for t in tests)
trial=read('film-openai')
runs=trial['attempts']
assert [r['sessionAfterClear']['used'] for r in runs]==[5]
lookup=runs[0]['lookup']
assert lookup['status']==200 and lookup['listed'] and lookup['model']=='gpt-6.3-astra' and lookup['candidates']==48
assert all(r['sessionAfterClear']['configured']==[] for r in runs)
records={k:v for r in runs for k,v in r['results'].items()}
assert list(records)==['apiBrief','apiFollow','apiDoc','apiWrite']
for k,v in records.items():
    assert v['provider']=='OPENAI' and v['model']=='gpt-6.3-astra'
    assert v['preview_sha256']==hashlib.sha256(trial['previewText'][k].encode('utf8')).hexdigest()
assert [x['status'] for x in records.values()]==[200]*4
assert [x.get('elapsedMs') for x in records.values()]==[3943,1715,1709,3326]
assert '공용 프린터 이용 안내문 공유 요청' in records['apiWrite']['draft'] and '목요일' in records['apiWrite']['draft']
assert '내 차례 2건' in records['apiFollow']['draft']
assert all(x in records['apiBrief']['draft'] for x in ('미완료 긴급 2건','내 차례 2건','30분'))
printer(records['apiDoc'])
print('63 test results verified. Archived OpenAI demo: GPT-6.3 Astra listed, 4 approvals, 4 accepted, 1 session cleared. Offline check only.')
