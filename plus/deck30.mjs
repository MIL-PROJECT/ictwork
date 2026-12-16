import fs from 'node:fs'
import path from 'node:path'
import {pathToFileURL} from 'node:url'
const {Presentation,PresentationFile}=await import(process.env.ARTIFACT_PATH?pathToFileURL(process.env.ARTIFACT_PATH).href:'@oai/artifact-tool')
const root=process.cwd()
const ink='#10294A', muted='#425D75', teal='#006B61', mint='#72E8CA', white='#FFFFFF', gray='#F0F5F9',warn='#983C1E', font='Malgun Gothic'
const slides=[
[0,'개인 프로젝트',''],
[14,'사용자와 문제','정비를 요청한 사람은 누가 맡았는지 알 수 있을까요?'],
[35,'요청자','상태를 확인하고, 프린터 지연을 접수 부서에 알립니다'],
[62,'담당자와 요청자','접수 담당자와 접수 시각이 요청 이력에 남습니다'],
[90,'AI 업무지원','한 번의 질문으로 아침에 확인할 세 목록을 모았습니다'],
[113,'초안 작성','요청자가 초안의 기한을 고친 뒤 양식에 반영합니다'],
[125,'문서 질의','프린터 출력 84건을 문서 3행에서 확인했습니다'],
[144,'같은 문항으로 비교','통합 분석은 더 많이 답했고, 응답은 더 느렸습니다'],
[171,'자동 검사가 놓친 오류','대기 시간은 미기록인데, 추천은 조사 계획을 가리켰습니다'],
[190,'데이터가 부족할 때','업무량은 집계하고 다음 주 전망은 보류했습니다'],
[205,'모델이 멈출 때','추천이 멈춰도 문서와 합계는 남았습니다'],
[260,'폐쇄망 적용 구상','현재 시연과 내부망 도입 구상을 구분했습니다'],
[283,'결론','조회를 돕고 초안을 쓰되, 결정은 담당자에게 맡깁니다'],
[300,'부록 A','조회 기능을 어디에 쓸 수 있을까요?'],
[300,'부록 B','초안 작성과 후속 질문은 어디까지 도울까요?'],
[300,'부록 C','일치가 한 건 늘었지만 긴급 요청 네 건을 놓쳤습니다'],
[300,'부록 D','같은 질문으로 결과를 다시 확인하는 방법']]
const tm=s=>Math.floor(s/60)+':'+String(s%60).padStart(2,'0')
for(const edition of ['public']){
 const dir=path.join(root,'final',edition)
 const [raw,cues]=JSON.parse(fs.readFileSync(path.join(dir,'words.json')))
 const person='개인 프로젝트 · OMNIS'+' · 공개판'
 const deck=Presentation.create({slideSize:{width:1280,height:720}})
 let s,n=0,objects=[]
 const rect=(left,top,width,height)=>({left,top,width,height})
 function place(box,name){
  const {left:x,top:y,width:w,height:h}=box
  if(x<0||y<0||x+w>1280.1||y+h>720.1)throw Error('bounds '+n+' '+name)
  for(const o of objects)if(Math.min(x+w,o.left+o.width)-Math.max(x,o.left)>1&&Math.min(y+h,o.top+o.height)-Math.max(y,o.top)>1)throw Error('overlap '+n+' '+o.name+' '+name)
  objects.push({...box,name})
  return box
 }
 function t(str,x,y,w,h,size=24,col=ink,bold=false,alignment='left'){
  const b=s.shapes.add({name:str.slice(0,30),geometry:'textbox',position:place(rect(x,y,w,h),str.slice(0,18)),fill:'none',line:{fill:'none',width:0}})
  b.text=str;b.text.style={typeface:font,fontSize:size,bold,color:col,alignment,verticalAlignment:'middle',wrap:'square',autoFit:'none',insets:{left:0,right:0,top:0,bottom:0}}
 }
 function img(id,box,x,y,w){
  const [l,u,a,b]=box
  s.images.add({blob:fs.readFileSync('clips/'+id+'.png'),contentType:'image/png',alt:'OMNIS 합성 데이터 시연 화면 '+id,position:place(rect(x,y,w,w*b/a),id),crop:{left:l/1520,top:u/760,right:1-(l+a)/1520,bottom:1-(u+b)/760}})
 }
 function table(y,widths,rows,h=69,z=23,em=[]){
  const data=rows.map(row=>row.split('|')),r=data.length,d=widths.length
  if(!data.every(v=>v.length===d))throw Error('cols')
  const tb=s.tables.add({rows:r,columns:d,...place(rect(59,y,widths.reduce((a,b)=>a+b,0),r*h),'표'),columnWidths:widths,values:data})
  for(let i=0;i<r;i++){tb.rows[i].height=h
   for(let j=0;j<d;j++){
    const c=tb.getCell(i,j);c.fill=i===0?ink:em.includes(i)?'#DDF5EF':i%2?gray:'#FAFCFD'
    c.margins={left:14,right:9,top:4,bottom:4};c.anchor='center'
    c.text.style={typeface:font,fontSize:z,bold:i===0||j===0||em.includes(i),color:!i?white:em.includes(i)?teal:ink,alignment:'left',verticalAlignment:'middle',wrap:'square',autoFit:'none'}
   }
  }
 }
 function page(foot,extra='',dark=false){
  objects=[];const [start,label,head]=slides[n];n++
  const end=slides[n]?.[0]??300,key=start<300?tm(start)+'–'+tm(end):'보충 설명'
  s=deck.slides.add();s.background.fill=dark?ink:white
  t('OMNIS     /     '+label+'     /     '+key,59,29,1155,32,19,dark?mint:teal,true)
  if(head)t(head,56,76,1172,75,head.length>33?33:38,dark?white:ink,true)
  t(foot,59,654,1056,37,17,dark?'#D0DEEC':muted)
  t(String(n).padStart(2,'0')+'   /   17',1117,654,104,37,17,dark?mint:teal,true,'right')
  s.speakerNotes.text=person+'   ·   '+key+'\n'+cues.filter(c=>c[0]>=start&&c[0]<end).map(c=>c[2]).join(' ')+'\n'+extra
 }
 function line(y,a,b,col=teal){t(a,59,y,230,66,23,col,true);t(b,296,y,925,66,23,ink)}
 page('LLMOps  ·  15주차 기말 프로젝트     /     합성 데이터 시연 · AI 합성 내레이션','가상 사무실의 공용 프린터 지연 문의를 따라갑니다. 군의 도입 실적을 나타내지 않습니다.',true)
 t('OMNIS',54,145,1160,172,124,white,true)
 t('공군 정보통신 체계정비 통합관리체계',60,336,1154,70,41,white,true)
 t(person,61,500,1100,53,27,mint,true)
 page('웹 기반 통합관리 기능은 기존 팀 작업입니다. 개인 기여는 AI 업무지원 통합과 실험·검증입니다.','업무 완료가 아니라 접수와 상태 확인까지가 이번 시연 범위입니다.')
 t('누가 처리 중인지 다시 묻는 대신, 요청한 사람이 진행 단계를 직접 확인합니다.',59,174,1162,78,28,teal,true)
 img('sent',[287,117,1210,408],59,277,748)
 t('성공 기준',843,275,365,52,25,teal,true)
 t('같은 요청을 두 역할로 열고,\n담당자가 접수한 뒤\n요청자가 담당자와 시각을\n볼 수 있는지 확인합니다.',843,340,373,184,24)
 line(559,'가상 사무실','공용 프린터 출력이 늦어 대기열 상태와 이용 안내를 요청합니다.')
 page('업무요청 → 다른 부서에 요청 → 요청현황  ·  입력과 발송은 합성 계정으로 자동 조작했습니다.','같은 건을 요청현황에서 다시 엽니다. 접수 대기 상태와 담당자의 실제 접수를 구분합니다.')
 img('systems',[284,105,1218,323],59,188,1162)
 line(512,'요청 850012','처리 부서를 고르고 장소와 증상을 입력합니다. 발송 직후에는 접수 대기입니다.')
 line(579,'접수 조건','POST work/requests가 201을 반환하고, 요청 목록에 같은 제목이 나타났습니다.')
 page('시연은 접수까지만 진행했습니다. 결재함은 별도 문서로 확인했습니다.','결재함은 방금 건의 승인 결과가 아닙니다. 인원, 일정, 사무 자산과 문서를 각각 확인합니다.')
 img('historyDetail',[285,287,1212,300],59,155,1105)
 line(436,'담당자','접수대기에서 같은 문의를 접수했습니다. 처리 건 850008의 응답 코드는 204입니다.')
 line(509,'요청자','요청 850012를 다시 열자 현재 단계가 접수로 바뀌고 접수자와 시각이 표시됐습니다.')
 line(577,'관련 자료','일정, 인원, 장비, 문서함에서 날짜와 담당 부서, 관련 자산과 안내문을 확인합니다.')
 page('B1  ·  앞에서 등록한 요청이 통계에 섞이지 않도록 AI 실험은 별도로 초기화한 자료를 사용했습니다.','제목의 시간을 비교했으므로 실제 예약은 달력에서 확인합니다. 결재만 다시 물어 조건 입력을 줄입니다.')
 t('“오늘 긴급 업무와 결재 대기, 회의가 겹치는 시간을 정리해 줘.”',59,162,1160,67,29,teal,true)
 img('brief',[285,130,757,358],59,257,698)
 t('미완료 긴급 2건\n내 차례 결재 2건\n회의 제목상 30분 중복',787,254,429,170,28,ink,true)
 t('인용 번호로 원문을 열고,\n“그중 결재만”이라고 이어서 물으면\n같은 조건을 다시 적을 필요가 없습니다.',787,438,438,159,22,muted)
 page('WRITE  ·  초안은 양식에만 반영했습니다. 실제 발송과 결재는 사용자의 권한으로 처리합니다.','AI가 제목을 제안하고 본문에 원문을 유지합니다. 기한은 편집 후 금요일 오전으로 바뀌었고 새 요청은 발송하지 않았습니다.')
 img('insert',[294,205,1209,295],59,176,1162)
 line(480,'초안','인쇄실 공용 프린터 이용 안내문을 목요일까지 공유해 달라고 입력했습니다.')
 line(554,'사용자 수정','기한을 금요일 오전으로 바꾸고 요청 양식에 넣었습니다. 받는 부서와 기한을 확인합니다.')
 page('D1  ·  사내 IT 프린터 이용 현황.txt 3행  ·  지난주는 문서 작성 시점 기준입니다.','문서 검색 경로는 검색한 행을 그대로 인용합니다. 문서에 이미 기록된 합계와 항목별 수치를 대조했습니다.')
 t('“지난주 프린터 출력 작업은 총 몇 건인가요?”',59,174,1156,57,29,teal,true)
 img('documentSource',[1041,371,444,210],59,272,606)
 t('52건 + 32건 = 84건',702,262,514,103,39,ink,true)
 t('공용 사무실과 자료실 수를 더해\n원문의 합계를 확인했습니다.\n서버가 문서의 해당 행을 찾고\n모델이 먼저 볼 근거를 추천합니다.',702,384,505,194,24,muted)
 page('2026. 12. 16.  ·  예열 후 같은 합성 문항 16개를 두 경로에 교대로 입력했습니다. 각 경로 16회입니다.','기본 질의는 복합 질문에 다시 물으라고 안내합니다. 같은 평가 문항을 개발 과정에도 사용했습니다. 모델 간 우열이나 업무 절감률을 뜻하지 않습니다.')
 table(191,[337,336,489],['질의 경로|자동 검사 통과|요청 왕복 시간 중앙값','기본 질의|7 / 16|6 ms','통합 분석|16 / 16|219.5 ms'],80,26,[2])
 line(477,'판정 조건','기대 문구와 출처 경로를 대조합니다. 자료가 없으면 근거 없이 보류하는지 봅니다.')
 line(554,'해석 한계','여러 메뉴를 함께 조회하며 대기가 늘었습니다. 의미 정확도와 실제 절감 시간은 미측정입니다.',warn)
 page('D2  ·  사내 IT 프린터 이용 현황.txt 4~5행  /  자동 조건 통과와 추천 순위를 분리했습니다.','5행은 향후 조사에 관한 회의 안건입니다. 질문에 직접 답하는 문구는 4행입니다. 질문별로 첫 번째 추천이 직접 답하는지 평가해야 합니다.')
 table(183,[242,920],['문서 위치|“프린터 대기 시간은?”에 대한 근거','4행 · 직접 근거|대기 시간은 기록하지 않아 이용자가 얼마나 기다렸는지는 알 수 없습니다.','5행 · 모델 추천|회의 안건은 안내문 게시 위치와 다음 주 대기 시간 조사 방법입니다.'],85,22,[1])
 line(475,'자동 검사','미기록 문구와 문서 경로가 있어 통과했습니다.')
 line(553,'사람의 검토','모델이 추천한 5행을 먼저 읽으면 대기 시간의 기록 여부를 확인할 수 없습니다.',warn)
 page('추이 분석  ·  2026. 12. 10.~16. 중 조회 시각까지와 직전 7일을 비교했습니다.','유입과 접수는 서로 다른 사건입니다. 단순히 빼서 미처리 건수로 해석할 수 없습니다. 두 기간에 기록된 날짜 수와 표본 조건이 충족될 때만 전망합니다.')
 table(192,[270,303,256,333],['처리 시점|직전 7일|최근 7일|해석','유입|기록 없음|8건|변화량 보류','접수|기록 없음|2건|변화량 보류','완료|기록 없음|기록 없음|0건으로 단정 불가'],68,23)
 line(497,'전망 조건','두 기간 모두 절반 이상의 날짜에 기록이 있고 합계가 14건 이상일 때만 전망합니다.')
 line(569,'담당자 조치','근거 기간을 확인하고 더 긴 이력을 확보한 뒤 다시 비교합니다.')
 page('독립 장애 시험  ·  경로별 서버 elapsedMs 1회  ·  재시작 뒤 첫 응답 시간과 전체 장애 시간은 다릅니다.','촬영 화면과 별개로 전용 Ollama를 중지하고 같은 D1을 질의했습니다. 경고가 사라지고 모델 경로, 84건과 원문 3행이 돌아오는지 확인했습니다.')
 table(164,[289,262,277,334],['같은 문서 질문|정상|모델 중지|재시작 후 첫 질의','처리 경로|OLLAMA|LOCAL|OLLAMA','응답 시간|189 ms|34 ms|2,114 ms','합계 · 출처|84건 · 3행|84건 · 3행|84건 · 3행'],64,22,[2])
 img('warning',[288,416,1196,63],60,442,1160)
 line(545,'복귀 기준','질문을 다시 보내 추천과 원문을 대조합니다. 불일치하면 추천을 보류합니다.')
 page('외부 전송 미리보기 · 모의 응답 검증  /  실제 외부 모델 호출 0건','로컬은 구동 위치입니다. 현재 모델을 독자 파운데이션 모델로 소개하지 않습니다. 전송과 비용 동의 전 취소했고 원격 품질은 측정하지 않았습니다.')
 table(179,[295,867],['구분|운영 방식과 확인한 범위','프로젝트 시연|Ollama에서 qwen2.5:3b를 로컬로 구동했습니다.','외부 API 선택|사용자가 전송할 내용을 확인합니다. 시연은 동의 전에 취소했습니다.','폐쇄망 적용 구상|보안 검토를 거친 독자 파운데이션 모델을 내부망에서 구동하는 방안입니다.'],78,22,[1])
 line(534,'남은 조건','반출 정책, 열람 범위와 모델 적합성을 검토해야 합니다. 군망에서 운용한 실적은 없습니다.')
 page('재현 안내  materials/final/README.md     ·     실험 원본  materials/final/evidence/','합성 사무 자료에 한해 조회와 초안을 채택합니다. 다음에는 미사용 질문으로 추천의 직접성과 원문 확인 시간을 측정합니다.',true)
 for(const [i,a,b] of [[0,'요청자','접수 이력에서 담당자와 현재 단계를 확인합니다.'],[1,'담당자','원문 조회와 초안은 활용하고, 자동 결정은 보류합니다.'],[2,'다음 시험','새 질문으로 근거 추천 오류와 확인 시간을 함께 잽니다.']]){
  t(a,62,213+125*i,225,83,29,mint,true);t(b,292,213+125*i,908,83,29,white,true)
 }
 page('구현 대조  src/frontend/src/components/plus/plusModes.ts  ·  조회 8개 모드','목록은 권한이 있는 합성 사무 자료 기준입니다. 구성도는 파일 내용 대신 버전과 수정 정보를 봅니다.')
 table(158,[303,409,450],['기능|줄이는 일|사용자가 대조할 항목','오늘의 업무 브리핑|여러 업무 목록을 여는 일|기한과 우선순위','결재 검토 체크리스트|첨부와 결재선을 따로 적는 일|원본과 수신 범위','일정 충돌·준비|중복 시간대를 찾는 일|제목과 실제 예약 시간','조직·인력 찾기|담당 부서를 검색하는 일|담당 범위와 현행 소속','사무 IT 자산 현황|점검 대상 목록을 추리는 일|장비 상태와 등록 시점','문서 찾기·정리|관련 지침을 다시 찾는 일|문서 버전과 해당 행','사무 서비스 현황|여러 상태를 취합하는 일|수기 가동률과 기준일','구성도 목록 요약|수정 기록을 비교하는 일|버전과 실제 최신 여부'],52,21)
 page('업무 초안은 등록 전 직접 고칩니다. 세션의 활용 평가와 업무 기록 저장은 별개입니다.','ASK와 세 가지 글쓰기 모드, 통합 분석의 후속 질문과 수정 기능입니다. 외부 호출 전에는 전송 내용을 다시 확인합니다.')
 table(172,[279,445,438],['기능|예시와 편익|사람이 할 일','근거 질의응답|특정 일정이나 업무를 바로 조회|문서와 원문 번호 대조','업무 요청 초안|프린터 문의를 요청 양식에 반영|기한 수정과 직접 제출','회의록 → 할 일|메모에서 담당과 할 일을 추출|확정된 약속과 제안 구분','민원·요청 회신|같은 문의에 답할 문장 초안 작성|기한과 표현을 검토한 뒤 회신','통합 검색·후속 질문|앞의 조건을 유지해 결재만 다시 조회|새 질문의 범위와 출처 확인','수정·저장|생성 문안을 편집해 중복 입력 축소|저장 위치와 등록 여부 확인'],63,21)
 page('12월 15일 보관 실험 재검산  ·  confirm-paired.jsonl  ·  기능 비교 16문항과 별도입니다.','가설은 보류 지시를 조정하면 판단 일치가 높아진다는 것입니다. 긴급 누락을 늘리지 않는 조건에서 후보가 탈락했습니다.')
 table(182,[360,357,445],['판단 지시|판정 일치|긴급 12건 중 누락','A · 기준|23 / 36|0 / 12','C · 후보|24 / 36|4 / 12'],81,25,[1])
 line(480,'고정한 요소','합성 입력 36건, 모델, 빌드, 정책, 스키마와 정답을 고정하고 판단 지시만 바꿨습니다.')
 line(554,'채택 보류','일치 수가 늘어도 긴급 누락을 늘리지 않는 조건을 지키지 못했습니다.',warn)
 page('소스  MIL-PROJECT/ictwork  ·  태그 omnis-v3.0.1  ·  합성 사무 자료 전용','보관 수치는 audit.py에서 오프라인으로 검산하고 실제 모델 재실행은 별도 격리 시험 안내를 따릅니다.')
 table(177,[249,913],['단계|재현 절차','로그인|시연 시작을 선택하고 AI 질의응답의 통합 업무 분석을 엽니다.','대표 입력|지난주 프린터 출력 작업은 총 몇 건인가요?','대조|인용 번호를 열어 문서 3행의 52건, 32건과 총 84건을 확인합니다.','오류 재현|프린터 대기 시간을 묻고 추천 행과 직접 근거인 4행을 비교합니다.','기록 검산|저장소 루트에서 python materials/final/audit.py를 실행합니다.'],73,22)
 const name=path.join(dir,'work','OMNIS_기말프로젝트_발표자료.pptx')
 await (await PresentationFile.exportPptx(deck)).save(name)
 console.log(edition,n,fs.statSync(name).size)
}
