from trial import *
import zipfile,collections,difflib,math
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def launch(model):
    war=next((B/'build/libs').glob('*.war'))
    dest=T/('bench-'+digest(war)[:10]);dest.mkdir(exist_ok=True)
    java=BIN/'java/bin'
    if not (dest/'Bench.class').exists():
        with zipfile.ZipFile(war) as z:
            for n in z.namelist():
                if n.startswith(('WEB-INF/classes/kr/ictwork/ai/review/','WEB-INF/lib/')):z.extract(n,dest)
    cp='.;WEB-INF/classes;WEB-INF/lib/*'
    sp.run([java/'javac.exe','-cp',cp,'-d','.',str(P/'capstone/Bench.java')],cwd=dest,check=True)
    return sp.Popen([java/'java.exe','-Xmx128m','-XX:+UseSerialGC','-Dfile.encoding=UTF-8','-cp',cp,'Bench',model],cwd=dest,stdin=sp.PIPE,stdout=sp.PIPE,encoding='utf-8',bufsize=1)
def perform(process,case,v,inspect=False):
    body=dict(**case['input'],v=v)
    if inspect:body['inspect']=True
    process.stdin.write(json.dumps(body,ensure_ascii=False)+'\n');process.stdin.flush()
    return json.loads(process.stdout.readline())
def execute(model,dataset,tag,mode,variants='AB'):
    assert not os.getenv('OMNIS_E2E_AI_MOCK')
    version=requests.get('http://127.0.0.1:12465/api/version').json()
    tags=requests.get('http://127.0.0.1:12465/api/tags').json()['models']
    md=next(x['digest'] for x in tags if x['name']==model)
    datahash=digest(dataset)
    data=[json.loads(x) for x in dataset.read_text('utf-8-sig').splitlines() if x.strip()]
    if mode=='heldout':
        assert datahash==(E/('frozen.sha256' if variants=='AB' else 'confirm.sha256')).read_text().strip()
        assert len(data)>=30 and len({x['caseId'] for x in data})==len(data)
        assert len({x['group'] for x in data})==6 and len({x['input']['title'] for x in data})==len(data)
        assert all(any(x['basis'] in field for field in x['input'].values()) for x in data)
    build=digest(next((B/'build/libs').glob('*.war')))
    p=launch(model)
    try:
        req={v:perform(p,dev()[0],v,True) for v in variants}
        rules={k:x['messages'][0]['content'].splitlines() for k,x in req.items()}
        assert len(rules['A'])==len(rules[variants[1]]) and sum(x!=y for x,y in zip(*rules.values()))==1
        js(tag+'-request.json',req); (E/(tag+'.diff')).write_text('\n'.join(difflib.unified_diff(*rules.values(),fromfile='A',tofile=variants[1],lineterm='')),encoding='utf8')
        js(tag+'-info.json',dict(ollama=version,model=model,digest=md,war_sha256=build,dataset_sha256=datahash,started_at=stamp(),concurrency=1,mock=False,timeout_ms=15000))
        warm=perform(p,dev()[0],variants[1])
        js(tag+'-warmup.json',warm)
        with (E/(tag+'.jsonl')).open('x',encoding='utf-8') as f:
            for i,c in enumerate(data):
                for v in ((variants if i%2==0 else variants[::-1]) if mode=='heldout' else 'B'):
                    started=stamp(); now=time.perf_counter()
                    res=perform(p,c,v)
                    elapsed=round((time.perf_counter()-now)*1000)
                    valid=not res['fallback'] and res['provider']=='OLLAMA'
                    exp=c['expected']['decision']; obs=res['decision'] if valid else 'FAIL'
                    hit=valid and res['decision']==exp
                    question=valid and obs=='REVIEW' and bool(res['questions']) and any(w in ' '.join(res['questions']) for w in c.get('questionTerms',['현재','영향','범위','지속']))
                    quote=valid and bool(res['quote']) and any(res['quote'] in part for part in c['input'].values())
                    rec=dict(case_id=c['caseId'],run_id=uuid.uuid4().hex,variant=v,build=build[:16],model_digest=md,prompt_version=res['promptVersion'],schema_version='impact-v1',dataset_hash=datahash,policy_version='office-v1',selected_provider='OLLAMA',actual_provider=res['provider'],fallback=res['fallback'],expected=exp,observed=obs,latency_ms=res['latencyMs'],bridge_ms=elapsed,tokens_in=res['tokensIn'],tokens_out=res['tokensOut'],error_code=res['errorCode'],decision=res['decision'],evidence_path=tag+'.jsonl',started_at=started,match=hit,question_ok=question,quote_exact=quote,response=res)
                    f.write(json.dumps(rec,ensure_ascii=False)+'\n');f.flush()
                    print(c['caseId'],v,exp,obs,res['errorCode'],res['latencyMs'],flush=True)
    finally:p.stdin.close();p.wait(timeout=10)
if __name__=='__main__':
    if sys.argv[1]=='dev':
        for model,tag in [('qwen2.5:3b','pilot25'),('qwen3:4b','pilot3')]: execute(model,E/'triage-dev.jsonl',tag+sys.argv[2],'dev')
    elif sys.argv[1]=='confirm':execute('qwen2.5:3b',E/'confirm.jsonl','confirm-paired','heldout','AC')
    else:execute(sys.argv[2],E/'heldout.jsonl',sys.argv[3],'heldout')
