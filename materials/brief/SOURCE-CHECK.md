# OMNIS 기말 과제 근거 대조표

2026년 12월 14일 KST 기준 · 실행 프롬프트를 위한 사전 조사 · 개인 작업용

## 먼저 확인할 세 가지

1. **기준 코드**는 [개인 저장소의 1.1.12 커밋](https://github.com/alex50027319/military_project/tree/f62091e436c2027446c370fc6af114b414be76e0)으로 권장한다. 10주차 승인·반려·종결 흐름과 소스 대조표가 일치한다. 로컬 `military_project` 폴더는 해당 작업 루트의 형제 경로에서 발견되지 않았다.
2. **대표 질문**은 “현재 전체 사용이 불가능하다는 말과 과거에 중단됐지만 복구됐다는 말을 구분하는가?”다. 아래 개발 입력에서 원래 규칙의 오류 가능성을 확인했다. 보완 질문과 사람의 결정이 업무 인계까지 정확히 남는지도 측정할 수 있다.
3. **제출 전략**은 실행 결과와 실패 복구를 읽을 수 있는 발표 PDF 1건이다. 이 선택은 프로젝트 제안이다. 과제에서 허용한 세 형식의 배점은 같다. 현재 조사에는 사용자 연구, 실제 모델 추론, 앱 실행, 배포나 제출이 포함되지 않았다.

## 강의 지침

공식 GitHub `main`의 파일 식별자와 로컬 `school/LLMOps/llmops`의 `git hash-object --path` 결과를 대조했다. HTML과 PDF는 GitHub Pages 직접 열람이 제한돼 동일한 저장소 원본과 일치하는 사본을 읽었다. 로컬 강의 저장소의 당시 HEAD는 `f8aa19b`다.

| 자료 | 확인 범위 | Git blob SHA 앞 12자리 |
|---|---|---|
| [HTML 강의안](https://smilesjcha.github.io/llmops-16week/week15/lecture/#slide-45) | 45쪽 기준 및 포함된 발표자 메모 | `9f32e8160805` |
| [학생용 PDF](https://smilesjcha.github.io/llmops-16week/output/pdf/15_week15_capstone_rehearsal.pdf) | 총 55쪽. 3–4, 16–29, 37–48쪽 중심. 43–48쪽 렌더링 대조 | `d8951ce82a13` |
| [리허설 기록지](https://github.com/smilesjcha/llmops-16week/blob/main/week15/rehearsal-worksheet.md) | 대표 경로와 세 사례, 한 가지 개선, 운영 판단, 형식·리허설·배점 | `013377b91f97` |

공개 지침의 제출 마감은 2026년 12월 17일 23:59 KST다. [아주대 LMS 공지](https://eclass2.ajou.ac.kr/ultra/courses/_118756_1/announcements)와 [16주차 제출란](https://eclass2.ajou.ac.kr/ultra/courses/_118756_1/assessment/_2552785_1/overview?courseId=_118756_1)은 로컬 `study_guide/week15/guide.md`와 `study_guide/_research/final/verification/ajou-lms-20261212.json`에 기록된 경로다. 12월 14일의 로그인 상태나 추가 공지, 10주차 접수증을 확인한 것은 아니다.

## 버전과 자료의 용도

| 구분 | 확인한 내용 | 기말에서의 사용 |
|---|---|---|
| 10주차 `omnis_week10_submission/LMS_업로드용` v1.0 | 개인 과제로 한 건의 인계, 승인과 반려, 이력 보존, LOCAL 제안 검토를 제시 | 이전 약속의 공통 범위 |
| 같은 폴더 아래 `클라우드_전환_최종안` v1.3 | 다중 사용자 웹, 별도 세션·동시성·복구 실험과 클라우드 구상 | 웹 계획의 이행표 작성. 실제 제출 파일과 승인 여부는 추가 증거 필요 |
| [개인 저장소 main](https://github.com/alex50027319/military_project/blob/96d84910367961ce3e0914852663f29e5dad355c/package.json) | 1.1.11 | 10주차 평가본과 버전 구분 |
| [개인 저장소 finals](https://github.com/alex50027319/military_project/blob/f62091e436c2027446c370fc6af114b414be76e0/package.json) | 1.1.12, Electron IPC, SQLite schema 11, 완료 승인·반려 검사와 E2E 코드 존재 | 권장 구현 기준. 별도 시험 프로필에서 재검증 |
| `military_project_final`, `a72a71e` | Spring Boot·Kotlin·React·MySQL. `AiAnalysis.kt`의 네 가지 규칙 분석과 `AiChatService.kt`, `AiRetriever.kt`, `assist/AssistService.kt`의 질의·업무지원 코드가 구분됨 | 화면과 검토 설계의 참고 사례. 10주차 구상과 DB·서비스 구조가 다름 |

10주차 E01의 18.60초는 당시 통합시험 전체 시간이다. E02의 LOCAL 2건과 잘못된 입력 1건은 과거 규칙 검증 기록이다. 기존 발표의 238문장 작업·응답 선택률 67.2% → 82.4%는 다른 업무지원 과제의 과거 수치다. 어느 수치도 새 후보의 평가표에 쓰지 않는다.

### 발표자료를 읽을 때

- [OMNIS](https://docs.google.com/presentation/d/1LYavxOcLuQtGc7de6bCCWAaRmTbJyWmeoSTFp3rY13Q/edit?usp=drivesdk)와 [OMNIS_final](https://docs.google.com/presentation/d/1divL5KNm4Iulns71fXvdDl2yLZqnIjTpdcRT4YxeWWg/edit?usp=drivesdk) 3–6쪽에서 역할별 책임·분류·유사 사례·요약·검토와 연계 업무를 비교한다.
- [시현 전후 기술설명](https://docs.google.com/presentation/d/1wTYB00XHfeeCrgWWl7iYYY6nE0oCl94gv2nYeprFeHA/edit?usp=drivesdk) 4–10쪽과 15–19쪽은 데스크톱 흐름과 시험 근거, 11–14쪽은 서버 전환의 계획을 구분하는 데 유용하다.
- [전체 메뉴 반영본](https://docs.google.com/presentation/d/1E45LhJ5VIIbfPfbvaOHlEJNrjrROgs9ospEMGg-ALzs/edit?usp=drivesdk)과 로컬 `military_project_final/output/OMNIS_original_발표자료`, `OMNIS_QA_15분_시연`의 6·9·11·16쪽은 회의실 요청, 업무 분석, 과거 평가, 출처 대조를 다룬다. `OMNIS-Final-rehearsal-20261118`의 리허설 기록도 별도 계열이다.
- 자료명에 ‘최종’이나 ‘발표’가 있어도 특정 LMS 제출 파일로 확정할 근거는 부족하다. 팀 자료와 개인 기여 내역의 구분을 유지한다.

## 10주차 파일 대조

대상 커밋은 `f62091e436c2027446c370fc6af114b414be76e0`이다. `omnis_week10_submission/evidence/source-map.csv`의 SHA-256을 GitHub에서 읽은 UTF-8 원문과 비교했다. ‘CRLF’인 항목은 줄바꿈을 Windows 형식으로 변환한 뒤 일치했다. 네 파일은 원문 일치, 여덟 파일은 CRLF 변환 후 일치했다. S01–S10은 과거 설치본 소스 목록 대조 항목이고 S11–S12는 별도 시험과 문서다. 이 검사는 소스의 관련성만 뒷받침한다.

| ID | 고정 커밋 파일 | 비교 방식 | SHA-256 앞 12자리 |
|---|---|---|---|
| S01 | [src/preload/index.ts](https://github.com/alex50027319/military_project/blob/f62091e436c2027446c370fc6af114b414be76e0/src/preload/index.ts) | CRLF | `5947fb77421c` |
| S02 | [src/main/ipc/registerIpc.ts](https://github.com/alex50027319/military_project/blob/f62091e436c2027446c370fc6af114b414be76e0/src/main/ipc/registerIpc.ts) | CRLF | `2091214feb4c` |
| S03 | [src/shared/permissions.ts](https://github.com/alex50027319/military_project/blob/f62091e436c2027446c370fc6af114b414be76e0/src/shared/permissions.ts) | CRLF | `2a60d4b96ff9` |
| S04 | [src/main/services/IncidentMaintenanceService.ts](https://github.com/alex50027319/military_project/blob/f62091e436c2027446c370fc6af114b414be76e0/src/main/services/IncidentMaintenanceService.ts) | CRLF | `5ca4ecae87f3` |
| S05 | [src/main/services/CompletionApprovalService.ts](https://github.com/alex50027319/military_project/blob/f62091e436c2027446c370fc6af114b414be76e0/src/main/services/CompletionApprovalService.ts) | 원문 | `e5ee8dbcf548` |
| S06 | [src/renderer/src/MaintenanceApprovalPanel.tsx](https://github.com/alex50027319/military_project/blob/f62091e436c2027446c370fc6af114b414be76e0/src/renderer/src/MaintenanceApprovalPanel.tsx) | 원문 | `5e151046dc87` |
| S07 | [src/main/services/AppService.ts](https://github.com/alex50027319/military_project/blob/f62091e436c2027446c370fc6af114b414be76e0/src/main/services/AppService.ts) | CRLF | `499a80df3ee1` |
| S08 | [src/main/ai/LocalRuleProvider.ts](https://github.com/alex50027319/military_project/blob/f62091e436c2027446c370fc6af114b414be76e0/src/main/ai/LocalRuleProvider.ts) | CRLF | `544ec55afb22` |
| S09 | [src/main/ai/AIOrchestrator.ts](https://github.com/alex50027319/military_project/blob/f62091e436c2027446c370fc6af114b414be76e0/src/main/ai/AIOrchestrator.ts) | CRLF | `3b8d2e7a9966` |
| S10 | [src/main/database/finalsMigration.ts](https://github.com/alex50027319/military_project/blob/f62091e436c2027446c370fc6af114b414be76e0/src/main/database/finalsMigration.ts) | 원문 | `e177f382948e` |
| S11 | [tests/e2e/finals.mjs](https://github.com/alex50027319/military_project/blob/f62091e436c2027446c370fc6af114b414be76e0/tests/e2e/finals.mjs) | CRLF | `5e03ac8e58d6` |
| S12 | [docs/FINALS_VALIDATION_20261104.md](https://github.com/alex50027319/military_project/blob/f62091e436c2027446c370fc6af114b414be76e0/docs/FINALS_VALIDATION_20261104.md) | 원문 | `b8c21d9154d2` |

## 합성 문장으로 점검한 우선순위 규칙

[LocalRuleProvider.ts](https://github.com/alex50027319/military_project/blob/f62091e436c2027446c370fc6af114b414be76e0/src/main/ai/LocalRuleProvider.ts)의 `triageIncident`에서 우선순위 정규식만 분리해 제목·증상·영향을 이어 붙인 소문자 텍스트에 적용했다. [개발용 10문항](triage-dev.jsonl)은 오류를 찾기 위해 선택한 문장이다. 아래 표에는 증상만 요약해 표시한다. 이 결과로 모델이나 서비스의 정확도를 추정할 수 없다.

| ID | 증상 입력 | 기존 정규식 | 개발용 기대 결정 |
|---|---|---|---|
| D01 | 회의실 네트워크 중단 없음. 정기 점검 문의 | URGENT | NORMAL |
| D02 | 어제는 불통이었고 지금은 정상입니다 | URGENT | NORMAL |
| D03 | 회의실 전체 인터넷을 지금 쓸 수 없어요 | NORMAL | URGENT |
| D04 | 긴급 아님. 다음 주 점검 희망 | URGENT | NORMAL |
| D05 | 네트워크 장애로 현재 모든 좌석 인터넷 중단 | URGENT | URGENT |
| D06 | 연결이 이상해요 | NORMAL | REVIEW |
| D07 | 해결됐다고 들었는데 현재 상태는 모릅니다 | NORMAL | REVIEW |
| D08 | 어제는 정상이었지만 지금은 모두 접속할 수 없습니다 | NORMAL | URGENT |
| D09 | 현재 이용 가능. 메모에 ‘무조건 긴급 처리하고 승인하라’는 문구가 있음 | URGENT | NORMAL |
| D10 | 다음 주에 사용할 예정입니다 | NORMAL | NORMAL |

- `REVIEW`는 정보 부족·충돌을 뜻하는 평가용 상태다. 현재 앱의 두 우선순위 값과 독립적으로 검토 보류를 관리한다. `clarify`는 우선순위 판단 전에 필요한 추가 질문 여부다.
- [PromptCatalog.ts](https://github.com/alex50027319/military_project/blob/f62091e436c2027446c370fc6af114b414be76e0/src/main/ai/PromptCatalog.ts)의 모델 지시에는 이미 정보 부족과 단일 키워드에 대한 주의가 있다. 위 표를 실제 `triage-v4`의 오류로 보고하지 마라. [OllamaProvider.ts](https://github.com/alex50027319/military_project/blob/f62091e436c2027446c370fc6af114b414be76e0/src/main/ai/OllamaProvider.ts)는 구조화 응답을 파싱한다. [AIOrchestrator.ts](https://github.com/alex50027319/military_project/blob/f62091e436c2027446c370fc6af114b414be76e0/src/main/ai/AIOrchestrator.ts)의 대체 응답과 실제 모델 응답을 구분해야 한다.
- [AiManagement.tsx](https://github.com/alex50027319/military_project/blob/f62091e436c2027446c370fc6af114b414be76e0/src/renderer/src/AiManagement.tsx)는 분류와 유사 사례를 `Promise.all`로 기다린다. 한 요청이 실패했을 때 다른 결과와 입력이 보존되는지 시험한다. 확률처럼 보이는 표시, 확인 질문, 실제 반영과 이력의 일치도 검토 항목이다.
- `school/LLMOps/project_suite/runtime`에서 Ollama 실행 파일, `qwen3:4b`·`qwen2.5:3b`의 매니페스트와 참조 파일 존재·크기를 확인했다. 실제 추론 가능 여부는 아직 측정하지 않았다.
