from lab import *
import pymupdf as fitz,hashlib,re
key=sys.argv[1]
folder=D/'previews'/key;folder.mkdir(exist_ok=True,parents=True)
src=T/'deck'/(key+'.pdf')
doc=fitz.open(src)
assert len(doc)==12
ss=[];pr=[]
for n,page in enumerate(doc,1):
    s=page.get_text()
    ss.append(f"[{n}] "+s)
    page.get_pixmap(matrix=fitz.Matrix(4/3,4/3),alpha=False).save(folder/f'{n:02}.png')
    page.get_pixmap(matrix=fitz.Matrix(.84,.84),alpha=False).save(folder/f's{n:02}.png')
    spans=[u for b in page.get_text('dict')['blocks'] if 'lines' in b for l in b['lines'] for u in l['spans'] if u['text'].strip()]
    pr.append(dict(page=n,hangul=len(re.findall('[가-힣]',s)),minSize=min(round(k['size'],1) for k in spans),fonts=sorted({k['font'] for k in spans}),images=len(page.get_images()),outside=sum(not page.rect.contains(fitz.Rect(k['bbox'])) for k in spans)))
print([(r['hangul'],r['images'],r['outside'],r['minSize']) for r in pr])
text='\n'.join(ss)
(folder/'text.txt').write_text(text,encoding='utf8')
(folder/'audit.json').write_text(json.dumps(dict(pdf=hashlib.sha256(src.read_bytes()).hexdigest(),pages=pr),ensure_ascii=False,indent=1),encoding='utf8')
clean=text.replace('김경은','발표자').replace('아주대학교','대학')
(D/'review'/'brief.txt').write_text(clean,encoding='utf8')
