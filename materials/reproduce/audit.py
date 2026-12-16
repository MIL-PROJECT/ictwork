"""Read-only recheck of archived scores. Python 3.9+ standard library."""
from pathlib import Path
from statistics import median
import json,csv,hashlib
E=Path(__file__).resolve().parents[1]/'evidence'
def read(file):return json.loads((E/file).read_text(encoding='utf8'))
for line in (E/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines():
    code,name=line.split('  ',1)
    assert hashlib.sha256((E/name).read_bytes()).hexdigest()==code,name
questions=read('agent30-gold.json')
for prefix in ('','final-'):
    results=read(prefix+'agent30.json')
    assert len(results)==len(questions)==16
    for path in ('ask','agent'):
        passes=0;times=[]
        for (cid,prompt,phrases,locations),row in zip(questions,results):
            assert cid==row['id'] and prompt==row['text']
            item=row[path]
            hits=[ref['href'] for ref in item['sources']]
            draft=item['draft']
            ok=all(draft.count(q)>=phrases.count(q) for q in set(phrases))
            if locations:
                ok=ok and all(any(ref.startswith(p) for ref in hits) for p in locations)
            else:
                ok=(not hits and item['provider']=='LOCAL')
            assert ok==item['ok']
            passes+=ok
            times.append(item['wallMs'])
        print(prefix or 'first',path,passes,'/ 16, median',median(times),'ms')
    fault=read(prefix+'agent30-recovery.json')
    assert len(set(v['draft'] for v in fault.values()))==1 and '84건' in fault['offline']['draft']
    print('Model stop and restart',[(v['provider'],v['elapsedMs']) for v in fault.values()])
for name in ['paired.jsonl','confirm-paired.jsonl']:
    rows=[json.loads(x) for x in (E/name).read_text(encoding='utf8').splitlines()]
    for variant in sorted(set(x['variant'] for x in rows)):
        part=[x for x in rows if x['variant']==variant]
        assert len(part)==36
        print(name,variant,sum(x['expected']==x['observed'] for x in part),'missed',sum(x['expected']=='URGENT' and x['observed']!='URGENT' for x in part))
print('Supported statements',sum(int(r['supported']) for r in csv.DictReader((E/'claim-audit.csv').open(encoding='utf-8-sig'))),'/144')
print('JUnit tests:',sum(len(v['cases']) for v in read('release-30.json')['tests']))
print('Windows smoke of GitHub clone:',[c['status'] for c in read('mac-clone-win-smoke.json')['checks']])
