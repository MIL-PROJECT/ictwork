from db import *
import bcrypt,requests,hashlib,uuid,datetime
def js(file,obj):
    (E/file).write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=str),encoding='utf8')
def stamp():return datetime.datetime.now().astimezone().isoformat(timespec='milliseconds')
def seed():
    if query('select count(*) from account')[0][0]:return
    with conn() as db:
        db.begin()
        with db.cursor() as c:
            for i,title in [(1,'IT 지원실'),(2,'기획실'),(3,'시설지원실')]:
                c.execute("insert into department(id,name,type) values(%s,%s,'BATTALION')",(i,title))
                c.execute("insert into work_type(id,department_id,name,sort_order) values(%s,%s,'일반 지원',1)",(i,i))
            for i,login,n,d in [(1,'reviewer','지원 담당',1),(2,'manager','검토 관리자',1),(3,'sender','문의 담당',2),(4,'outsider','시설 담당',3)]:
                c.execute("insert into personnel(id,name,department_id,position,rank_code) values(%s,%s,%s,'MEMBER','PVT')",(i,n,d))
                c.execute('insert into account(id,login_id,password_hash,display_name,personnel_id,password_change_required,show_guides) values(%s,%s,%s,%s,%s,0,0)',(i,login,bcrypt.hashpw(secret('users').encode(),bcrypt.gensalt(10,prefix=b'2a')).decode(),n,i))
            c.execute("insert into role_assignment(account_id,role_code,department_id) values(2,'DEPT_ADMIN',1)")
        db.commit()
class User:
    def __init__(self,name='reviewer'):
        self.s=requests.Session(); self.s.trust_env=False; self.name=name
        self.s.get(base+'/signin')
        r=self.s.post(base+'/api/auth/login',data={'loginId':name,'password':secret('users')},headers=self.headers())
        assert r.ok, (r.status_code,r.text[:140])
        self.get('/me')
    def headers(self):return {'X-XSRF-TOKEN':self.s.cookies.get('XSRF-TOKEN','')}
    def call(self,path,obj=None,method=None):
        return self.s.request(method or ('GET' if obj==None else 'POST'),base+'/api'+path,headers=self.headers(),json=obj,timeout=28)
    def get(self,path,obj=None,method=None):
        r=self.call(path,obj,method)
        if not r.ok:raise RuntimeError((path,r.status_code,r.text[:255]))
        return r.json() if r.content else {}
    def item(self,i):return self.get(f'/work/items/{i}?from=department')
    def request(self,title,description,department=1):
        sender=4 if self.name=='outsider' else 3
        b=dict(workStartDate=str(datetime.date.today()),title=title,content=description,place='회의실',assigneePersonnelIds=[1 if department==1 else 4],viewers=dict(personnelIds=[sender]),targets=[dict(departmentId=department,types=[dict(workTypeId=department)])],steps=[dict(kind='APPROVE',accountId=sender)])
        result=self.get('/work/requests',b)
        return query("select id from work_item where request_id=%s",(result['id'],))[0][0]
def dev():return [json.loads(l) for l in (E/'triage-dev.jsonl').read_text('utf-8-sig').splitlines() if l.strip()]
if __name__=='__main__':
    seed()
    u=User(); runs=[]
    for case in dev():
        st=time.perf_counter()
        result=u.get('/ai/analysis',dict(feature='TRIAGE',**case['input']))
        runs.append(dict(case_id=case['caseId'],run_id=uuid.uuid4().hex[:12],time=stamp(),build='a72a71e (installed WAR)',variant='original',input=case['input'],expected=case['expected']['decision'],observed=result['advice']['priority'],latency_ms=round((time.perf_counter()-st)*1000),result=result))
    print([(x['case_id'],x['observed']) for x in runs])
    if not (E/'baseline.json').exists():js('baseline.json',runs)
    print(User('sender').request('회의실 인터넷 연결 문의','연결이 이상해요'))
