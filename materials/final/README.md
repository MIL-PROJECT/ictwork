# OMNIS 재현 안내

공군 정보통신 체계정비 통합관리체계의 사용자 흐름을 합성 사무 자료로 시연한다. 영상에는 AI 합성 내레이션이 들어 있다. 실제 부대의 서비스, 운용 기록이나 배포 사례를 포함하지 않는다.

## 영상과 확인할 증거

[공개 영상 다운로드](https://github.com/MIL-PROJECT/ictwork/releases/download/omnis-w15-openai/OMNIS-public.mp4) · [소스와 실행 환경](https://github.com/MIL-PROJECT/ictwork/tree/omnis-w15-openai) · [배포 파일](https://github.com/MIL-PROJECT/ictwork/releases/tag/omnis-w15-openai)

이 링크는 이름과 개인 복무 소개를 제외한 공개판이다. 학교 제출은 본인용 submit 폴더의 MP4 한 편을 기준으로 한다. 과제 원본과 공개판은 파일 해시가 다르다.

1. 시연 시작 → AI 질의응답 → 통합 업무 분석에서 “지난주 프린터 출력 작업은 총 몇 건인가요?”를 입력한다.
2. 인용 번호를 열고 사내 IT 프린터 이용 현황.txt 3행의 52건과 32건이 합계 84건과 일치하는지 확인한다. 문서 작성 시점의 지난주 기록이다. 서버는 이 행을 찾아 그대로 인용한다.
3. “프린터 대기 시간은?”을 묻는다. 미기록을 설명한 4행과 조사 계획인 5행의 차이를 읽는다. 관측한 첫 추천은 5행이다. 모델 재실행에서 추천 순위는 달라질 수 있다.
4. 화면의 건수는 시연 데이터와 기준 날짜에 따라 바뀐다. 12월 16일 오전 브리핑 질문은 회의 제목의 시간으로 중복을 계산했다. 시연 촬영은 저녁에 진행했다.

## OpenAI 시연과 로컬 시험

영상 01:30에 제공업체 목록이 열린다. Ollama는 설치된 로컬 모델을 사용한다. 군 폐쇄망에 보안 검토를 거친 독자 파운데이션 모델을 적용하는 방안은 제안 단계다. 실제 군망에 연결하거나 운영 자료를 전송하지 않았다.

외부 시연은 별도 초기 상태에서 **OpenAI → gpt-4.1-mini**로 실행했다. 등록된 키가 있는 세션에서 한 건씩 미리보기 내용을 확인하고 승인했다. 재실행에는 개인 키와 API 이용료가 필요할 수 있다. 자체 키를 저장소에 넣지 않는다. 검산에는 키가 필요 없다.

| 화면 | 입력 또는 조치 | OMNIS에서 관측한 결과 |
|---|---|---|
| 01:49 | 오늘 긴급 업무와 결재 대기, 회의가 겹치는 시간을 정리해 줘 | 긴급 2건, 내 차례 2건, 제목상 중복 30분 · 4.123초 |
| 02:09 | 그중 결재만 보여줘 | 내 차례 2건, 출처 2건 · 2.882초 |
| 02:15 | 인쇄실 공용 프린터 안내문 요청 및 두 문장 조건 | 첫 초안은 OMNIS에서 HTTP 409 PLUS_OUTPUT으로 차단. 자동 재시도 없음 |
| 02:22 | 새 세션에서 ‘공용 프린터 이용 안내문을 목요일까지 공유해 주세요.’로 재요청 | 1.350초 후 제목 제안. 두 곳의 기한을 금요일 오전으로 변경하고 발송 전 중지 |
| 02:37 | 지난주 프린터 출력 작업은 총 몇 건인가요? | 84건과 문서 3행 · 0.558초 |

총 5회 중 4건이 검증을 통과했다. 편집상 초안이 문서보다 먼저 나온다. 실제 촬영 순서와 전송 전 표시한 문구, 두 세션에서 키 삭제 후 확인한 등록 목록은 evidence/film-openai.json에 있다. 세션 키, 전송 승인표, 인증 헤더는 포함하지 않았다. 미리보기 해시는 화면에 표시한 텍스트를 기준으로 하며 일부 API 설정은 생략된다. 시간은 개별 요청의 OMNIS 서버 elapsedMs다. 실패한 응답의 원인과 실제 과금액은 특정하지 않았다.

기존 로컬 16문항 실험, 36건 분류 비교와 Ollama 중지 시험은 이 5건과 분리했다. 동일한 시험을 다시 실행하더라도 지연과 추천 순위, 생성 문구는 달라질 수 있다.

## 저장된 결과만 검산

Python 3.9 이상에서 저장소 루트 기준 `python materials/final/audit.py`를 실행한다. 실행증거 ZIP만 있을 때는 압축을 푼 폴더에서 `python audit.py`를 실행한다. 새 모델 실행이나 외부 통신은 없다. 새 증거는 evidence 폴더에 있다.

| 시험 | 입력, 관측값과 해석 | 파일 |
|---|---|---|
| 사전 고정 질문 | B1부터 X4까지 합성 16건. 기대 문구와 출처 경로, 무근거 보류 검사를 F1이나 의미 정확도로 해석하지 않는다. | agent30-gold.json, final-agent30.json |
| 정상 | B1 긴급 2건과 내 차례 2건, 제목상 30분 중복. D1 문서 3행의 합계 84건 | film-brief.json, film-details.json |
| 실패 | D2 추천 5행과 직접 근거 4행 불일치. T1은 이력 부족으로 전망 보류 | final-agent30.json |
| 장애 | D1에서 OLLAMA → LOCAL → OLLAMA. 독립 실행 189, 34, 2,114 ms. 촬영 실행 439, 45, 2,467 ms | final-agent30-recovery.json, film-outage.json |
| 별도 전송 취소 시험 | 계정·세션 재사용 409, 미인증 403, 501자 400. OpenAI·Anthropic·Gemini 전송 미리보기 각 120초, 실제 모델 호출 0건 | final-agent30-boundaries.json, film-preview.json |
| 업무 기능 | 요청 850012를 전송하고 처리 건 850008을 담당자가 접수했다. HTTP 201과 204를 확인했다. 접수 뒤 요청자 화면에서 시각과 접수자를 확인했다. | film-send.json, film-accept.json, film-history.json, 영상 01:12 |
| 단일 변경 검증 | 보관된 동일 36건의 지시 A와 C를 재검산했다. 일치 23 대 24건, 긴급 누락 0 대 4건. 정답은 작성한 합성 기준이다. | confirm-paired.jsonl |
| 회귀 | AI 관련 9개 테스트 클래스에서 63건 통과. 외부 통신 계층의 모의 응답 검증 포함 | tests.json |

## 실제 격리 실행

Windows 시험용 PC에 JDK 17, MySQL 8, Node.js, pnpm, 별도 Ollama와 qwen2.5:3b, Python 3.11 이상을 준비한다. Python 의존성은 requests, pymysql, psutil, playwright, imageio-ffmpeg이며 Playwright Chromium이 필요하다. 저장소의 windows 설치본을 직접 실행할 때는 별도의 시험 절차가 필요 없다.

개발용 PowerShell에서 W15_BIN은 java와 mysql 디렉터리가 들어 있는 런타임, W15_OLLAMA는 ollama/ollama.exe와 models가 들어 있는 전용 런타임으로 지정한다. 기존 데이터 및 공유 서비스와 분리한 신규 경로를 사용한다. 저장소 루트에서 실행하고 13386, 12467, 18086이 이미 사용 중이면 빈 시험 환경으로 전환한다.

~~~powershell
$env:W15_ROOT = Join-Path $env:TEMP ('omnis-lab-' + [guid]::NewGuid())
$env:OMNIS_AI_WORK = Join-Path $env:W15_ROOT 'trial'
$env:JAVA_HOME = Join-Path $env:W15_BIN 'java'
$env:GRADLE_USER_HOME = Join-Path $env:W15_ROOT 'gradle'
$env:PYTHONUTF8 = '1'
$env:VITE_OMNIS_PLUS = 'demo'
Push-Location src/frontend
pnpm.cmd install --frozen-lockfile
pnpm.cmd run build
Pop-Location
python plus/harness.py mysql
python plus/harness.py ollama
python plus/harness.py gradle verify bootWar -x buildFrontend test --tests 'kr.ictwork.ai.plus.*' --tests 'kr.ictwork.ai.review.*' --tests 'kr.ictwork.ai.AiAnalysisApiTest'
python plus/harness.py server
# 전용 서버의 시작 로그를 확인한 뒤 진행한다.
python plus/probe.py initial
python plus/agent30_eval.py freeze
python plus/agent30_eval.py final run boundary outage
python plus/harness.py stop spring
python plus/harness.py stop ollama
python plus/harness.py stop mysql
~~~

`initial`은 시험 DB의 합성 계정을 준비한다. `outage`는 전용 프로세스만 중지하고 재시작한다. 실패 시 lab/runtime 내 로그와 전용 PID를 확인한 뒤 마지막 세 종료 명령으로 정리한다. 기존 설치 프로필이나 실제 DB를 이 시험에 연결하지 않는다. 새 결과는 OMNIS_AI_WORK 아래 lab/evidence에 쌓인다. 인증 정보와 실행 폴더는 공개하지 않는다.

## 버전과 측정 조건

- 소스 태그 omnis-w15-openai. WAR SHA-256은 084a81b20c3ea32e83aa03835ba100768093e77128294f0985cd365b82a859ee다. omnis-v3.0.1 릴리스의 배포 파일과 저장소 mac/bundled/omnis.war가 같은 빌드다.
- 12월 16일 합성 16문항은 B2로 예열 후 홀수 질문은 기본부터, 짝수는 통합부터 각 1회 입력했다. wallMs는 로컬 HTTP 왕복 지연이다. 기본 7/16과 6 ms, 통합 16/16과 219.5 ms다. 장애 기록의 elapsedMs는 서버 응답 시간이다. 서로 다른 두 지표를 혼합하지 않는다.
- 과거 보관 기록은 `python materials/reproduce/audit.py`와 `python studio/check_summary.py`로 별도 검산한다. 12월 15일 왕복 중앙값은 8 ms와 264 ms, 복구 기록은 263, 42, 8,089 ms였다. 호스트 부하와 예열이 다를 수 있어 차이의 원인을 특정하거나 개선 효과로 해석할 수 없다.
- 시연과 시험은 격리된 웹 빌드로 수행했다. 최종 포장 직전 메뉴 줄바꿈을 정리했다. WAR의 웹 파일 421개와 배포용 프런트엔드, 설치 패키지 938개 항목과 재조립 원본을 대조했다. 실제 설치 업데이트와 macOS 실기기 기동은 이번 시험에 포함하지 않았다.
- 기존 프로필 경로·DB·플래그·API·브랜치명과 과거 실험 식별자는 호환성과 재검산을 위해 유지한다. 과거 릴리스는 변경하지 않았다.

