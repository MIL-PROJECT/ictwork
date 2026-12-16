from lab import *
import pymupdf as fitz, re, requests, csv,hashlib
from pptx import Presentation
s=O.parents[1];original=Path.home()/'alex/alex_study/military_project_final/output'
a=s/'omnis_week10_submission';g=s/'study_guide'
w=s/'llmops'; pdf=w/'output/pdf/15_week15_capstone_rehearsal.pdf'
index=[]
def proof(f,r):
    index.append([f.name,hashlib.sha256(f.read_bytes()).hexdigest(),r])
for file in [pdf,*a.glob('LMS_업로드용/*.pdf'),*a.glob('클라우드_전환_최종안/*.pdf')]:
    doc=fitz.open(file)
    pages=[re.sub(r'\s+',' ',p.get_text()).strip() for p in doc]
    picks=[3,4,*range(16,30),*range(37,49)] if file==pdf else list(range(1,len(pages)+1))
    selected=[pages[j-1] for j in picks]
    if file==pdf:
        for n,t in zip(picks,selected): print(n,t[:56] if n<43 else t[:330])
    else:print(file.parent.name,len(pages),[t[:90] for t in pages[:5]])
    proof(file,str(picks)); (T/(file.parent.name+'.txt')).write_text('\n'.join(selected),encoding='utf-8')
for f in [*a.glob('evidence/*'),g/'final/08_과제및기말프로젝트_완전정리.md',g/'_research/final/verification/ajou-lms-20261212.json',w/'week15/lecture/index.html',w/'week15/rehearsal-worksheet.md',*g.glob('week15/*.md'),*[g/f'week{i:02d}/guide.md' for i in [2,3,4,5,9,10,11,12,13,14]],*original.glob('OMNIS-Final-rehearsal-*/rehearsal-test.cjs')]:
    if not f.exists() or f.is_dir():continue
    text=f.read_text(encoding='utf-8-sig')
    if f.suffix=='.json':print(f.name, list(json.loads(text))[:8])
    if f.suffix=='.csv':assert len(list(csv.DictReader(text.splitlines())))==12
    proof(f,len(text))
for file in [*original.glob('OMNIS_original*/*.pptx'),*original.glob('OMNIS_QA*/*.pptx')]:
    p=Presentation(file)
    for i in (6,9,11,16):
        print(file.name,i,' '.join(getattr(x,'text','') for x in p.slides[i-1].shapes).strip()[:81])
    proof(file,len(p.slides))
for f in [w/'week15/lecture/index.html',pdf,w/'week15/rehearsal-worksheet.md']:
    url='https://raw.githubusercontent.com/smilesjcha/llmops-16week/main/'+f.relative_to(w).as_posix()
    try:
        r=requests.get(url,timeout=12);r.raise_for_status()
        print(f.name,'current match',r.content.replace(b'\r\n',b'\n')==f.read_bytes().replace(b'\r\n',b'\n'))
    except Exception as e:print(str(e)[:110])
(E/'sources.json').write_text(json.dumps([[re.sub(r'^\d+_[^_]+_','',x),h,v] for x,h,v in index],ensure_ascii=False,indent=2),encoding='utf-8')
