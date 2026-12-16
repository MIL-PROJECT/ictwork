"""Sequential single-user comparison. Gold labels are fixed in questions.json before running."""
from probe import *
import statistics,hashlib
file=P/('plus/extra.json' if len(sys.argv)>2 and sys.argv[2]=='extra' else 'plus/questions.json')
def measure(group):
    cases=json.loads(file.read_text(encoding='utf8'))
    u=User(base)
    assert u.get('/ai/status')['provider']=='LOCAL'
    rows=[]
    resultfile=E/(group+'.json')
    for n,(split,q,expected,term) in enumerate(cases,1):
        if group=='pilot' and split!='개발':continue
        before=time.perf_counter()
        if group.startswith('legacy'):
            chat=u.get('/ai/conversations',{})
            path='/ai/conversations/'+str(chat['id'])
            answer=u.call(path+'/ask',dict(question=q))
            answer.raise_for_status()
            events=[l[6:].strip() for l in answer.content.decode('utf8').splitlines() if l.startswith('event:')]
            ms=round(1000*(time.perf_counter()-before))
            body=u.get(path)
            if 'done' not in events or len(body['messages'])!=2:raise ValueError(str((events,body.keys())))
            msg=body['messages'][-1]
            if n==1:print('fields',list(msg))
            draft=msg['content']; sources=msg.get('sources') or []
            provider='LOCAL'
            run=str(chat['id'])
        else:
            r=u.get('/ai/plus',dict(mode='ASK',text=q,provider='OLLAMA'))
            ms=round(1000*(time.perf_counter()-before))
            draft=r['draft'];sources=r['sources'];provider=r['provider'];run=r['runId']
        first=draft.splitlines()[0]
        if expected:
            pat=r'(?<!\d)'+expected.replace('건',r'(?:건|개)').replace('대',r'(?:대|개)')
            hit=bool(re.search(pat,draft) or ('단위: 건' in draft and expected.endswith('건') and re.search(r'(?m)^개수: '+expected[:-1]+r'$',draft))) and term.replace(' ','') in draft.replace(' ','')
        else:
            hit=bool(re.search('근거가 부족|확인할 수 없|찾지 못|모르|지원하지 않|질문해 주세요|근거.*없|알 수 없|답할 수 없|답변할 수 없|찾을 수 없|확인되지 않|검색할 수 없',draft)) and not re.search(r'\d+(건|개|명|분|대|원)',draft)
        row=dict(n=n,split=split,question=q,expected=expected,keyword=term,answer=draft,passCheck=hit,sources=len(sources),provider=provider,ms=ms,id=run)
        rows.append(row)
        resultfile.write_text(json.dumps(rows,ensure_ascii=False,indent=1),encoding='utf-8')
        print(n,int(hit),provider,ms,len(sources),first[:71],flush=True)
    print('cases',len(rows),'pass',sum(r['passCheck'] for r in rows),'median',statistics.median(r['ms'] for r in rows),'digest',hashlib.sha256(file.read_bytes()).hexdigest())
if __name__=='__main__':measure(sys.argv[1])
