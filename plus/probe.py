"""Checks for isolated AI+ lab and locally installed demo. No production database."""
from harness import *
import requests,re
def setupLab():
    with conn() as db:
        desktop=(P/'desktop/main.cjs').read_text()
        def token(key):return re.search("const "+key+" = '([^']+)'",desktop)[1]
        with db.cursor() as c:
            c.execute("UPDATE account SET password_hash=%s,password_change_required=0 WHERE login_id in ('bn1-co1-admin','sysadmin','bn1-co1-s1-m1','bn1-cmdr') AND password_hash=%s",(token('demoHash'),token('seedHash')))
            print('provisioned lab-only accounts',c.rowcount)
def installed():
    path=Path(os.environ['APPDATA'])/('OMNIS AI Plus Studio' if os.environ.get('OMNIS_AI_WORK') else 'OMNIS AI Plus')/'service/spring.log'
    return 'http://127.0.0.1:'+re.findall(r'Tomcat started on port\(s\): (\d+)',path.read_text(encoding='utf-8',errors='ignore'))[-1]
class User:
    def __init__(self,origin,name='bn1-co1-admin'):
        self.s=requests.Session()
        self.s.trust_env=False
        self.url=origin
        self.s.get(origin+'/signin',timeout=10).raise_for_status()
        r=self.s.post(origin+'/api/auth/login',data={'loginId':name,'password':'Local-Demo-Init!26'},headers=self.headers(),timeout=12)
        assert r.ok,(r.status_code,r.text[:120])
        self.me=self.get('/me')
    def headers(self):return {'X-XSRF-TOKEN':self.s.cookies.get('XSRF-TOKEN','')}
    def call(self,path,obj=None):
        return self.s.request('GET' if obj is None else 'POST',self.url+'/api'+path,json=obj,headers=self.headers(),timeout=50)
    def get(self,path,obj=None):
        r=self.call(path,obj)
        if not r.ok:raise RuntimeError((path,r.status_code,r.text[:240]))
        return r.json() if r.content else {}
def summary(user):
    print(user.me.keys())
    for path in ('/operations','/diagrams','/ict-status','/ai/review/config','/ai/review/850000','/ai/plus/config'):
        r=user.call(path)
        if not r.ok:print(path,r.status_code,r.text[:90]);continue
        data=r.json()
        print(path,len(data) if isinstance(data,list) else {k:len(v) if isinstance(v,list) else str(v)[:30] for k,v in data.items()})
def counts(name):
    with conn() as db:
        c=db.cursor()
        c.execute('show tables')
        result={}
        for table, in c.fetchall():
            c.execute('select count(*) from '+table)
            result[table]=c.fetchone()[0]
        (E/(name+'.json')).write_text(json.dumps(result,indent=1))
        print(name,len(result))
modes=dict(TODAY='',APPROVAL='',SCHEDULE='',PEOPLE='',ASSET='',DOCS='',OPS='',DIAGRAM='',
    WRITE='회의실 예약 일정이 두 건 겹쳤습니다. 내일 오전까지 빈 공간을 확인해 주세요.',
    MINUTES='교육 자료는 민지가 목요일까지 정리합니다. 지훈은 금요일에 세미나 일정을 공지합니다. 장소는 미정입니다.',
    REPLY='공동 문서함에 회의록을 올려 달라는 요청을 받았습니다. 업로드 일정은 아직 정하지 않았습니다.')
if os.environ.get('OMNIS_AI_WORK'):modes['ASK']='오늘 회의 시간은 얼마나 겹치나요?'
def checks(origin,tag):
    user=User(origin)
    summary(user)
    data=[]
    for mode,query in modes.items():
        r=user.call('/ai/plus',dict(mode=mode,text=query))
        if not r.ok:
            print('FAILED',mode,r.status_code,r.text[:160]);continue
        b=r.json()
        print(mode,b['provider'],b['elapsedMs'],len(b['sources']),b['draft'][:63].replace('\n',' '),b.get('warning'))
        data.append(b)
        (E/(tag+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    for case in (dict(mode='TODAY'),dict(mode='TODAY',focusId=850000),dict(mode='BAD'),dict(mode='WRITE',text=''),dict(mode='MINUTES',text='가'*2001),dict(mode='OPS',text='비어있는검색결과1234')):
        r=user.call('/ai/plus',case)
        print(case['mode'],r.status_code,r.json().get('warning') if r.ok else r.text[:100])
    anon=requests.get(origin+'/api/ai/plus/config',timeout=8)
    print('anonymous',anon.status_code)
    assert anon.status_code in (401,403)
    assert len(data)==len(modes) and all(b['draft'] for b in data)
if __name__=='__main__':
    if sys.argv[1]=='initial':
        setupLab();counts('before');summary(User(base))
    elif sys.argv[1]=='lab':
        counts('after');checks(base,'lab-ai')
    elif sys.argv[1]=='installed':checks(installed(),'installed-ai')
    elif sys.argv[1]=='summary':summary(User(installed()))
