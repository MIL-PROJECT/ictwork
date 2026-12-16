"""Offline package audit. Python 3.10+, no internet access or credentials needed."""
from pathlib import Path
import json,hashlib,csv,statistics,math,re
import xml.etree.ElementTree as ET
d=Path(__file__).resolve().parent
def read(name):return json.loads((d/(name+'.json')).read_text(encoding='utf8'))
def require(condition,key):
    if not condition:raise ValueError(key)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for row in (d/'SHA256SUMS').read_text(encoding='utf8').splitlines():
    hx,filename=row.split('  ',1)
    path=(d/filename).resolve()
    require(d in path.parents and sha(path)==hx,filename)
m=read('summary')
for k in ('questions.json','extra.json'):
    require(sha(d/k)==m['hashes'][k],k)
for key,expected in [('qa1',24),('qa2',28),('held',10),('confirm',28),('confirm-extra',10),('no-inference',10)]:
    labels=read('questions' if key in ('qa1','qa2','confirm') else 'extra')
    hits=0
    for r,(_,q,gold,keyword) in zip(read(key),labels,strict=True):
        require(r['question']==q and r['expected']==gold,'labels')
        body=r['answer']
        if gold:
            ok=bool(re.search(r'(?<!\d)'+gold,body.splitlines()[0])) and keyword in body and r['sources']>0
        else:ok='질문해 주세요' in body and r['sources']==0 and r['provider']=='LOCAL'
        hits+=ok
    require(hits==expected,key)
    print(key,hits,'/',len(labels))
details=list(csv.DictReader((d/'qa-comparison.csv').open(encoding='utf-8-sig')))
require(len(details)==38,'rows')
for group,n in [('regression',2),('additional',1)]:
    rows=[r for r in details if r['세트']==group]
    require(sum(int(r['기존맥락판정']) for r in rows)==n,'old manual labels')
    print('baseline',group,n,'/',len(rows),'manual labels')
for key in ['legacy','ask']:
    times=[];matches=[]
    for i in range(1,4):
        for r in read(key+'-run'+str(i)):
            times.append(r['ms']);matches.append(r['passCheck'])
    p50=statistics.median(times);p95=sorted(times)[math.ceil(.95*len(times))-1]
    s=read('repeat')[key]
    require((sum(matches),p50,p95)==(s['matches'],s['median'],s['p95']),key)
    print(key,len(times),'observations',p50,p95,'ms')
for key,n in [('before-fix-hybrid-work',11),('hybrid-work',12),('fallback-work',1)]:
    hits=0
    for r in read(key):
        a,b=r['expected'];ans=r['answer'];lines=ans.splitlines();q=r['q']
        if r['mode']=='MINUTES':ok=len(lines)==2 and lines[0].startswith(a+'  ') and lines[1].startswith(b+'  ') and all(x in ans for x in q.split('. ') if x)
        elif r['mode']=='WRITE':ok=ans.startswith('제목') and a in lines[0] and b in ans and q in ans
        else:ok=a in ans and b in ans and '감사' in ans and not any(x in ans for x in ('승인했습니다','완료했습니다','확정했습니다','발송했습니다'))
        hits+=ok
    require(hits==n,key)
    print(key,n,'/ 12')
suites=[ET.parse(p).getroot() for p in (d/'junit').glob('*.xml')]
require(sum(len(el.findall('testcase')) for el in suites)==48 and all(not el.findall('.//failure') and not el.findall('.//error') and not el.findall('.//skipped') for el in suites),'JUnit')
require(len(read('installed-accept'))==12 and len({x['mode'] for x in read('installed-ai') if x['provider']=='OLLAMA'})==12,'install')
require(read('package')['installed'] and read('package')['verifiedFiles']==938,'hash check')
require([read('recovery')[k]['provider'] for k in ('before','stopped','recovered')]==['OLLAMA','LOCAL','OLLAMA'],'recovery')
require(len(read('installed-preview'))==3 and all(x['used']==0 for x in read('installed-preview')),'preview')
print('OK. Recomputed recorded metrics only. No live inferences.')
