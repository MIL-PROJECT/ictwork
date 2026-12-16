"""Offline, Korean demo guide. Include only public examples and dedicated test evidence."""
from harness import *
from probe import modes
import statistics,zipfile,html,base64,xml.etree.ElementTree as ET
A=R.parent
D=A/'dist'
def load(name):return json.loads((E/(name+'.json')).read_text(encoding='utf8'))
runs,shots=load('installed-ai'),load('app/routes')
assert len(runs)==11 and all(r['provider']=='OLLAMA' for r in runs)
assert len(shots)==34 and not any(s['errors'] or '요청하신 페이지를 찾을 수 없습니다' in s['body'] for s in shots)
assert (E/'restart.json').exists() and load('restart-model')['provider']=='OLLAMA'
assert 'LINT_OK' in (A/'lint.log').read_text()
assert 'BUILD SUCCESSFUL' in (T/'b3.log').read_text(encoding='utf-8',errors='replace')
suites=[ET.parse(f).getroot().attrib for f in sorted((B/'build/test-results/test').glob('*.xml'))]
tot=sum(int(s['tests']) for s in suites)
assert tot and all(int(s[k])==0 for s in suites for k in ('errors','failures','skipped'))
tests=[{k:s[k] for k in ('name','tests','failures','errors','skipped','time')} for s in suites]
(E/'tests.json').write_text(json.dumps(tests,ensure_ascii=False,indent=2),encoding='utf8')
labels='오늘의 업무 브리핑|결재 검토|일정 충돌과 준비|조직·인력 찾기|사무 IT 자산|문서 찾기|사무 서비스 현황|구성도 목록|요청서 초안|회의록을 할 일로|회신 초안'.split('|')
queries=['긴급','회의실','회의','문서','노트북','교육','회의실','사무']+list(modes.values())[8:]
tips=['부서 미완료 업무와 긴급 표시를 먼저 대조합니다. 처리 건 상세 화면에서는 한 건에 집중할 수 있습니다.',
'현재 내 결재 차례인 요청의 출처와 확인 목록을 엽니다. 직접 판단하고 결재합니다.',
'내 일정 제목에 적힌 시간 구간을 14일 범위에서 비교합니다. 첫 실행일의 두 회의는 30분 겹칩니다.',
'부서 범위와 사무 역할을 바탕으로 문의할 사람을 찾습니다. 정형화한 사무 역할 6종을 대상으로 합니다.',
'사무 자산의 사용 여부와 대여 상태를 살핍니다.',
'열람 가능한 문서 이름과 수정일을 확인합니다. 본문을 읽으려면 원문을 여세요.',
'사무 서비스 16건을 상태별로 집계합니다. 가동률은 가상 수기 기록입니다.',
'도면 내부가 아닌 사무 구성도 이름, 최근 저장 버전, 편집 권한을 표시합니다.',
'제목을 생성하고 입력한 본문과 날짜를 유지합니다. 요청서에서 초안을 편집하고 입력 칸으로 보낼 수 있습니다.',
'문장 단위로 할 일, 결정, 확인이 필요한 내용을 표시합니다. 담당자와 기한은 원문에서 확인하세요.',
'요청 요지를 요약하고 검토용 문구를 조합합니다. 처리 건 상세 화면에서 회신 작성을 시작할 수 있습니다.']
before,after,installed=load('before'),load('after'),load('restart')
rec=load('recovery')
pack=load('package')
assert pack['installed'] and rec['stopped']['provider']=='LOCAL' and rec['recovered']['provider']=='OLLAMA'
stats={'department':'부서','personnel':'인원','equipment':'자산','diagram':'구성도','diagram_version':'구성도 저장본','operation_system':'운영 서비스','operation_history':'서비스 변경 이력','ict_box':'체계현황 카드','work_request':'업무 요청','work_item':'처리 건','approval_doc':'결재 문서','approval_route':'결재 경로','calendar_event':'개인 일정','duty_roster':'근무표','duty_placement':'근무 배정','directive':'지시사항','doc_node':'문서함 항목','work_type':'업무 유형','work_form_version':'업무 양식 버전','attribute_def':'추가 특성','ai_conversation':'대화','ai_review_event':'검토 이벤트','signup_request':'대기 중인 가입 예시'}
def pic(name,caption):
    raw=(E/'app'/(name+'.png')).read_bytes()
    return '<figure><img loading="lazy" alt="'+caption+'" src="data:image/png;base64,'+base64.b64encode(raw).decode()+'"><figcaption>'+caption+'</figcaption></figure>'
doc="""<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>OMNIS AI+ 사용 안내와 검증 기록</title>
<style>*{box-sizing:border-box}body{background:#eef3f9;color:#172547;margin:0;font:16px/1.75 "Malgun Gothic",sans-serif;word-break:keep-all}main{max-width:1040px;margin:auto;padding:32px 15px}article,header{background:white;margin-bottom:18px;border-radius:18px;padding:clamp(16px,4vw,38px)}header{background:#172757;color:white}header small{color:#95e2d3}h1{font-size:clamp(30px,5vw,46px);margin:10px 0}h2{margin:0 0 14px;font-size:23px}summary{cursor:pointer;color:#233a73;font-weight:bold}details{border-top:1px solid #dfe5ee;padding:15px 0}summary span{display:inline-block;color:#35756a;font-weight:normal;margin-left:14px;font-size:13px}figure{margin:20px 0 0}img{width:100%;border:1px solid #dfe5ee;border-radius:10px}figcaption,small{font-size:13px;color:#51617d}table{width:100%;font-size:14px;border-collapse:collapse}td,th{padding:7px 5px;text-align:right;border-bottom:1px solid #eee}td:first-child,th:first-child{text-align:left}code,pre{white-space:pre-wrap;overflow-wrap:anywhere;padding:6px;background:#eef3fa;border-radius:6px;font:14px/1.8 Consolas,"Malgun Gothic",monospace}pre{padding:15px}header a{color:#fff;margin-right:22px;text-decoration:underline}b{font-weight:700}li{margin:8px 0}</style><main>
<header><small>OMNIS &nbsp; / &nbsp; AI+ &nbsp; · &nbsp; 2026.12.15 &nbsp; · &nbsp; Windows x64</small><h1>AI+ 체험 안내</h1><p>업무를 찾고, 원문과 비교하고, 직접 편집해 보세요. 가상 사무 데이터와 내 PC의 Qwen2.5 3B 모델을 사용합니다.</p><a href="#modes">기능 11개</a><a href="#data">시연 데이터</a><a href="#checks">검증 기록</a></header>
<article><h2>바탕화면에서 시작하기</h2>
<ol><li><b>OMNIS AI+</b>를 열고 <b>AI+ 체험 시작</b>을 누르세요. 기존 OMNIS와 별도 폴더, DB, 로그인 세션을 씁니다. 첫 실행은 초기화로 시간이 더 걸립니다.</li>
<li><b>일정 충돌·준비</b>에서 예시 <b>회의</b>를 누르세요. 처음 설치한 날의 두 일정이 오전 10시 30분부터 11시까지 겹치는지 확인하세요.</li>
<li><b>업무 요청 초안</b>은 요청서에서도 열립니다. 내용을 편집해 요청서로 옮기세요. 제출과 결재는 사용자가 직접 합니다.</li>
<li><b>관리 → 장비·구성도 → 구성도</b>에서 <b>사무 · 회의실 예약 흐름</b>을 열고 판 기록을 비교하세요. 운영 관리에서는 서비스 상태와 변경 이력을 볼 수 있습니다.</li></ol>
<p>공용 시연 계정이 있는 로컬 체험판입니다. 실명·민감 정보·비밀번호를 입력하지 마세요. 권한에 따라 메뉴와 집계가 달라집니다. 시연 데이터는 최초 설치일을 기준으로 생성되어 시간이 지나면 개인 일정 검색 결과가 달라집니다.</p>"""
doc+=pic('ai','설치본의 AI+ 홈 화면')+'</article><article id="modes"><h2>11개 기능 직접 써 보기</h2><p>항목을 펼치면 입력 예시와 설치본에서 얻은 결과가 표시됩니다. 조회 8종은 빈 검색어로 전체 범위를 조회한 결과이며, 작성 3종은 예시 문장을 사용했습니다.</p>'
for row,title,query,tip in zip(runs,labels,queries,tips):
    doc+=f'<details><summary>{title}<span>{row["provider"]} · {row["elapsedMs"]:,} ms</span></summary><p>{tip}</p><b>입력 예시</b><p>{html.escape(query)}</p><b>실행 결과</b><pre>{html.escape(row["draft"])}</pre><small>{html.escape(row.get("warning") or "")}</small></details>'
doc+='</article><article id="data"><h2>합성 데이터 현황</h2><p>왼쪽 두 열은 스케줄러를 끈 별도 시험 DB에서 추가 시드 전후를 비교한 값입니다. 설치본에는 스케줄러와 실제로 실행한 시연 대화·검토 이력이 반영되어 있습니다.</p><table><tr><th>항목</th><th>기본 시드</th><th>보강 후</th><th>설치본</th></tr>'
for k,v in stats.items():doc+=f'<tr><td>{v}</td><td>{before[k]:,}</td><td>{after[k]:,}</td><td>{installed[k]:,}</td></tr>'
doc+='</table><p>기본 체험 계정에는 구성도 6건, 체계현황 카드 17건, 사무 서비스 16건이 보입니다. 전체 10개 구성도 중 권한이 없는 자료는 표시되지 않습니다. 가입 신청 예시는 승인 대기 상태로 남겼습니다.</p>'+pic('department-diagrams-840000','편집 가능한 회의실 예약 흐름 예시')+'</article>'
doc+=f"""<article id="checks"><h2>어디까지 검증했나요?</h2><ul>
<li>설치본에서 모드별 1건씩 11건 모두 Ollama를 사용했습니다. 서버 처리 시간 중앙값은 {statistics.median(r['elapsedMs'] for r in runs):g}ms이며 첫 요청은 {runs[0]['elapsedMs']:,}ms였습니다. 모델 응답 여부와 문안의 정확도는 별도로 판단해야 합니다.</li>
<li>같은 자료로 90초 안에 조회하면 메모리에서 재사용할 수 있습니다. 사용자가 쓴 원문은 이 캐시에 저장하지 않습니다. 질의응답 탭은 기존 LOCAL 규칙 엔진을 사용합니다.</li>
<li>시험 DB에서 로컬 모델을 중지하자 규칙 기반 초안으로 전환됐습니다. 모델 재실행 후 같은 검색으로 실제 모델 응답이 복구됐습니다. 앱에서 연결이 끊긴 경우 창을 닫고 다시 실행하세요.</li>
<li>테스트 {tot}건, 로그인 후 일반·관리 34개 경로의 초기 표시, 11개 모드, 390px 화면, 요청서 본문 삽입과 처리 건의 회신 입력을 검증했습니다. 모든 생성·삭제·수정 조합이나 모든 Windows 환경을 검증한 것은 아닙니다.</li>
<li>설치 파일 {pack['verifiedFiles']}개 항목의 해시를 대조했습니다. 정상 종료 후 다시 열어 주요 테이블 21개의 행 수와 검토 이력, 모델 응답을 확인했습니다.</li>
<li>시연 자료에 대한 결과입니다. 문서와 구성도 요약은 파일명·저장 정보 중심입니다. 모델이 선택한 자료와 문장은 원문과 대조하세요. 우선순위 추천은 자동 적용하지 않습니다.</li></ul>
<h2>설치 정보</h2><p>사용자 전용 Windows x64 설치 파일입니다. 전자 서명은 없습니다. 기존 OMNIS Final과 독립적이며 기존 설치본을 덮어쓰지 않습니다. 설치본을 다시 실행하면 같은 파일을 검증합니다. 다른 기기 성능은 확인하지 않았습니다.</p>
<pre>%LOCALAPPDATA%\\Programs\\OMNIS AI Plus
%APPDATA%\\OMNIS AI Plus
OMNIS-AI-Plus-Setup.exe
SHA-256  {pack['sha256']}</pre></article></main></html>"""
(D/'OMNIS-AI-Plus.html').write_text(doc,encoding='utf8')
with zipfile.ZipFile(D/'OMNIS-AI-Plus-Evidence.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(E.glob('*.json')): z.write(p,p.name)
    for p in sorted((E/'app').iterdir()):
        if p.suffix in ('.png','.json'):z.write(p,'screens/'+p.name)
    for f in ('installed.log','menus.log','restart.log','lint.log','verify3.log'):z.write(A/f,'checks/'+f)
with zipfile.ZipFile(D/'OMNIS-AI-Plus-Evidence.zip') as z:assert not z.testzip()
print(len(doc),len(shots),tot,statistics.median(r['elapsedMs'] for r in runs))
