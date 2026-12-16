"""Regenerate isolated AI+ sample data with stable primary keys."""
from pathlib import Path
import json,hashlib,sys
P=Path(__file__).resolve().parents[1]
file=P/'src/backend/src/main/resources/db/plus/R__zy_plus.sql'
stmts=[]
def quote(x):
    if x is None:return 'NULL'
    if isinstance(x,(int,float)):return str(x)
    if x.startswith('@'):return x[1:]
    return "'"+x.replace("'","''")+"'"
def add(table,cols,*values,keys=1,guard=''):
    cols=cols.split()
    assert len(cols)==len(values),(table,cols,values)
    data=list(map(quote,values))
    where=' AND '.join(k+'='+v for k,v in zip(cols[:keys],data[:keys]))
    stmts.append('INSERT INTO '+table+' ('+','.join(cols)+')\nSELECT '+','.join(data)+' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM '+table+' WHERE '+where+')'+guard+';')
def js(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def at(i):return '@DATE_SUB(NOW(),INTERVAL '+str(i)+' MINUTE)'
def day(i):return '@DATE_ADD(CURRENT_DATE, INTERVAL '+str(i)+' DAY)'
for i,name in enumerate('정하람 민서진 구다온 유은재 노이안 강지오 박나래 백지민 엄하늘 홍수현 선아름 이은서 안도윤 조하린 신가온 윤보람 김세영 서정민 권아인 송시우 이다빈 허나윤 이서율 차예담'.split()):
    add('personnel','id name department_id position rank_code memo',83000+i,name,[5,6,2,5,6,15][i%6],'MEMBER','CPL','[가상] '+['문서 편집','공유 자료 정리','접수 지원','회의실 예약','교육 안내','일정 조율'][i%6]+' 담당')
services=[
('문서 협업','전자 문서함','NORMAL',99.96),('문서 협업','공동 편집 공간','WATCH',96.71),('문서 협업','회의록 보관함','NORMAL',99.88),('문서 협업','PDF 변환 서비스','INSPECTION',97.20),
('사무 환경','좌석 예약','NORMAL',99.62),('사무 환경','공유 프린터 대기열','FAULT',83.50),('사무 환경','방문 신청','NORMAL',99.67),('사무 환경','구형 예약 양식','OFFLINE',0.00),
('회의 지원','회의실 예약','WATCH',94.24),('회의 지원','회의실 안내 게시판','NORMAL',99.52),('회의 지원','화상 회의 예약','NORMAL',99.90),('회의 지원','발표 자료 공유','NORMAL',99.24),
('교육 지원','신규 사용자 안내','NORMAL',99.77),('교육 지원','온라인 교육 신청','NORMAL',99.13),('교육 지원','설문 취합','INSPECTION',97.36),('교육 지원','자료 열람실','NORMAL',99.02)]
for i,(cat,name,state,percent) in enumerate(services):
    n=830000+i
    note='합성 예시 · 월간 가동률 수기 기록'
    add('operation_system','id department_id code name category status uptime_pct remarks version updated_at updated_by',n,[5,2,6][i%3],f'OFFICE-{i+1:03}',name,cat,state,percent,note,1,at(i*13+5),108)
    for v in (0,1):
        add('operation_history','id system_id action name category status uptime_pct remarks version recorded_at recorded_by',n*2+v,n,['CREATE','UPDATE'][v],name,cat,state if v else 'NORMAL',percent if v else 99,note,v,at(i*13+5+(1-v)*4320),108)
    if i not in (0,1,2,3,4,5,8,9):continue
    schema=js(dict(fields=[]))
    color={'NORMAL':'GREEN','WATCH':'YELLOW','FAULT':'RED','INSPECTION':'BLUE'}[state]
    label={'NORMAL':'정상','WATCH':'확인 중','FAULT':'일시 중단','INSPECTION':'점검 중'}[state]
    add('ict_box','id department_id title title_key summary_mode summary_text color_mode color schema_id values_json tables_json last_revision_no version created_by_account_id created_at updated_by_account_id updated_at',n,5,name,name,'TEXT',label,'FIXED',color,n,'{}','{}',1,0,108,at(i*13+5),108,at(i*13+5))
    add('ict_box_schema','id box_id sha256 definition created_at',n,n,sha(schema),schema,at(i*13+5))
    add('ict_box_revision','id box_id revision_no changed_by_account_id changed_at title summary_mode summary_text color_mode color shown_summary shown_color schema_id values_json tables_json',n,n,1,108,at(i*13+5),name,'TEXT',label,'FIXED',color,label,color,n,'{}','{}')
    add('ict_box_scope','id box_id department_id include_sub',n,n,2,1)

# Use native Excalidraw elements. No external images or URLs.
for i,labels in enumerate([
    '회의실 예약 흐름,공유 달력,예약 접수,공간 확인,회의 초대,일정 확정,중복 시간 확인,예약 정보 입력,참석 인원 대조,참석자에게 전달,일정 변경 반영',
    '업무 요청과 회신,요청 작성,내용 검토,담당 지정,회신 작성,결과 확인,목적과 기한,필수 항목,담당자 확인,조치 결과 기록,요청자 확인',
    '문서 협업 공간,개인 초안,공유 폴더,의견 수렴,최종본,문서 보관,파일명 확인,열람 권한,검토 메모,버전 기록,보관일 확인',
    '교육 자료 배포,교육 신청,명단 정리,교재 배포,교육 일정,만족도 조사,신청서 접수,참석자 확인,문서 링크,장소 공지,의견 취합',
    '공용 프린터 접수,요청 등록,문서 확인,출력 대기,인쇄 기록,수령 확인,사용 부서,쪽 수와 용지,처리 순서,완료 시각,담당자 회신']):
    title,*fields=labels.split(',')
    n=840000+i
    name='사무 · '+title
    add('diagram','id name owner_department_id created_by_account_id last_version_no created_at updated_at',n,name,5,108,2,at(1490+i),at(i*60+30))
    add('diagram_grant','id diagram_id permission personnel_id',n*2,n,'EDIT',5)
    add('diagram_grant','id diagram_id permission department_id',n*2+1,n,'VIEW',6)
    for v in (1,2):
        elements=[]
        def element(kind,x,y,w,h,stroke,background='transparent',**kwargs):
            ix=len(elements)
            elements.append(dict(id='office'+str(ix),type=kind,x=x,y=y,width=w,height=h,angle=0,strokeColor=stroke,backgroundColor=background,fillStyle='solid',strokeWidth=1,strokeStyle='solid',roughness=0,opacity=100,groupIds=[],frameId=None,index='a'+'0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'[ix],roundness={'type':3} if kind=='rectangle' else None,seed=677+ix,version=1,versionNonce=278+ix,isDeleted=False,boundElements=None,updated=1793148755793,link=None,locked=False,**kwargs))
        def text(s,x,y,sz,color):
            element('text',x,y,len(s)*sz,sz*1.25,color,text=s,originalText=s,fontSize=sz,fontFamily=2,textAlign='left',verticalAlign='top',containerId=None,autoResize=True,lineHeight=1.25)
        text('OMNIS    /    OFFICE     0'+str(i+1),12,10,15,'#19796d')
        text(title,12,44,32,'#163448')
        for j in range(5):
            x=j*225+12
            if j<4:text('→',x+187,165,28,'#467692')
            element('rectangle',x,112,178,150,'#93b8c8','#edf6fb' if j<4 else '#dcf6ed')
            text('0'+str(j+1),x+18,130,16,'#19796d')
            text(fields[j],x+18,166,21,'#163448')
            if v==2:text(fields[j+5],x+18,213,15,'#416378')
        text('가상 업무 예시     /     v'+str(v),12,293,15,'#5c7183')
        scene=js(dict(elements=elements))
        add('diagram_version','id diagram_id version_no kind saved_by_account_id saved_at scene_hash',n*2+v,n,v,'SAVE',108,at(i*60+30+1440*(2-v)),sha(scene))
        add('diagram_version_scene','version_id scene',n*2+v,scene)
# A new roster uses its own calendar and avoids editing existing placements.
add('duty_roster','id department_id name name_key created_at created_by_account_id',860000,5,'사무 문의 지원','사무 문의 지원',at(1000),108)
add('duty_assignee','roster_id personnel_id created_at',860000,5,at(1000),keys=2)
add('duty_rule','id roster_id kind name name_key apply_days created_at',860000,860000,'WEEKDAY','지원 담당','지원 담당',255,at(1000))
for i,p in enumerate([3,4,5,83000,83003]):
    add('duty_rule_member','rule_id personnel_id seq added_at',860000,p,i+1,at(1000),keys=2)
for i in range(45):
    add('duty_placement','id roster_id duty_date rule_id weekday_rule_id personnel_id created_at',860000+i,860000,day(i-7),860000,860000,[3,4,5,83000,83003][i%5],at(990))

# Linked request, target, viewer, assignee, workflow and approval examples.
for i,(title,content) in enumerate([
('회의실 예약 시간 중복','오후 2시 회의실 예약이 두 건입니다. 참석 인원과 대체 공간을 확인해 주세요.'),
('전자 문서함 열람 문의','공유받은 회의록이 문서함에 표시되지 않습니다. 공유 범위를 확인해 주세요.'),
('교육 자료 PDF 변환','오늘 교육 자료 세 건의 PDF 변환이 대기 중입니다. 완료 예정 안내를 요청합니다.'),
('공용 프린터 출력 대기','교육실 프린터에서 안내문 출력이 보류되었습니다. 오후 자료 배포 전에 확인을 요청합니다.'),
('공용 좌석 예약 안내','다음 주 방문자를 위해 좌석 예약 절차를 정리해 주세요.'),
('발표 양식 공유 요청','공유 폴더에 있는 발표 양식을 이번 달 양식으로 안내해 주세요.'),
('온라인 교육 참석자 명단','교육 참석 인원과 교재 수량이 일치하는지 확인해 주세요.'),
('월간 설문 취합 일정','이번 달 설문 결과 취합을 위한 회의 일정을 알려 주세요.'),
('회의실 예약 안내문 검토','회의실 안내문에 취소 절차를 추가했습니다. 게시 전 검토를 부탁드립니다.'),
('사무용 노트북 대여 문의','교육용 노트북 두 대를 빌리기 위한 신청 일정 확인을 부탁드립니다.'),
('문서 편집 권한 검토','월간 공유 자료의 편집 담당자를 지정하기 전에 확인을 요청합니다.'),
('공유 폴더 정리 일정','분기별 문서 정리 일정과 변경 안내 대상 목록을 검토해 주세요.')]):
    n=850000+i
    waiting=i>=8
    own=i in (4,5,10,11)
    who=108 if own else 106
    priority='URGENT' if i in (0,3) else 'NORMAL'
    created=at(130+i*41)
    start=day(i%4)
    add('work_request','id kind title place content work_start_date work_end_date requester_account_id requester_department_id applicant_department_name applicant_rank_code applicant_name phase sent_at created_at updated_at priority',n,'REQUEST',title,'공용 사무실',content,start,day(i%4+1),who,5,'정보통신대대 1중대 유선반','CPL' if own else 'SGT','장선우' if own else '이예준','SEND_APPROVAL' if waiting else 'SENT',None if waiting else created,created,created,priority)
    add('request_assignee','request_id personnel_id',n,5,keys=2)
    add('request_target','request_id department_id',n,5,keys=2)
    add('request_viewer','id request_id personnel_id',n,n,5 if own else 4)
    add('request_target_type','id request_id target_department_id work_type_id sort_order type_name type_department_path',n,n,5,7,0,'기타','정보통신대대 1중대 유선반')
    add('approval_doc','id doc_type request_id drafter_account_id status completed_at created_at updated_at',n,'SEND',n,who,'IN_PROGRESS' if waiting else 'DONE',None if waiting else created,created,created)
    add('approval_step','id doc_id round step_order kind assignee_account_id result acted_at',n,n,1,1,'APPROVE',105 if own else 108,'PENDING' if waiting else 'APPROVED',None if waiting else created)
    if waiting:continue
    planned=i>=6
    add('work_item','id request_id department_id origin_department_id status received_by_account_id received_at planned_by_account_id start_date end_date created_at updated_at priority',n,n,5,5,'PLANNED' if planned else 'RECEIVED',108 if planned else None,created if planned else None,108 if planned else None,start if planned else None,day(i%4+1) if planned else None,created,created,priority)
    if planned:
        add('plan_slot','id work_item_id sort_order start_date start_time end_date end_time',n,n,1,start,'10:00:00',start,'11:30:00')
        add('plan_slot_personnel','slot_id personnel_id',n,5,keys=2)
        add('work_item_note','id work_item_id author_account_id content created_at',n,n,108,'[시연] 일정 확정 전 신청 부서에 변경 사항이 있는지 다시 확인합니다.',at(30))
        add('approval_doc','id doc_type work_item_id drafter_account_id status with_plan completed_at created_at updated_at',n+100,'RECEIVE',n,108,'DONE',1,created,created,created)
        add('approval_step','id doc_id round step_order kind assignee_account_id result acted_at',n+100,n+100,1,1,'APPROVE',105,'APPROVED',created)
file.parent.mkdir(parents=True,exist_ok=True)
file.write_text('-- Generated by plus/fixtures.py for a new, isolated demonstration profile only.\n'+'\n'.join(stmts)+'\n',encoding='utf-8')
if '--test' in sys.argv:
    from harness import conn
    with conn() as db:
        db.begin()
        try:
            for run in range(2):
                with db.cursor() as c:
                    count=0
                    for s in stmts:
                        try:count+=c.execute(s)
                        except Exception:print(s[:220]);raise
                    print('rows',count)
                    if run:assert count==0
        finally:db.rollback()
