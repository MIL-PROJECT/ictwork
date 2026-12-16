import {Presentation, PresentationFile} from '@oai/artifact-tool';
import fs from 'node:fs'; import path from 'node:path'; import {pathToFileURL} from 'node:url';
const root=process.env.OMNIS_AI_WORK, E=root+'/lab/evidence/',stage=process.cwd(),k=process.argv[2]||'v1',file=stage+'/'+k;
const deck=Presentation.create({slideSize:{width:1280,height:720}});
const load=x=>JSON.parse(fs.readFileSync(E+x+'.json','utf8')), m=load('summary'),r=load('repeat');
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
 const [l,u,a,b]=box,[iw,ih]=id.startsWith('app/')?[1470,940]:[1440,900];const h=w*b/a;
 s.images.add({blob:fs.readFileSync(E+id+'.png'),contentType:'image/png',alt:'합성 IT 업무 실측 화면 '+id,position:rect(x,y,w,h),crop:{left:l/iw,top:u/ih,right:1-(l+a)/iw,bottom:1-(u+b)/ih}})
}
function line(y,key,body,em=false){t(key,55,y,220,53,23,em?amber:sea,true);t(body,286,y,939,53,22,navy)}

if(m.hybrid.ALL.passed!==12 || r.ask.matches!==30 || r.ask.median!==262)throw Error('check data')
function item(y,a,b,w=575){
 t(a,55,y,w,40,25,sea,true)
 t(b,55,y+46,w,67,21,navy)
}
page('LLMOps     /     15주차 기말 프로젝트     /     2026. 12. 15','','아주대학교    /    김경은     ·     합성 사무 데이터로 진행한 개인 실험',true)
t('OMNIS AI+ Studio',52,119,1180,100,71,'#7CE9D1',true)
t('오늘 회의는 몇 분 겹칠까?',53,261,1180,85,56,white,true)
t('조회한 숫자와 모델이 고른 근거를 함께 보여 주는 업무 도우미',55,388,1170,75,31,'#DAE7F4')
t('로컬 모델 실측     /     외부 API 3종 모의 검증',55,541,1170,50,23,white,true)

page('사용 흐름','업무 화면에서 직접 묻고 초안을 작성합니다','설치본에서 촬영한 AI+ 첫 화면    /    가상 계정과 별도 데이터베이스를 사용했습니다.')
img('app/home',[283,48,1171,634],55,165,801)
t('12가지 업무',896,165,330,62,37,sea,true)
t('질문 1종',897,251,325,39,24,navy,true)
t('수치와 관련 자료 확인',897,297,328,46,21,steel)
t('조회 8종',897,367,325,39,24,navy,true)
t('업무, 결재, 일정, 인원,\n자산, 문서, 서비스, 구성도',897,412,325,70,21,steel)
t('작성 3종',897,511,325,39,24,navy,true)
t('요청서, 회의록, 회신',897,554,325,47,21,steel)

page('설계','앱이 수치를 계산하고 모델은 근거를 고릅니다','ASK 모드의 처리 단계    /    원문을 입력하는 작성 기능에는 별도의 검증 규칙을 적용합니다.')
table(55,154,[230,489,450],[
 ['단계','처리 내용','실패할 때의 동작'],
 ['1   질문 해석','지원하는 사무 질문과 검색어를 구분','범위 밖 질문은 예시와 함께 보류'],
 ['2   권한 확인','현재 계정이 읽을 수 있는 자료만 집계','조회 근거가 부족하면 생성 생략'],
 ['3   모델 선택','분류와 수치를 보고 자료 번호와 안내 선택','잘못된 선택은 로컬 규칙으로 보완'],
 ['4   결과 검증','자료 변경 여부를 다시 확인하고 원문 연결','외부 오류는 알림 후 중단']
],75,21,[2])
t('다른 모델을 골라도 질문의 정답이 되는 집계 기준은 같습니다.',55,566,1165,57,26,sea,true)

page('질의응답 시연','회의 두 건이 겹치는 시간은 30분입니다','합성 달력    /    시간 정보가 없는 일정은 실제 예약을 따로 확인해야 합니다.')
item(157,'첫 회의는 10시부터 11시까지','문서함 분류 회의와 프린터 이용 현황 회의가\n같은 날 등록돼 있습니다.')
item(309,'다음 회의는 10시 30분부터 11시 30분까지','두 제목에서 읽은 시간 중 공통 구간은\n10시 30분부터 11시까지입니다.')
item(461,'두 일정을 함께 확인','답변에 회의 두 건을 표시합니다. 시간을 변경하기\n전에는 원래 예약과 참석자를 확인합니다.')
img('lab/capture-time-end',[881,153,557,479],668,145,554)

page('모델 설정','로컬에서 시작하고 필요할 때 제공사를 바꿉니다','예시는 설정에 입력한 모델 ID입니다. 계정별 사용 가능 여부와 실시간 API 응답은 확인하지 않았습니다.')
table(55,166,[243,339,332,255],[
 ['제공사','모델 ID 예시','호출 방식','이번 검증'],
 ['Ollama','qwen2.5:3b','로컬 채팅','실제 추론'],
 ['OpenAI','gpt-4.1-mini','Responses','모의 응답'],
 ['Anthropic Claude','claude-haiku-4-5','Messages','모의 응답'],
 ['Google Gemini','gemini-3.1-flash-lite','generateContent','모의 응답']
],69,21,[1])
t('외부 모델 선택만으로는 전송되지 않습니다. 키 등록과 건별 확인이 필요합니다.',55,555,1170,68,25,sea,true)

page('전송 제어','외부로 보내기 전에 질문 데이터를 확인합니다','모의 키로 확인한 OpenAI 화면    /    이번 실행에서 실제 외부 추론 요청은 0건입니다.')
item(151,'키는 현재 로그인 세션에서만 사용','입력된 키는 로컬 서버 메모리에 보관합니다.\n사용 후 화면에서 삭제할 수 있습니다.',535)
item(300,'미리보기에서 자료와 수치 검토','질문에는 정해진 항목과 분류를 보냅니다.\n작성 기능은 입력한 원문이 포함될 수 있습니다.',535)
item(449,'유효 시간 120초, 한 번만 전송','로그인 세션당 최대 12회로 제한합니다.\n실패해도 자동으로 재시도하지 않습니다.',535)
img('lab/capture-preview',[889,445,545,454],641,147,573)

page('작성 시연','회의록에서 할 일과 확인할 사항을 구분합니다','담당자와 기한을 유지한 합성 회의록    /    자료를 등록하거나 발송하는 동작은 사용자가 결정합니다.')
item(155,'원문을 문장별로 보존','모델이 문장을 할 일, 결정, 확인 필요로 나눕니다.\n앱은 기한과 명확한 결정 표현을 대조합니다.',575)
item(310,'실패 사례를 회귀 테스트로 추가','“온라인 회의로 결정했습니다”를 모델이 할 일로\n분류했습니다. 결정 표현을 우선하도록 고쳤습니다.',575)
item(465,'부정 표현은 따로 확인','“장소는 아직 결정하지 않았습니다”는 확인할\n사항으로 남기는지 함께 검사했습니다.',575)
img('lab/capture-minutes-end',[887,143,548,497],678,144,538)

page('작성 결과 평가','작성 과제 12건에서 형식과 필수 정보를 검사했습니다','요청서 4건, 회신 4건, 회의록 4건    /    결과물의 실제 채택률이나 사람의 만족도는 측정하지 않았습니다.')
table(55,156,[206,459,174,170,160],[
 ['기능','검사 조건','장애 시 초안','수정 전','수정 후'],
 ['요청서','제목에 주제 포함, 본문과 기한 보존','0 / 4','4 / 4','4 / 4'],
 ['회신','주제와 확인 문구 포함, 완료 단정 없음','1 / 4','4 / 4','4 / 4'],
 ['회의록','두 문장의 원문과 분류 순서 일치','0 / 4','3 / 4','4 / 4'],
 ['합계','사전 정의한 조건을 충족한 문서','1 / 12','11 / 12','12 / 12']
],69,20,[4])
t('장애 시 초안은 원문 보존이 목적입니다. 생성된 제목을 요구하는 검사는 이 방식에 불리합니다.',55,535,1169,88,23,steel)

page('채점 근거','숫자가 같아도 다른 문서의 수치라면 오답입니다','전체 답변을 대조해 채점한 결과    /    문항별 기준과 실행 ID는 qa-comparison.csv에 기록했습니다.')
table(55,155,[225,452,492],[
 ['검토한 항목','기존 채팅','AI+ 근거 질의응답'],
 ['긴급 업무','별도 줄에 적힌 개수 2를 정답으로 인정','부서의 미완료 긴급 업무 2건을 표시'],
 ['회의 중복','다른 자료에 30분이 등장해 자동 검사를 통과','두 회의와 겹치는 구간을 명시'],
 ['범위 밖 질문','무관한 문서가 나와도 답변으로 표시','지원 범위를 안내하고 금액 추정 생략']
],87,20,[2])
t('기존 채팅은 28문항 중 자동 검사 3건에서 맥락 검토 후 2건으로 조정했습니다.',55,540,1170,74,24,sea,true)

page('반복 실험','모델을 꺼도 수치와 보류 판단이 유지됐습니다','추가 10문항을 순차 실행했습니다. 기존 채팅과 AI+는 세 번씩, 모델 중단 조건은 한 번 실행했습니다.')
table(55,150,[378,222,197,177,195],[
 ['처리 경로','기준 충족','중앙값','95백분위','초당 처리량¹'],
 ['기존 로컬 채팅','3 / 30','76.5 ms','143 ms','7.37건'],
 ['AI+ 조회와 모델 선택','30 / 30','262 ms','489 ms','4.18건'],
 ['AI+ 조회만 사용','10 / 10','22 ms','77 ms','34.84건']
],71,21,[3])
t('이 실험에서 수치 일치를 좌우한 것은 질문 해석과 자료 조회였습니다.',55,477,1170,60,26,sea,true)
t('¹ 총 건수를 응답 시간 합으로 나눈 값입니다. 동시 접속 환경의 최대 처리량은 측정하지 않았습니다.',55,554,1170,55,20,steel)

page('질문 비교','처음 놓친 표현 4개를 보완한 뒤 다시 검증했습니다','개발자가 만든 합성 질문입니다. 같은 자료에서 표현을 바꾼 추가 검사는 독립 사용자 평가와 구분합니다.')
table(55,148,[380,247,259,283],[
 ['질문 묶음','기존 로컬 채팅','AI+ 첫 실행','AI+ 수정 후'],
 ['개발용 16문항','1 / 16','16 / 16','16 / 16'],
 ['표현 변형 8문항','1 / 8','4 / 8','8 / 8'],
 ['보류 대상 4문항','0 / 4','4 / 4','4 / 4'],
 ['추가 10문항','1 / 10','수정 후 작성','10 / 10']
],65,22,[4])
t('기존 28문항은 수정 후 회귀 검사로 사용했습니다.',55,494,1170,52,26,sea,true)
t('추가 10문항의 첫 비교에서 중앙값은 기존 55 ms, AI+ 207.5 ms였습니다.',55,551,1170,56,23,steel)

page('장애 복구와 적용 범위','모델이 멈춰도 조회 근거를 유지했습니다','최종 빌드의 백엔드 테스트 48건과 설치본의 화면·API 검사 12건이 통과했습니다.')
table(55,153,[236,305,208,420],[
 ['시험 단계','응답 방식','처리 시간','확인 내용'],
 ['정상','Ollama','163 ms','회의실 관련 자료로 초안 생성'],
 ['모델 중단','로컬 규칙','10 ms','같은 자료 유지, 대체 안내 표시'],
 ['재시작 후','Ollama','6,010 ms','모델 응답 복구']
],73,21,[3])
t('합성 업무를 검토할 때는 로컬 모드로 시작합니다.',55,488,1170,55,29,sea,true)
t('실제 외부 모델의 품질과 비용, 현업 사용자의 채택률은 아직 검증하지 않았습니다.',55,555,1170,59,23,steel)
fs.mkdirSync(stage+'/final',{recursive:true})
const draft=file+'-candidate.pptx';await (await PresentationFile.exportPptx(deck)).save(draft);
console.log('draft',draft)
const sk=process.env.PRES_SKILL;
const {finalizePresentation}=await import(pathToFileURL(path.join(sk,'container_tools/artifact_tool_utils.mjs')).href)
const owners=[3,5,8,9,10,11,12]
await finalizePresentation({workspaceDir:stage,candidatePath:draft,finalPath:stage+'/final/'+k+'.pptx',pythonExecutable:process.env.RUNTIME_PY,integrityValidatorPath:path.join(sk,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(sk,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit',...owners.flatMap(i=>['--require-native-table-slide',String(i)])],requiredNativeTableOwnerSlides:owners,fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,receiptPath:file+'.validation.json'})
console.log('validated',file)
