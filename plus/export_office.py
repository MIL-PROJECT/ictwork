"""Export local native documents without publishing or closing unrelated files."""
from harness import *
import win32com.client as com,pymupdf as pdf,re,hashlib
from PIL import Image
a=R.parent; dest=a/'dist'
def powerpoint(k):
    original=a/'deck/final'/(k+'.pptx')
    target=a/'deck'/(k+'.pdf')
    power=com.Dispatch("PowerPoint.Application")
    doc=power.Presentations.Open(str(original),-1,0,0)
    try:
        print('Slides',doc.Slides.Count)
        doc.SaveAs(str(target),32)
    finally:doc.Close()
    render(target,'deck',12,3)
def word(k,n):
    file=dest/(k+'.docx')
    target=dest/(k+'.pdf')
    app=com.DispatchEx('Word.Application')
    app.Visible=False
    app.DisplayAlerts=0
    try:
        doc=app.Documents.Open(str(file),ConfirmConversions=False,ReadOnly=True,AddToRecentFiles=False,Visible=False)
        print('Pages',doc.ComputeStatistics(2))
        doc.ExportAsFixedFormat(str(target),17,OpenAfterExport=False,CreateBookmarks=1)
        doc.Close(False)
    finally:app.Quit(0)
    render(target,k,n,3)
def render(path,key,n,col):
    folder=D/'previews'/key;folder.mkdir(exist_ok=True,parents=True)
    doc=pdf.open(path);audit=[];pages=[];whole=[]
    for i,page in enumerate(doc,1):
        raw=page.get_text()
        whole.append(f'[{i}] '+raw)
        parts=[u for b in page.get_text('dict')['blocks'] if 'lines' in b for l in b['lines'] for u in l['spans'] if u['text'].strip()]
        audit.append(dict(page=i,hangul=len(re.findall('[가-힣]',raw)),minSize=min([round(k['size'],1) for k in parts] or [0]),images=len(page.get_images()),outside=sum(not (page.rect+(-1,-1,1,1)).contains(pdf.Rect(k['bbox'])) for k in parts)))
        pix=page.get_pixmap(matrix=pdf.Matrix(1.6,1.6),alpha=False)
        pix.save(folder/f'{i:02}.png')
        im=Image.frombytes('RGB',[pix.width,pix.height],pix.samples)
        im.thumbnail((470,600))
        pages.append(im)
    w,h=pages[0].width+8,pages[0].height+8
    tile=Image.new('RGB',(w*col,h*((len(pages)+col-1)//col)),'#d2dbe4')
    for i,page in enumerate(pages):tile.paste(page,(w*(i%col)+4,h*(i//col)+4))
    tile.save(a/(key+'-review.png'))
    (folder/'text.txt').write_text('\n'.join(whole),encoding='utf8')
    (E/(key+'-pages.json')).write_text(json.dumps(dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),pages=audit),ensure_ascii=False,indent=1),encoding='utf8')
    print([(p['hangul'],p['outside']) for p in audit],flush=True)
    assert len(pages)==n
if __name__=='__main__':
    if sys.argv[1]=='deck':powerpoint(sys.argv[2])
    else:word(sys.argv[1],int(sys.argv[2]))
