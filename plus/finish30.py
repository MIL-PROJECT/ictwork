"""Publish only verified academic files in an isolated run directory."""
from harness import *
import shutil,hashlib,zipfile,re,csv,statistics,xml.etree.ElementTree as ET,pymupdf as pdf
A=R.parent; root=A.parent;old=root/'evidence';dist=A/'dist';work=A/'work';evidence=A/'evidence';submit=A/'submit'
for p in (work,evidence,submit):p.mkdir(exist_ok=True)
def copy(x,y):
    y.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(x,y)
    return y
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,s):p.write_text(s,encoding='utf8')
def save(p,v):write(p,json.dumps(v,ensure_ascii=False,indent=1))
def read(x):return json.loads(x.read_text('utf8'))
def archive(path,folder,files):
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for p in sorted(files):
            if p.is_file():z.write(p,p.relative_to(folder).as_posix())
    with zipfile.ZipFile(path) as z:assert z.testzip()==None
deck='OMNIS_기말프로젝트_발표자료'
main=copy(A/'deck/p32.pdf',submit/(deck+'.pdf'))
editable=copy(A/'deck/final/p32.pptx',work/(deck+'.pptx'))
assert sha(editable)==read(A/'deck/p32.validation.json')['finalSha256']
with zipfile.ZipFile(editable) as z:
    assert len([s for s in z.namelist() if re.match('ppt/notesSlides/notesSlide[0-9]+.xml',s)])==12
    assert not any(b'TargetMode="External"' in z.read(s) for s in z.namelist() if s.endswith('.rels'))
    assert all('김경은'.encode() in z.read(s) for s in ('ppt/slides/slide1.xml','ppt/notesSlides/notesSlide1.xml'))
copy(A/'film/내레이션_5분.md',work/'내레이션_5분.md')
for p in dist.iterdir():
    if p.suffix in ('.docx','.pdf','.mp4','.srt','.md'):copy(p,work/p.name)
assert sha(work/'OMNIS_시연_5분.mp4')==read(A/'film/video-check.json')['sha256']
for name in ['video-check.json']:copy(A/'film'/name,evidence/name)
assert len(list(submit.iterdir()))==1
verif=[]
for p,n in [(main,12),(work/'OMNIS_기말프로젝트_보고서.pdf',5),(work/'OMNIS_발표대본_5분.pdf',4)]:
    independent=copy(p,A/'offline-view'/p.name)
    doc=pdf.open(independent)
    assert len(doc)==n
    for pg in doc:
        raw=pg.get_text()
        assert sum('가'<=t<='힣' for t in raw)>38
        assert '\ufffd' not in raw and 'C:\\Users' not in raw
        pg.get_pixmap(matrix=pdf.Matrix(.8,.8))
    assert '김경은' in doc[0].get_text()
    verif.append(dict(name=p.name,pages=n,hash=sha(p)))
    doc.close()
save(evidence/'PDF확인.json',verif)
for p in E.glob('*.json'):
    if p.name.startswith(('agent30','final-agent30','lab-agent-ui','installed-agent-ui','offline-agent-ui','mac-clone-win-smoke','doc-lifecycle','release-30','deck-pages','lab-diagnostics','accept','package')):copy(p,evidence/p.name)
for p in (E/'lab').glob('*result.png'):copy(p,evidence/'screens'/p.name)
for p in ['new-neutral.png','approvals.png']:copy(old/'screens'/p,evidence/'screens'/('prior-'+p))
for p in ['claim-audit.csv','blind-audit.csv','heldout.jsonl','confirm.jsonl']:copy(old/p,evidence/p)
for p in ['paired.jsonl','confirm-paired.jsonl']:
    lines=[json.loads(s) for s in (old/p).read_text('utf8').splitlines()]
    clean=[{k:v for k,v in row.items() if k not in ('evidence_path','started_at','run_id')} for row in lines]
    write(evidence/p,'\n'.join(json.dumps(row,ensure_ascii=False) for row in clean)+'\n')
for f in ['agent30-gold.json','agent30.json','final-agent30.json']:
    assert len(read(evidence/f))==16
with (evidence/'questions-16.csv').open('w',encoding='utf-8-sig',newline='') as f:
    out=csv.writer(f);out.writerow(['차수','ID','질문','기대 문구','필수 경로','기능','응답 방식','서버 ms','왕복 ms','조건 통과','출처 수','답변','첫 행동'])
    for run,name in [('1차','agent30.json'),('재검','final-agent30.json')]:
        results=read(evidence/name)
        for cid,text,terms,links in read(evidence/'agent30-gold.json'):
            row=next(r for r in results if r['id']==cid)
            assert row['text']==text
            for k in ['ask','agent']:
                v=row[k];remainder=v['draft'];ok=True
                for word in terms:
                    ok&=word in remainder
                    remainder=remainder.replace(word,'',1)
                if links:ok&=all(any(s['href'].startswith(base) for s in v['sources']) for base in links)
                else:ok=not v['sources'] and v['provider']=='LOCAL'
                assert ok==v['ok']
                out.writerow([run,cid,text,' / '.join(terms),' / '.join(links),k,v['provider'],v['elapsedMs'],v['wallMs'],int(ok),len(v['sources']),v['draft'],next(iter(v['actions']),'')])
        print(run,[(sum(r[k]['ok'] for r in results),statistics.median(r[k]['wallMs'] for r in results)) for k in ['ask','agent']])
check=[]
for p in ['paired.jsonl','confirm-paired.jsonl']:
    records=[json.loads(line) for line in (evidence/p).read_text('utf8').splitlines()]
    for v in sorted(set(r['variant'] for r in records)):
        group=[r for r in records if r['variant']==v]
        assert len(group)==36
        check.append((group[0]['case_id'][0],v,sum(t['match'] for t in group),sum(t['expected']=='URGENT' and not t['match'] for t in group)))
print('prior',check)
assert [r[2:] for r in check]==[(22,0),(19,5),(23,0),(24,4)]
assert sum(int(r['supported']) for r in csv.DictReader((evidence/'claim-audit.csv').open(encoding='utf-8-sig')))==53
assert read(E/'db-check-before.json')==read(E/'db-check-after.json')
m=read(E/'mac-clone-win-smoke.json')
assert m['ok'] and len(m['checks'])==11 and m['sha256']==read(E/'package.json')['war']
assert all(y['provider']=='OLLAMA' for y in read(E/'installed-agent-ui.json'))
save(evidence/'QA.json',dict(earlier=check,installFiles=938,adminAndPersonnelRoleHashesEqual=True,tableCountsEqual=17,
    macRepo='https://github.com/alex50027319/omnis-studio-mac',commit='1846ec507385c1546934ac9a033f07065683e904',runtime='Windows',nativeMacTested=False,
    classGuideSHA256=sha(A/'w15-official.pdf'),junitCases=sum(len(r['cases']) for r in read(E/'release-30.json')['tests'])))
write(evidence/'읽어주세요.md','''# 검증 자료

questions-16.csv는 사무 질의 16개의 같은 입력을 두 기능에 넣은 1차 및 재검 기록 64행이다. agent30-gold.json은 사전 조건이다. 답변에서 기대 문구가 각각 몇 번 나타났는지, 출처 경로가 맞는지를 확인한다. 근거를 제시하지 말아야 하는 경우는 출처 0건과 LOCAL을 확인한다. 모델 추천의 의미 적합성은 이 점수에 포함되지 않는다.

agent30.json과 final-agent30.json은 1차와 재검, recovery는 모델을 실제로 중지한 기록, boundaries는 세션과 외부 미리보기 기록이다. doc-lifecycle.json은 합성 문서의 추가·제외·복원을 기록했다. 파일에 포함된 링크는 앱 내부 위치이며 외부에서 접속할 필요는 없다.

H와 J는 이전 검토판의 별도 분류 실험이다. heldout.jsonl과 confirm.jsonl은 각각 H와 J 입력, paired.jsonl과 confirm-paired.jsonl은 경로와 실행 식별자를 덜어낸 응답 기록이다. claim-audit.csv의 supported는 144건에 대한 설명 지지 판정이다. blind-audit.csv는 24건 재검이다. 모든 데이터는 합성 사례다.

QA.json과 release-30.json은 시험 수와 설치 검증을 담았다. mac-clone-win-smoke.json은 Windows에서 새로 복제한 공통 WAR를 확인한 기록이다. 실제 Mac의 검사 결과는 포함되지 않는다.
''')
for f in evidence.rglob('*'):
    if f.is_file() and f.suffix in ('.json','.jsonl','.csv','.txt','.md'):
        content=f.read_text('utf-8-sig')
        assert not re.search(r'(?i)(?:[a-z0-9._-]{3,60}@[a-z][a-z0-9-]+\.\w+|sk-[a-z0-9_-]{20,}|ghp_[\w]{30,}|C:[\\/]+Users|Bearer [A-Za-z0-9_]{10,})',content),f
write(evidence/'SHA256SUMS.txt',''.join(sha(p)+'  '+p.relative_to(evidence).as_posix()+'\n' for p in sorted(evidence.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.txt'))
audit=work/'OMNIS_실행증거.zip'
archive(audit,evidence,list(evidence.rglob('*')))
aux=[f for f in work.iterdir() if f.suffix in ('.md','.srt','.docx')]
supp=dist/'OMNIS_보조자료.zip'
archive(supp,work,aux)
bundle=dist/'OMNIS_15주차_전체자료.zip'
archive(bundle,A,[main,*list(work.iterdir())])
mail=[main,editable,work/'OMNIS_기말프로젝트_보고서.pdf',work/'OMNIS_시연_5분.mp4',work/'OMNIS_발표대본_5분.pdf',audit,supp]
assert all(p.exists() for p in mail)
save(A/'mail.json',[{'path':str(p),'sha':sha(p),'bytes':p.stat().st_size} for p in mail])
print('Mail bytes',sum(p.stat().st_size for p in mail),'bundle',bundle.stat().st_size)
