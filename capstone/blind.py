from lab import *
import random
rand=random.Random(1215); keys=[]; rows=[]
for src,p,v in [('heldout','paired','B'),('confirm','confirm-paired','C')]:
    cases={r['caseId']:r['input'] for r in map(json.loads,(E/(src+'.jsonl')).read_text('utf8').splitlines())}
    runs=list(map(json.loads,(E/(p+'.jsonl')).read_text('utf8').splitlines()))
    for variant in ('A',v):
        for r in rand.sample([x for x in runs if x['variant']==variant],6):
            rows.append((r['case_id'],variant,cases[r['case_id']],r['response']['impact']))
rand.shuffle(rows); out=[]
for n,(i,v,a,b) in enumerate(rows,1):
    keys.append(dict(n=n,case_id=i,variant=v));out.append(dict(n=n,text=list(a.values()),claim=b))
(E/'blind-key.json').write_text(json.dumps(keys),encoding='utf8')
(E/'blind-input.jsonl').write_text('\n'.join(json.dumps(r,ensure_ascii=False) for r in out),encoding='utf8')
