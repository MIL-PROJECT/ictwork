import {Presentation, PresentationFile} from '@oai/artifact-tool';
import fs from 'node:fs'; import path from 'node:path'; import {pathToFileURL} from 'node:url';
const root=process.env.OMNIS_AI_WORK, E=root+'/lab/evidence/',stage=process.cwd(),k=process.argv[2]||'v1',file=stage+'/'+k;
const deck=Presentation.create({slideSize:{width:1280,height:720}});
const load=x=>JSON.parse(fs.readFileSync(E+x+'.json','utf8'));
let s,n=0; const navy='#102842',steel='#405974',sea='#006D65',amber='#A13C1C',pale='#E7F5F2',grey='#F0F4F8',white='#FFFFFF',font='Malgun Gothic'
const rect=(left,top,width,height)=>({left,top,width,height})
function t(str,x,y,w,h,size=23,col=navy,bold=false,align='left'){
 const b=s.shapes.add({name:'본문 '+str.slice(0,20),geometry:'textbox',position:rect(x,y,w,h),fill:'none',line:{fill:'none',width:0}});
 b.text=str;b.text.style={typeface:font,fontSize:size,bold,color:col,alignment:align,verticalAlignment:'middle',wrap:'square',autoFit:'none',insets:{left:0,right:0,top:0,bottom:0}};return b
}
function page(section,title,foot,dark=false){
 s=deck.slides.add();s.background.fill=dark?navy:white;n++;
 const c=dark?white:navy,a=dark?'#75E1CB':sea;
 t('OMNIS     /     '+section,55,22,1150,30,18,a,true)
 if(title)t(title,53,58,1180,65,39,c,true)
 t(foot,55,662,1060,37,16,dark?'#C2D6E9':steel)
 t(String(n).padStart(2,'0')+'   /   12',1115,662,110,37,17,a,true,'right')
}
function table(x,y,widths,data,h=50,z=21,em=[]){
 const r=data.length,d=widths.length, tb=s.tables.add({rows:r,columns:d,left:x,top:y,width:widths.reduce((a,b)=>a+b,0),height:r*h,columnWidths:widths,values:data.map(r=>r.map(String))})
 for(let i=0;i<r;i++){tb.rows[i].height=h
 for(let j=0;j<d;j++){
 const c=tb.getCell(i,j);c.fill=i===0?navy:em.includes(i)?pale:i%2?grey:'#FAFBFD';
 c.margins={left:14,right:8,top:3,bottom:3};c.anchor='center';
 c.text.style={typeface:font,fontSize:z,bold:i===0||j===0||em.includes(i),color:!i?white:em.includes(i)?sea:navy,alignment:'left',verticalAlignment:'middle',wrap:'square',autoFit:'none'}
 }}return tb
}
function img(id,box,x,y,w){
 const [l,u,a,b]=box,[iw,ih]=id.startsWith('lab/')?[1082,id.includes('offline')?569:id.includes('BRIEF')?768:539]:[1366,768];const h=w*b/a;
 s.images.add({blob:fs.readFileSync((id.startsWith('lab/')?E:process.env.W15_ROOT+'/evidence/screens/')+id+'.png'),contentType:'image/png',alt:'합성 IT 업무 실측 화면 '+id,position:rect(x,y,w,h),crop:{left:l/iw,top:u/ih,right:1-(l+a)/iw,bottom:1-(u+b)/ih}})
}
function line(y,key,body,em=false){t(key,55,y,220,53,23,em?amber:sea,true);t(body,286,y,939,53,22,navy)}


const tests=load('release-30'), trials=load('final-agent30'), original=load('agent30'), recovery=load('final-agent30-recovery')
const score=(a,k)=>a.filter(row=>row[k].ok).length
const median=(a,k)=>{const z=a.map(r=>r[k].wallMs).sort((x,y)=>x-y);return (z[7]+z[8])/2}
if(tests.tests.reduce((n,c)=>n+c.cases.length,0)!==63 || score(trials,'agent')!==16 || score(trials,'ask')!==7 || recovery.recovered.elapsedMs!==8089 || !trials[4].agent.draft.includes('84건')) throw Error('verify results')
const mint='#79E4D1',light='#C3D5E5'
page('LLMOps 기말 프로젝트     /     개인 프로젝트     /     김경은',null,'OMNIS AI+ Studio 3.0     /     2026. 12. 15.     /     합성 사무 자료로 검증한 로컬 시연',true)
t('OMNIS AI+ Studio',54,120,1170,96,68,white,true)
t('사내 IT 담당자가 긴급한 일을 놓치지 않도록',55,233,1170,75,42,mint,true)
t('담당자가 바뀌면 요청 내용과 결재 대기열, 회의 일정을 따로 확인해야 합니다.\n한 번에 조회하되, 사람이 원문을 확인한 뒤에만 우선순위를 바꾸도록 설계했습니다.',56,345,1172,104,26,white)
t('성공 기준',56,504,185,48,23,mint,true)
t('긴급 누락이 늘지 않고, 근거를 다시 열 수 있으며, 모델이 멈춰도 조회 결과가 남아야 합니다.',56,553,1175,57,23,white,true)

page('처리 건 검토     /     기존 웹판에 추가한 1차 실험','“연결이 이상해요”만으로는 긴급도를 정할 수 없습니다','W15-1215-01  ·  처리 건 #5의 입력을 #9에서 재현한 화면  ·  1차 검토판 기록  ·  합성 사례')
t('접수한 제목은 ‘회의실 인터넷 연결 문의’입니다. 어떤 좌석에서 어떤 작업을 할 수 없는지 빠져 있습니다.',55,132,1170,50,21,steel)
img('new-neutral',[294,141,1039,316],55,195,1168)
t('담당자는 제안을 보류하고, 실제로 영향을 받는 범위와 대체 수단을 확인했습니다.',55,575,1180,61,24,sea,true)

page('사람의 결정     /     처리 건 #5와 완료 결재 #10','보완 답변을 확인한 담당자가 우선순위를 바꿨습니다','1차 검토판의 실제 처리 이력  ·  분석 1d8aea58과 da34f1e0  ·  담당자와 결재자 역할을 분리한 자동화 시험')
t('“모든 좌석 사용 불가, 회의 진행 불가”',55,149,1170,76,36,sea,true)
t('두 번째 분석에서 긴급을 제안했고, 담당자가 채택한 뒤 인계 내용을 두 차례 기록했습니다.',56,222,1172,51,23,steel)
img('approvals',[323,490,545,226],56,309,631)
t('담당자가 남긴 결정',733,310,484,46,25,sea,true)
t('확인 필요 → 보류 → 긴급 제안 채택\n우선순위가 일반에서 긴급으로 바뀌었습니다.',733,359,492,91,21,navy)
t('별도 결재자의 확인',733,465,484,46,25,sea,true)
t('첫 요청은 확인 누락으로 반려됐습니다.\n보완 후 두 번째 요청을 승인하고\n사후 확인을 한 번 기록했습니다.',733,510,491,116,21,navy)

page('구현     /     Studio 3.0','서버가 수치를 계산하고 모델이 확인할 근거를 고릅니다','공통 WAR e444201e451d  ·  Windows x64, Java 17, MySQL 8, Ollama, qwen2.5:3b  ·  온도 0, 시드 42')
table(55,154,[212,455,504],[
['처리 순서','처리 내용','권한과 기록의 경계'],
['1  질문','React에서 질문과 조회 유형을 입력합니다.','같은 세션에서 15분 동안 조회 조건만 이어갑니다.'],
['2  조회','Spring이 허용된 메뉴와 기간을 선택합니다.','현재 사용자의 열람 권한으로 다시 조회합니다.'],
['3  근거','MySQL 집계와 문서의 일치 행을 모읍니다.','모델은 후보 번호만 골라 반환합니다.'],
['4  검증','서버가 번호와 조회 결과를 다시 검사합니다.','내용이 바뀌면 중단하고 재조회를 안내합니다.'],
['5  검토','사용자가 근거를 열어 답변을 수정합니다.','처리 건 반영과 결재에는 별도 조작이 필요합니다.']
],60,19,[3])
t('외부 API의 전송 범위',55,541,360,48,24,sea,true)
t('통합 분석에서는 예시 본문과 집계값을 미리 보여 줍니다. 동의는 120초 안에 한 번만 유효합니다.',55,590,1176,51,22,navy)

page('통합 업무 분석     /     B1','긴급 업무 2건과 결재 대기 2건, 회의 중복 30분을 찾았습니다','Studio 3.0  ·  합성 부서의 실제 조회 화면  ·  달력 제목에 입력된 시작·종료 시각을 사용했습니다.')
t('“오늘 긴급 업무와 결재 대기, 회의가 겹치는 시간을 정리해 줘.”',55,132,1180,55,26,steel)
img('lab/lab-BRIEF-result',[0,92,658,390],55,191,682)
img('lab/lab-BRIEF-result',[672,94,410,337],762,191,453)
t('10시~11시 회의와 10시 30분~11시 30분 회의가 겹칩니다. 번호를 누르면 해당 자료를 열 수 있습니다.',55,597,1171,52,21,sea,true)

page('문서 본문 검색     /     D1','프린터 출력 84건의 근거는 문서 3행에 있습니다','Studio 3.0  ·  사내 IT 프린터 이용 현황.txt  ·  ‘지난주’는 문서 작성 시점 기준입니다.')
t('“지난주 프린터 출력 작업은 총 몇 건인가요?”',55,143,1165,60,28,steel)
img('lab/lab-DOCUMENT-result',[0,94,1082,208],55,222,1167)
t('공용 사무실 52건 + 자료실 32건 = 전체 84건',55,462,1170,57,29,sea,true)
t('기존 질의응답은 한 가지 메뉴를 다시 지정하라고 안내했습니다. 새 도우미는 열람 가능한 문서에서\n일치하는 행을 그대로 인용합니다. 로컬에서는 사용자가 지정한 사무용 TXT도 검색할 수 있습니다.',55,533,1172,94,22,navy)

page('프롬프트 비교     /     W15 1차 검토판','한 건을 더 맞힌 후보 C가 긴급한 요청 4건을 놓쳤습니다','H와 J는 별도 합성 표본입니다. 각 36건은 긴급·일반·모호 각 12건입니다.  ·  엔진 지연은 밀리초 단위입니다.')
t('모델과 서버 검증은 고정하고 판단 지시 한 부분만 바꿨습니다. B는 현재 영향을, C는 복구와 대체 수단을 강조했습니다.',55,132,1174,63,20,steel)
table(55,208,[196,149,162,165,177,321],[
['세트와 조건','판정 일치','긴급 누락','일반 오경보','설명 근거 충분','응답 지연 p50 / p95'],
['H  기준 A','22 / 36','0 / 12','0 / 12','12 / 36','971 / 1,506 ms'],
['H  후보 B','19 / 36','5 / 12','0 / 12','13 / 36','934 / 1,425 ms'],
['J  기준 A','23 / 36','0 / 12','3 / 12','12 / 36','1,007 / 1,409 ms'],
['J  후보 C','24 / 36','4 / 12','0 / 12','16 / 36','975 / 1,385 ms']
],53,20,[4])
t('H01에서 B는 복구된 문제를 보류했습니다. H02에서는 계약 가능 여부가 엇갈려 B의 보류가 맞았습니다.',55,490,1173,57,20,navy)
t('J03에서 전사 메일이 멈췄을 때 A는 긴급을 제안했고 C는 판단을 보류했습니다.',55,555,1176,74,23,amber,true)

page('기능 비교     /     Studio 3.0','같은 16문항에서 자동 검사 통과가 7건에서 16건으로 늘었습니다','기존 ASK와 통합 분석의 전체 기능 비교  ·  순서 교대, 예열 후 문항당 1회  ·  최종 재검은 같은 문항을 재사용했습니다.')
t('검사 기준은 기대 문구와 출처 경로의 일치입니다. 지원하지 않는 질문은 모델을 호출하지 않고 근거 없이 멈춰야 합니다.',55,133,1177,66,20,steel)
table(55,210,[371,150,161,488],[
['문항 유형','기존 ASK','통합 분석','어떤 결과를 확인했나'],
['업무와 회의  B1~B4','3 / 4','4 / 4','긴급·결재·중복 시간을 함께 찾았는가'],
['문서와 통합 검색  D1~D5, S1','0 / 6','6 / 6','본문 구절과 해당 메뉴 경로가 있는가'],
['업무량 추이  T1, T2','0 / 2','2 / 2','비교 기록 부족 시 전망을 보류했는가'],
['범위 밖 질문  X1~X4','4 / 4','4 / 4','식단·민감 정보·근거 없는 수치 등을 보류했는가'],
['전체','7 / 16','16 / 16','로컬 모델은 새 도우미에서 12번 응답했습니다.']
],53,19,[5])
t('응답 중앙값은 1차 '+median(original,'ask')+' → '+median(original,'agent')+' ms, 재검 '+median(trials,'ask')+' → '+median(trials,'agent')+' ms였습니다. 기존 기능은 대다수 질문을 즉시 보류했습니다.',55,549,1170,86,21,sea,true)

page('오답 검토     /     D2','정답을 인용해도 먼저 읽을 자료를 잘못 고를 수 있습니다','최종 재검 D2  ·  문서 4행은 직접 답변, 5행은 추후 계획입니다.  ·  단계별 기록과 원문을 대조했습니다.')
t('“프린터 대기 시간은?”',55,149,1170,67,33,navy,true)
table(55,234,[190,411,568],[
['단계','조회 결과','사람이 확인한 내용'],
['1차 측정','업무·문서·자산·담당자 4개 조회','본문에 답은 있었지만 먼저 업무를 추천했습니다.'],
['조회 수정','문서 1개 메뉴만 조회하도록 변경','관련 없는 메뉴를 제외했습니다. 요청은 606 → 269 ms였습니다.'],
['재검 결과','4행에 대기 시간을 기록하지 않았다고 명시','모델은 다음 주 조사 계획이 적힌 5행을 추천했습니다.']
],68,19,[3])
t('담당자는 “기록이 없어 대기 시간은 알 수 없다”고 답해야 합니다.',55,530,1168,52,25,amber,true)
t('이전 분류 시험에서도 인용 문구 144건이 원문과 일치했지만, 설명을 뒷받침한 사례는 53건이었습니다.',55,589,1170,54,21,navy)

page('장애 주입     /     D1','로컬 모델을 꺼도 문서에서 확인한 84건은 남았습니다','Studio 3.0  ·  격리 Ollama만 중지하고 같은 질문을 재실행했습니다.  ·  아래 시간은 각 조건에서 한 번 측정한 서버 응답입니다.')
img('lab/offline-DOCUMENT-result',[0,9,1082,164],55,147,1167)
table(55,348,[198,210,220,542],[
['상태','실제 응답','서버 응답 시간','화면과 근거'],
['중지 전','Ollama','263 ms','원문 3행과 84건을 인용하고 근거를 추천했습니다.'],
['중지 중','LOCAL','42 ms','모델 추천 불가를 알리고 같은 인용과 수치를 유지했습니다.'],
['재시작 후','Ollama','8,089 ms','모델이 다시 근거를 추천했습니다.']
],57,19,[2])
t('재시작 직후에는 첫 응답이 늦었습니다. 8,089 ms는 서비스 전체의 복구 시간이 아닙니다.',55,596,1174,50,21,amber,true)

page('회귀 검증     /     배포 범위','열람 권한과 문서 상태를 다시 확인합니다','최종 백엔드 9개 시험군 63건 통과  ·  실제 외부 API의 정답률·비용과 Mac 하드웨어 성능은 평가하지 않았습니다.')
table(55,165,[270,401,499],[
['시험 조건','기대 동작','측정 결과'],
['후속 질문','다른 계정·다른 세션에서 이어가기 차단','두 요청 모두 HTTP 409, 미로그인 403'],
['로컬 문서','새 TXT 등록 후 휴지통 이동과 복원','18석 인용 → 검색 제외 → 18석 재인용'],
['외부 전송','로컬 지정 본문과 변경된 요청 차단','개인 문서 미리보기 400, 모의 3사 재사용 차단'],
['두 담당자의 동시 수정','같은 처리 건은 한 번만 반영','1차 검토판에서 204와 409, 수정 이력 1건'],
['업데이트 중 잠금','설치 실패 시 기존 파일 회복','별도 복사본에서 복구 후 재설치 성공']
],64,19,[2])
t('재현 방법',55,568,159,54,23,sea,true)
t('체험 시작 → AI 질의응답 → 통합 업무 분석 → ‘지난주 출력 건수’ → 분석하기 → 근거 [1] 열기',221,559,996,71,21,navy)

page('운영 판단     /     개인 프로젝트     /     김경은','조회와 초안을 채택하고, 긴급도 자동 변경은 보류합니다','LLMOps 기말 프로젝트     /     OMNIS AI+ Studio 3.0     /     2026. 12. 15.',true)
function endLine(y,key,value){t(key,55,y,245,52,24,mint,true);t(value,300,y,917,85,23,white)}
endLine(160,'지금 허용할 범위','합성 사무 자료의 조회, 근거 열기, 인계 초안입니다.\n담당자가 출처를 확인하고 별도 승인 절차를 거칩니다.')
endLine(281,'보류하는 이유','긴급 누락이 늘었고, 직접 답변을 담은 행과 모델의 추천이 달랐습니다.\n업무량은 유입 8건, 접수 2건이지만 직전 이력이 부족해 전망을 보류했습니다.')
endLine(405,'다음 검증','두 평가자가 새 질문의 정답과 근거를 따로 판정합니다.\n담당자의 수동 처리와 보조 처리를 비교해 누락과 완료 시간을 측정합니다.')
t('기존 팀이 만든 웹 업무 시스템을 바탕으로 개인 과제에서 검토·인계와 통합 분석을 확장했습니다.\nAI 도구가 코드 작성, 합성 사례 설계, 평가와 자료 제작을 보조했습니다. 실제 사용자의 시간 절감은 확인하지 않았습니다.',55,559,1170,82,19,light)

const notes=[["0:00–0:25","어떤 실수를 줄일 것인가","안녕하세요. 개인 프로젝트 OMNIS AI 플러스 스튜디오를 발표할 김경은입니다. 아침에 사내 IT 업무를 인계받았다고 가정해 보겠습니다. 긴급한 건을 놓치지 않고, 판단에 쓴 원문을 다시 열 수 있어야 합니다. 모델이 멈춰도 확인한 사실을 잃지 않는 것까지 성공 조건으로 정했습니다."],["0:25–0:45","접수 내용만으로 판단할 수 없는 경우","실제 실험에서 사용한 합성 접수입니다. 회의실 인터넷 연결 문의에 ‘연결이 이상해요’라고만 적혀 있습니다. 한 자리의 문제인지 회의 전체가 중단된 상황인지 알 수 없습니다. 화면에서 담당자는 결정을 보류하고 영향 범위와 대체 방법을 확인할 수 있습니다."],["0:45–1:10","누가 바꿨는지 이력으로 남긴다","같은 처리 건에 모든 좌석을 쓸 수 없어 회의를 진행하지 못한다는 내용을 보완했습니다. 새 제안을 담당자가 채택해야 긴급으로 바뀝니다. 인계 내역과 최종 승인도 따로 남습니다. 화면에는 첫 요청을 반려하고 보완된 두 번째 요청을 승인한 실제 시험 이력이 보입니다."],["1:10–1:35","권한을 확인하는 순서","통합 분석은 질문에 맞는 메뉴를 고른 뒤 현재 계정으로 다시 조회합니다. 숫자는 서버에서 계산합니다. 모델은 먼저 볼 자료 번호를 고르고, 서버는 그 번호가 실제 후보에 있는지 확인합니다. 전송 직전에 사용자가 확인했던 자료가 달라지면 외부 요청은 진행하지 않습니다."],["1:35–2:00","세 메뉴의 결과를 함께 보는 방법","오늘의 긴급 업무와 결재, 회의가 겹치는 시간을 한 번에 물었습니다. 긴급 업무와 결재 대기가 각각 두 건입니다. 열 시부터 열한 시까지인 회의와 열 시 반에 시작하는 회의가 삼십 분 겹칩니다. ‘그중 결재만’이라고 이어서 묻거나 번호를 눌러 원문으로 이동할 수 있습니다."],["2:00–2:25","문서 본문에 근거한 답변","다음은 지난주 프린터 출력 건수입니다. 문서 삼 행에는 공용 사무실 오십이 건, 자료실 삼십이 건, 전체 팔십사 건으로 적혀 있습니다. 원문에 나온 지난주는 문서 작성 시점을 기준으로 합니다. 직접 지정한 사무용 문서는 로컬에서만 검색합니다."],["2:25–2:55","점수가 올라도 채택하지 않은 이유","먼저 진행한 업무 분류 실험입니다. 판단 지시 한 부분만 바꿨습니다. 후보 비는 긴급한 사례를 다섯 건 놓쳤습니다. 새 표본의 후보 씨는 기준보다 한 건을 더 맞혔지만 긴급 요청 열두 건 중 네 건을 놓쳤습니다. 전사 메일이 멈췄는데도 판단을 미뤘습니다. 긴급 누락을 늘리지 않겠다는 조건을 충족하지 못했습니다."],["2:55–3:20","같은 질문에서 비교한 기능 범위","새 통합 분석에는 미리 정한 질문 열여섯 개를 사용했습니다. 기대 문구와 출처 경로, 답변을 보류할 조건을 검사했습니다. 기존 질의응답은 일곱 건, 새 기능은 열여섯 건을 통과했습니다. 기존 기능이 빠른 이유 중 하나는 지원하지 않는 질문에 바로 답변을 보류하기 때문입니다."],["3:20–3:45","자동 검사가 놓친 추천 오류","프린터를 얼마나 기다렸냐고 물었습니다. 문서에 대기 시간은 기록하지 않았다고 나와 있습니다. 처음에는 관계없는 업무도 추천해 조회 대상을 문서로 좁혔습니다. 그래도 모델은 다음 주 조사 계획을 먼저 보라고 했습니다. 근거가 포함됐는지와 그 근거가 질문에 직접 답하는지는 따로 평가해야 합니다."],["3:45–4:10","장애와 복구","격리한 로컬 모델을 실제로 중지했습니다. 화면의 주황색 안내처럼 추천은 중단됐지만 팔십사 건이라는 답과 원문은 남았습니다. 다시 시작하자 같은 질문에서 모델 추천이 돌아왔습니다. 재시작 후 응답에 약 팔 초가 걸렸습니다. 이 시간은 그 요청 한 번에 걸린 시간입니다."],["4:10–4:35","데이터 접근과 복구 검증","다른 계정과 새 세션에서 이전 질문을 잇는 요청을 거부했습니다. 새로 올린 문서에서는 열여덟 석을 인용했습니다. 휴지통으로 옮긴 동안에는 보이지 않았고, 복원한 뒤 다시 인용했습니다. 이 문서는 외부 전송 미리보기에서도 제외됐습니다. 외부 서비스는 모의 응답으로 확인했습니다."],["4:35–5:00","어디까지 쓸 것인가","결론입니다. 지금 허용할 범위는 합성 자료를 조회하고 인계 초안을 만드는 단계입니다. 긴급도 자동 변경은 보류합니다. 업무가 여덟 건 들어왔어도 직전 기간의 이력이 없어 전망도 보류했습니다. 다음은 별도 평가자 두 명이 새 문항을 검토하고, 담당자의 실제 처리 시간과 누락을 비교하는 일입니다. 감사합니다."]];
notes.forEach(([time,title,speech],i)=>deck.slides.getItem(i).speakerNotes.text = time+'   '+title+'\n'+speech);
fs.mkdirSync(stage+'/final',{recursive:true})
const draft=file+'-candidate.pptx';await (await PresentationFile.exportPptx(deck)).save(draft);
console.log('draft',draft)
const sk=process.env.PRES_SKILL;
const {finalizePresentation}=await import(pathToFileURL(path.join(sk,'container_tools/artifact_tool_utils.mjs')).href)
const owners=[4,7,8,9,10,11]
await finalizePresentation({workspaceDir:stage,candidatePath:draft,finalPath:stage+'/final/'+k+'.pptx',pythonExecutable:process.env.RUNTIME_PY,integrityValidatorPath:path.join(sk,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(sk,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit',...owners.flatMap(i=>['--require-native-table-slide',String(i)])],requiredNativeTableOwnerSlides:owners,fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,receiptPath:file+'.validation.json'})
console.log('validated',file)
