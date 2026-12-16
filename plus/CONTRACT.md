# OMNIS 과거 개발 기록 · 2026-12-15
최종 구현은 아래 최초 분담 계약 9개에 OPS와 DIAGRAM을 더한 11개다. PlusCatalog가 사무 서비스 통계와 사무 구성도 저장 이력을 담당한다. 두 기능은 검색어를 생략해도 된다. 조회 8종은 서버가 권한을 확인하고, 로컬 모델이 자료와 점검 문구를 선택한다. 회의록은 문장 분류와 원문 재조합, 요청서와 회신은 주제 생성과 원문 또는 문안 조합을 사용한다. 응답의 provider와 warning에 실제 처리 방식과 대체 여부를 표시한다.

## 최초 작업 분담
기존 W15 변경을 보존하고 공유 작업트리에서 병렬 분담. 원본 설치본/사용자 DB 접근 금지. 합성 일반 사무 행정과 IT 자료만. 무기·실제 군사 운용·장비 수리·전술 조언·군 관련 분석 금지. 계정·비밀 정보 외부전송, 유료 API, 외부 서비스 연결, 배포, 커밋, 워커 추가 금지. 소스 코드 및 패키지에 속한 합성 시드만 읽기. 에이전트별 지정 경로만 수정. root가 Gradle, 빌드, DB, 브라우저, 패키징·설치를 모두 담당. 워커는 코드 작성과 경량 정적 검증 후 완료 회신. 10분 이내 목표.
## 공통 계약
Spring Kotlin kr.ictwork.ai.plus. root가 PlusController.kt와 아래 공용 타입 전담. UI는 Claude 전담. POST /api/ai/plus, JSON body {mode:string,text:string,focusId?:number|null}. 스프링 인증 세션, 기존 apiFetch 사용. GET /api/ai/plus/config -> {enabled:boolean,model:string}. 기능 없거나 404면 기존 화면 유지.
mode 9종: TODAY 오늘의 업무 브리핑, APPROVAL 결재 검토 체크리스트, SCHEDULE 일정 충돌·일정 준비, PEOPLE 조직·인력 찾기, ASSET 사무 IT 자산 현황, DOCS 문서 찾기·정리, WRITE 업무 요청 초안, MINUTES 회의록을 할 일로 변환, REPLY 민원·요청 회신 작성. 앞 6개는 선택 검색어 text(빈값 허용). 뒤 3개는 사용자 원문 text 필수. 2,000자 제한. TODAY에 focusId가 있으면 해당 처리 건만. 나머지는 focusId 무시. 승인·등록·변경 자동화 금지.
root가 PlusController.kt에서 제공할 Kotlin 타입. camelCase 결과 전체 사용.
data class PlusInput(val mode:String="",val text:String="",val focusId:Long?=null)
data class PlusFact(val label:String,val value:String)
data class PlusSource(val title:String,val detail:String,val href:String)
data class PlusContext(val heading:String,val facts:List<PlusFact>,val sources:List<PlusSource>,val actions:List<String>)
data class PlusResult(val mode:String,val heading:String,val facts:List<PlusFact>,val sources:List<PlusSource>,val actions:List<String>,val draft:String,val provider:String,val model:String,val elapsedMs:Long,val warning:String?,val runId:String)
provider OLLAMA 또는 LOCAL, 원문·통계·추천은 권한이 확인된 결정적 결과, draft만 로컬 모델 초안 또는 LOCAL 대체 초안.
## 작업자 인터페이스
Codex context 담당은 @Service class PlusContextService { fun collect(login:String,input:PlusInput):PlusContext } 앞 6개 모드 담당. 기존 조회 서비스 재사용·처리 건 ACL 강제, 원문 최대 6개, 짧은 사실과 다음 행동. 사용자 표시명 외 민감정보·원본식별자·비밀값 제외. 
Codex draft 담당은 @Service class PlusWriter { fun write(input:PlusInput, context:PlusContext):PlusDraft } 9개 모드 담당. 해당 워커가 data class PlusDraft(val draft:String,val provider:String,val model:String,val warning:String?) 선언. @Value 설정 ictwork.review.port (기본 12465), ictwork.review.model (기본 qwen2.5:3b). 127.0.0.1 만, 실제 ollama /api/chat, 25초 제한, system/data 분리, 구조화 출력 검증 및 실패 시 명확한 규칙 모드, 외부 전송 금지. 생성 초안에 없는 이름·사실·기한 창작 억제. 모드별 실제 쓸 수 있는 서로 다른 형식.
