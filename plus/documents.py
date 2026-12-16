"""Native Korean report and timed presentation notes for OMNIS AI+ Studio."""
from harness import *
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
folder=R.parent/'dist'
m=json.loads((E/'summary.json').read_text(encoding='utf8'))
rp=json.loads((E/'repeat.json').read_text(encoding='utf8'))
assert m['hybrid']['ALL']['passed']==12 and m['fallback']['ALL']['passed']==1 and rp['ask']['median']==262
navy='102842';sea='006D65';steel='435D76';amber='9A3D24';ink='182E43'
def sty(run,size=10.5,color=ink,bold=False):
    run.font.name='Malgun Gothic'
    run._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'맑은 고딕')
    run.font.size=Pt(size)
    run.font.bold=bold
    run.font.color.rgb=RGBColor.from_string(color)
    return run
def space(p,before=0,after=5,leading=1.27):
    if '보고서' in doc.core_properties.title:
        leading=max(1,leading*.83);before*=.8;after*=.78
    fmt=p.paragraph_format
    fmt.space_before=Pt(before);fmt.space_after=Pt(after);fmt.line_spacing=leading
    fmt.widow_control=False
    return p
def para(s,size=10.5,color=ink,bold=False,before=0,after=6,leading=1.27,style=None):
    p=space(doc.add_paragraph(style=style),before,after,leading)
    sty(p.add_run(s),size,color,bold)
    return p
def create(topic):
    global doc
    doc=Document();sec=doc.sections[0]
    sec.page_width=Cm(21);sec.page_height=Cm(29.7);sec.top_margin=Cm(2);sec.bottom_margin=Cm(1.85)
    sec.left_margin=sec.right_margin=Cm(2.05);sec.header_distance=Cm(.9);sec.footer_distance=Cm(.88)
    doc.core_properties.author='김경은';doc.core_properties.title='OMNIS AI+ Studio  |  '+topic
    norm=doc.styles['Normal'];norm.font.size=Pt(10.5);norm.font.name='Malgun Gothic'
    norm.element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'맑은 고딕')
    p=space(sec.header.paragraphs[0],0,0)
    sty(p.add_run('OMNIS    /    AI+ STUDIO                                      LLMOps     15주차     /     '+topic),8.5,sea,True)
    p=space(sec.footer.paragraphs[0],0,0)
    p.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    sty(p.add_run('아주대학교     김경은        /        2026. 12. 15        /        '),8.4,steel)
    fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');p._p.append(fld)
def page(n,section,title,lead):
    if n>1:doc.add_page_break()
    para('%02d     /     '%n+section,10,sea,True,0,5)
    para(title,20,navy,True,0,8,1.13,'Heading 1')
    para(lead,11.6,steel,False,0,12,1.3)
def head(t):para(t,13,sea,True,10,5,1.16,'Heading 2')
def cap(t):para(t,9,steel,False,4,5,1.17)
def caution(t):para(t,10.1,amber,True,7,6,1.24)
def grid(rows,widths,hi=(),size=9.55):
    tab=doc.add_table(rows=len(rows),cols=len(widths))
    tab.autofit=False
    for j,w in enumerate(widths):tab.columns[j].width=Cm(w)
    for i,row in enumerate(rows):
        for j,text in enumerate(row):
            c=tab.cell(i,j);c.width=Cm(widths[j]);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            bg=navy if i==0 else 'DDF2ED' if i in hi else 'EEF3F7' if i%2 else 'F8FAFB'
            sh=OxmlElement('w:shd');sh.set(qn('w:fill'),bg);c._tc.get_or_add_tcPr().append(sh)
            p=space(c.paragraphs[0],4.5,4.5,1.16)
            sty(p.add_run(str(text)),size,'FFFFFF' if not i else sea if i in hi else ink,not i or j==0 or i in hi)
    return tab
def link(label,url):
    p=space(doc.add_paragraph(),0,3,1.16)
    h=OxmlElement('w:hyperlink');h.set(qn('r:id'),p.part.relate_to(url,RT.HYPERLINK,is_external=True))
    r=sty(p.add_run(label),9.4,sea,True);r.underline=True;h.append(r._r);p._p.append(h)
def pic(path,width):
    p=space(doc.add_paragraph(),0,0,1);p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(E/path),width=Cm(width))
create('구현 및 평가 보고서')
page(1,'검증 결론','OMNIS AI+ Studio 구현 및 평가','개인 업무 도우미가 숫자를 정확히 답하고, 검토 가능한 초안을 만들며, 모델 장애 때도 자료를 유지할 수 있는지 확인했다.')
para('기본값은 로컬 모델로 유지한다. 수치의 정확도는 조회 범위와 계산 규칙에 달려 있었고, 모델은 참고 자료를 고르거나 제목과 문장 분류를 제안하는 데 쓰였다. 외부 모델은 실제 응답을 받기 전까지 성능 순위를 매기지 않는다.')
pic('app/home.png',13.75)
cap('그림 1. 설치본의 AI+ 화면. 로그인한 계정이 볼 수 있는 사무 자료만 조회하며 작성 초안은 사람이 검토한다.')
head('검증 범위와 판단')
grid([['구분','관찰한 결과','해석'],
['질의응답','회귀 28/28, 추가 10/10','정해진 사무 질문과 보류 조건에 한정'],
['문서 작성','수정 전 11/12, 수정 후 12/12','원문과 분류 규칙을 검사한 결과'],
['외부 API','3사 모의 검사, 실제 전송 0건','응답 품질, 과금, 계정 권한 미확인'],
['Windows','설치 파일 938개 해시 대조','동일 PC에서 확인한 독립 시연 환경']],[3.05,5.8,8.05],[1])
caution('모든 사례는 합성 데이터로 실행했다. 현업 채택률, 업무 시간 절감률, 실제 사용자의 신뢰도는 측정하지 않았다.')

page(2,'구현 구조','조회와 생성의 책임을 나누다','기존 Kotlin·Spring Boot·React·MySQL 최종판에 모델 선택, 전송 전 검토, 근거 질의응답, 활용도 평가를 추가했다.')
head('업무별 입력과 출력')
grid([['업무','앱에서 처리하는 부분','모델이 제안하는 부분'],
['근거 질의응답','질문 범위 확인, 권한별 조회, 수량과 시간 계산','자료 번호와 설명 한 개씩 선택'],
['업무·결재·일정·인원','업무 범위와 결재 순서 확인, 겹치는 시간 집계','먼저 확인할 자료와 점검 문구'],
['자산·문서·서비스·구성도','상태별 집계와 파일명 검색, 접근 범위 검사','자료 한 건과 검토 항목 선택'],
['요청서·회신','원문 보존, 미확정 문구와 수치 검사','제목 또는 문의 주제 생성'],
['회의록','원문 문장 보존, 일정과 명시적 결정 표현 대조','할 일·결정·확인 필요 분류']],[4.1,7.0,5.8],[1],9.15)
head('실제 질의의 처리 과정')
para('“오늘 회의 시간은 얼마나 겹치나요?”라는 질문에서는 계정의 당일 회의만 추린다. 합성 자료의 두 회의는 각각 10시부터 11시까지, 10시 30분부터 11시 30분까지다. 교집합은 30분이고 겹친 구간이 중복되면 한 번만 센다. 답변에서 양쪽 제목과 구간을 확인할 수 있다.')
para('시간은 일정 제목에서 읽는다. 시각을 알 수 없는 일정이 있으면 그 한계를 알린다. 회의실 예약의 변경이나 참석자 통지는 실행하지 않는다. 문서는 파일명만 검색하며 서비스 상태는 담당자가 입력한 기록이다.')
head('한 사용자의 결과가 다른 사용자에게 넘어가지 않도록 처리')
para('원본 서비스의 조회 권한을 따르고, 생성 중 자료가 바뀌면 다시 조회하도록 안내한다. 검색어 없는 일부 로컬 조회 초안은 계정·입력·조회 결과·모델을 기준으로 90초 동안 재사용한다. 외부 호출과 ASK에는 이 캐시를 적용하지 않는다.')
head('활용도 피드백')
para('결과별로 그대로 활용 가능, 수정 필요, 부적합 중 하나를 표시한다. 같은 실행 ID의 평가를 바꾸면 기존 값을 대체한다. 집계는 현재 세션에서 제공사와 모델별로 분리하며 최근 결과 최대 256건을 유지한다. 자동 조작한 평가 표시는 만족도 계산에서 제외했다.')
cap('구현 위치  /  ai/plus의 PlusController, PlusQuestions, PlusContextService, PlusWriter, PlusSession과 React components/plus')

page(3,'외부 API 및 데이터 관리','외부 전송을 사용자가 결정한다','기본 실행은 Ollama의 qwen2.5:3b다. 외부 제공사를 선택해도 전송 확인 절차가 끝날 때까지 원격 추론을 시작하지 않는다.')
grid([['대상','모델 ID 예시','호출 방식','검증 수준'],
['Ollama','qwen2.5:3b','로컬 채팅','실제 추론'],
['OpenAI','gpt-4.1-mini','Responses','모의 요청·응답'],
['Anthropic','claude-haiku-4-5','Messages','모의 요청·응답'],
['Google','gemini-3.1-flash-lite','generateContent','모의 요청·응답']],[3.05,5.0,4.7,4.15],[1])
cap('표의 외부 모델 ID는 모의 요청에 사용한 예시다. 모델 접근 권한, 실제 제공 여부, 응답 형식 호환성은 별도 검증 대상이다.')
head('사용 절차')
para('① 바탕화면에서 OMNIS AI+ Studio를 연다. AI+ 체험 시작을 선택하고 AI 질의응답 화면의 AI+ 탭에서 제공사와 모델 ID를 지정한다. 기존 질의응답 탭의 전역 설정은 바뀌지 않는다.')
para('② 외부 사용이 승인된 경우에만 해당 업체의 API 키를 앱에 직접 입력한다. 키는 로컬 서버의 현재 세션 메모리에 보관한다. 키 삭제, 로그아웃 또는 세션 종료 후에는 다시 등록해야 한다.')
para('③ 전송 내용 확인을 누른다. 질문에는 조회값과 정해진 분류가 들어간다. 작성 기능에는 원문이 포함될 수 있다. 미리보기는 사용자 메시지를 보여 주며 시스템 지시와 출력 형식 정의는 생략한다.')
para('④ 내용과 요금을 검토한 뒤 동의한 한 건만 전송한다. 전송 허가는 120초간 한 번 유효하다. 세션당 12회 제한은 비용 상한이 아니며 실패한 시도도 포함한다. 자동 재시도는 하지 않는다.')
caution('이번 시험에서는 모의 키를 등록해 미리보기까지만 확인했다. 실제 자료, 개인 정보, 비공개 문서, 인증 정보는 입력하지 않는다. 일부 마스킹만으로 모든 민감 정보가 사라지지는 않는다.')
head('모의 검증이 확인한 것')
para('세 업체의 요청 경로와 인증 헤더, 구조화된 출력 형식, 응답 추출을 검사했다. 거절·잘림·잘못된 형식·HTTP 오류·시간 초과를 처리하고, 다른 세션의 키 사용과 수정된 요청 재사용을 차단하는지 확인했다. 연결 제한은 5초, 응답 대기는 최대 35초로 설정했다.')
cap('검사 기록  /  summary.json의 CloudTransportTest와 PlusFlowTest, installed-preview.json, installed-accept.json')

page(4,'질의응답 비교','질문 표현과 근거 적합성을 함께 평가하다','같은 합성 자료와 동일한 계정으로 기존 로컬 채팅과 새 ASK를 비교했다. 기존 채팅은 규칙 조회와 문서 발췌를 사용했다. 이 비교는 두 기능 전체의 차이를 측정한다.')
head('문항별 판정')
grid([['질문 집합','기존 채팅','첫 ASK','수정한 ASK','검토 내용'],
['개발 16문항','1 / 16','16 / 16','16 / 16','지원하는 업무 유형별 집계'],
['변형 8문항','1 / 8','4 / 8','8 / 8','표현을 보완한 후 다시 실행'],
['보류 4문항','0 / 4','4 / 4','4 / 4','지원 밖 질문에서 답변을 보류'],
['추가 10문항','1 / 10','해당 없음','10 / 10','추가 표현 8개와 보류 2개']],[3.4,2.4,2.3,2.85,5.95],[4],9.3)
para('첫 실행에서 “아직 끝나지 않은”, “볼 수 있는”, “우리 부서 사무 자산”, “부서의 미완료”를 인식하지 못했다. 이 4개를 보완한 뒤 기존 28개는 회귀 검사로 사용했다. 이후 만든 10개도 같은 자료를 이용했으므로 독립 현장 평가로 해석할 수 없다.',before=8)
head('숫자와 답변 맥락을 구분한 사례')
para('전체 답변에서 예상 수치와 단위, 주제어를 대조했다. 기존 채팅의 “개수 2”가 단위와 다른 줄에 있어도 인정했다. 긴급 2건은 신청일 기준이 달라 범위가 완전히 같지 않지만 기존 방식에 유리하게 정답으로 처리했다. 회의 중복 질문에서 다른 문서의 30분이 우연히 포함된 답변은 제외했다. 이에 따라 기존 28건 중 자동 판정 3건을 맥락 판정 2건으로 조정했다.')
head('추가 10문항의 반복 측정')
grid([['조건','기준 충족','중앙값','95백분위','직렬 처리량'],
['기존 채팅 3회','3 / 30','76.5 ms','143 ms','7.37건/초'],
['ASK 3회','30 / 30','262 ms','489 ms','4.18건/초'],
['모델을 끈 ASK 1회','10 / 10','22 ms','77 ms','34.84건/초']],[4.6,3.0,3.0,3.0,3.3],[3])
cap('질문 순서는 고정하고 경로의 선후를 번갈아 실행했다. 중앙값과 오름차순 상위 95% 위치의 관측값을 사용했다. 직렬 처리량은 건수를 지연시간 합으로 나눈 값이다. 기존 경로에는 대화 생성이 포함되며 결과 재조회는 제외했다. 동시 처리 한계나 토큰 생성 속도를 뜻하지 않는다.')
caution('모델을 중단해도 같은 수치가 나왔다. 이 시험으로 모델이 숫자 정확도를 높였다고 결론 내릴 수 없다.')

page(5,'결과 활용 및 오류 분석','문서를 실제로 쓰기 전에 확인할 것','합성 업무 요청 4건, 회신 4건, 회의록 4건을 같은 조건으로 반복했다. 실행 성공과 문서의 내용 적합성을 따로 판정했다.')
grid([['종류','검사 조건','장애 대체','수정 전','수정 후'],
['업무 요청','제목에 주제 포함, 요청문과 기한 보존','0/4','4/4','4/4'],
['회신','주제·검토 문구 포함, 특정 완료 표현 배제','1/4','4/4','4/4'],
['회의록','원문 두 문장과 분류 순서가 모두 일치','0/4','3/4','4/4'],
['합계','조건을 만족한 결과 수','1/12','11/12','12/12']],[3.05,6.85,2.55,2.25,2.2],[4],9.2)
para('로컬 모델을 사용한 수정 후 작성의 서버 처리 시간 중앙값은 225.5 ms, 95백분위는 880 ms였다. 모델이 꺼진 상태의 대체 초안은 각각 9.5 ms와 16 ms였다. 대체 초안은 원문을 유지하므로 제목 생성과 문장별 분류를 요구하는 검사에는 불리하다.',before=8)
head('수정한 실패 사례')
para('“온라인 회의로 결정했습니다”를 모델이 할 일로 표시해 1건이 실패했다. 명시적인 결정과 확정 표현을 우선하고 “결정하지 않았습니다”, “확인 중입니다”는 확인 필요로 구분했다. 같은 문항의 재시험과 의도적으로 틀린 분류를 반환하는 단위 테스트를 모두 통과했다.')
head('업무에 적용하기 전 남는 판단')
grid([['실행 결과','직접 확인한 내용','사람이 확인할 사항'],
['프린터 안내문','요청서에 같은 초안 삽입, 목요일 기한 유지','담당자와 제출 대상'],
['노트북 대여 회신','확인 중인 상태를 유지하며 대여 가능 단정 방지','실제 대여 가능 여부와 회신 기한'],
['회의록과 일정','미정 장소 표시, 겹친 두 회의 제목 제시','예약 원본과 참석자 조정'],
['서비스 현황','16건 중 정상 10건과 기록된 상태 표시','실시간 가동 상태와 기록 시점']],[3.6,7.5,5.8],[],9.1)
para('브라우저에서 요청서 필드와 초안의 완전 일치, 원래 업무에서 회신으로 전달된 문맥, 피드백 변경 후 합계 1건 유지를 확인했다. 요청서를 실제 제출하거나 외부 메시지를 발송하지 않았다.',before=7)
cap('근거 파일  /  before-fix-hybrid-work.json, hybrid-work.json, fallback-work.json, installed-accept.json, installed-ai.json')

page(6,'운영 검증과 재현','장애 복구와 설치 무결성을 검증하다','원래 설치된 OMNIS와 AI+는 그대로 유지했다. Studio는 사용자별 프로그램 폴더와 별도 시연 데이터베이스를 사용한다.')
head('장애를 의도적으로 만든 실험')
grid([['상태','응답 경로','처리 시간','확인한 동작'],
['정상','Ollama','163 ms','회의실 관련 자료로 초안 생성'],
['모델 중단','로컬 규칙','10 ms','동일한 자료 유지, 대체 안내 제공'],
['재시작 첫 요청','Ollama','6,010 ms','모델 응답 재개']],[3.8,3.3,3.0,6.8],[3])
para('실험용 추론 프로세스만 중단했다. 처리 시간은 개별 요청의 값이다. 첫 복구 요청에는 모델 재적재 시간이 섞일 수 있으며 서비스 전체의 복구 목표 시간으로 해석하지 않는다. 다른 계정의 결재 자료와 잘못된 업무 ID도 확인했다.',before=7)
head('검사 범위')
para('선택한 백엔드 7개 테스트 묶음의 48건을 통과했다. 설치본에서 AI+ 12개 기능에 실제 Qwen 응답이 기록됐고, 별도의 화면·API 검사 12건을 통과했다. 390픽셀 화면의 구성도 질의도 확인했다. 패키지에 기록한 파일 938개의 해시와 설치본을 대조했다. 다른 PC에서의 설치는 검증하지 않았다.')
head('제출 자료를 확인하는 순서')
para('① 실행증거 ZIP의 qa-comparison.csv에서 질문과 정답, 기존 경로의 검토 근거, 새 답변과 실행 ID를 비교한다. summary.json에서 문항별 결과의 집계와 구현 파일 해시를 확인한다.')
para('② repeat.json에서 세 번의 지연 분포를 확인하고 no-inference.json에서 모델 중단 결과를 비교한다. recovery.json은 별도 장애 시험이다. 시연 영상은 속도 편집과 한국어 합성 음성을 사용했다.')
para('③ 실제 외부 평가에는 승인된 합성 자료, 제공사별 사용 권한과 예산이 필요하다. 같은 질문 순서를 교차하고 응답과 사용 토큰, 청구 비용, 오류율을 기록한다. 사용자의 익명 평가로 채택과 수정, 부적합을 구분한 후 모델을 선정한다.')
head('구현 시 참고한 공식 API 문서')
link('OpenAI   /   Structured model outputs','https://developers.openai.com/api/docs/guides/structured-outputs')
link('Anthropic   /   Structured outputs','https://platform.claude.com/docs/en/build-with-claude/structured-outputs')
link('Google   /   Gemini API generateContent','https://ai.google.dev/api/generate-content')
cap('2026년 12월 15일 작업 기준. 실제 모델의 성능, 토큰 비용, 조직 내 배포 적합성은 후속 검증 대상이다.')
doc.save(folder/'OMNIS_검증보고서.docx')

speech=[
'오늘 두 회의는 몇 분 겹칠까요? 업무 도우미가 숫자만 말하면 그 값을 믿기 어렵습니다. 저는 기존 옴니스 최종판에서, 답변을 받은 사용자가 원문을 바로 확인할 수 있게 만들었습니다. 실제 모델 시험은 이 컴퓨터의 로컬 환경에서 진행했습니다.',
'도우미는 세 가지 일을 합니다. 우선 질문에서 수치와 근거를 찾습니다. 둘째로 업무와 결재, 일정, 인원, 자산 등 여덟 가지 자료를 살펴봅니다. 마지막으로 요청서와 회신을 작성하고 회의록을 정리합니다. 기존 화면에서도 초안을 불러올 수 있습니다.',
'질문에 답할 때는 먼저 계정이 볼 수 있는 범위를 정합니다. 수치와 시간은 앱에서 계산하고 모델에는 자료 번호와 설명을 고르게 합니다. 그 번호가 실제 후보에 포함되는지, 조회 중에 원본이 바뀌지 않았는지 확인한 후 사용자에게 결과를 보여 줍니다.',
'첫 질문을 살펴보겠습니다. 한 회의는 열 시부터 열한 시까지, 다른 회의는 열 시 반부터 열한 시 반까지입니다. 두 회의가 겹치는 시간은 삼십 분입니다. 답변에서 양쪽 회의 제목을 볼 수 있습니다. 제목에서 읽은 시간이므로 실제 예약 변경 전에는 원본을 확인해야 합니다.',
'기본 모델은 올라마에서 구동하는 큐웬입니다. 추가한 외부 경로는 오픈 에이아이, 클로드, 제미나이입니다. 화면에서 제공사와 모델 이름을 바꿀 수 있습니다. 이번에는 세 업체의 모의 응답을 사용했습니다. 실시간 서비스와 계정별 모델 권한은 시험하지 않았습니다.',
'키는 현재 로그인 세션에서만 사용합니다. 미리보기에 나타나는 숫자와 분류를 먼저 살펴봅니다. 문서 작성 기능에는 입력한 글이 포함될 수 있어 주의가 필요합니다. 이번에는 실제 전송 버튼을 누르지 않았고, 전송 승인과 오류 처리는 모의 시험으로 검증했습니다.',
'회의록에서는 할 일과 결정, 확인할 사항을 분리합니다. 시험 중 이미 결정한 회의를 모델이 할 일로 표시했습니다. 그래서 명백한 결정 표현을 우선하도록 보완했습니다. 아직 결정하지 않았다는 부정 문장까지 결정으로 처리하지 않는지도 함께 검사했습니다.',
'업무 요청, 회신, 회의록을 네 건씩 만들었습니다. 첫 실행에서 열한 건을 통과했고 수정 후에는 열두 건 모두 필수 조건을 충족했습니다. 제목과 기한이 보존되더라도 대여가 가능한지, 누구에게 발송할지는 사람이 판단해야 합니다. 여기서 측정한 값은 형식과 내용 조건의 충족률입니다.',
'정답 판정도 검토했습니다. 기존 채팅에서는 숫자와 단위가 다른 줄에 있어도 맞는 답으로 인정했습니다. 반대로 회의가 겹친 시간을 물었는데 다른 자료에 삼십 분이 적혀 있어 자동 검사를 통과한 사례도 있었습니다. 이 사례는 근거가 맞지 않아 오답으로 처리했습니다.',
'추가 질문을 세 차례 실행했을 때 새 기능의 응답 시간 중앙값은 이백육십이 밀리초였습니다. 모델을 끈 상태에서도 열 문항 모두 같은 기준을 통과했습니다. 숫자의 정확성은 자료를 조회하는 방식에서 나왔습니다. 따라서 모델을 비교할 때는 근거 선택과 문서 작성의 품질도 살펴야 합니다.',
'처음에는 스물여덟 문항 가운데 네 가지 표현을 처리하지 못했습니다. 이를 보완하고 같은 문항을 다시 검사했습니다. 추가로 만든 질문 열 개에서도 기준을 충족했습니다. 같은 자료에서 표현을 바꾼 시험이므로 실제 사용자가 자유롭게 묻는 상황의 정답률로 볼 수는 없습니다.',
'끝으로 모델을 중단하고 같은 근거를 유지하는지 확인했습니다. 재시작 후 첫 모델 응답에는 약 육 초가 걸렸습니다. 이번 결과를 바탕으로 시연에는 로컬 모드를 권합니다. 실제 외부 모델을 선정하려면 같은 합성 자료로 비용과 응답 품질을 측정하고 사용자 평가를 받아야 합니다. 감사합니다.'
]
create('발표 및 시연 대본')
narr=json.loads((P/'plus/narration.json').read_text(encoding='utf8'))
talk=['연구 질문','한 화면에서 하는 일','권한과 근거','회의 30분 사례','모델 선택','전송 전 확인','회의록 오류 수정','작성 결과 해석','채점 오류 정정','모델 중단 비교','회귀와 추가 검사','결론과 다음 평가']
def tm(n):return '%02d:%02d'%(n//60,n%60)
for part in range(2):
    for start in (0,4,8):
        page(1+3*part+start//4,'영상 내레이션' if part else '슬라이드 발표',('시연 영상' if part else '발표자료')+'    /    '+tm(start*25)+' – '+tm((start+4)*25),
             '편집된 영상의 장면 순서와 Microsoft Heami 한국어 합성 음성에 맞춘 원고입니다.' if part else '슬라이드 한 장에 약 25초를 배정한 5분 발표용 원고입니다. 실제 낭독 시간은 달라질 수 있습니다.')
        for j in range(start,start+4):
            head(tm(j*25)+'    /    '+(narr[j][1] if part else f'{j+1:02d}   '+talk[j]))
            para(narr[j][2] if part else speech[j],11.4,ink,False,1,9,1.45)
        if part==0:cap('발표 메모    /    자료에 등장하는 사례는 합성 사무 자료입니다. 모든 외부 제공사는 모의 시험으로 한정했습니다.')
        else:cap('시연 메모    /    수치와 지연시간을 인용할 때는 실행 로그를 기준으로 합니다. 화면 녹화는 재생 속도를 조절했습니다.')
doc.save(folder/'OMNIS_발표대본.docx')
