# OMNIS 영향 검토 프런트 · design notes (Claude, 2026-12-15)

frontend-design.md 전체와 contract.md 고정 계약을 읽고 적용했다. 편집 경로는 `src/frontend/src` 아래만이다. 이 문서만 예외로 capstone/에 둔다.

## 바뀐 파일

| 파일 | 내용 |
|---|---|
| `src/frontend/src/api/review.ts` | 새 파일. 계약 타입(ImpactResult, Event, Support)과 GET base, GET base/support, POST analyze, decide, handoff, close. 분석 상한은 20초(`ANALYZE_TIMEOUT_MS`), 인계는 1~1000자(`HANDOFF_MAX`) |
| `src/frontend/src/components/review/ImpactReview.tsx` | 새 파일. 영향 검토 패널 |
| `src/frontend/src/components/review/reviewState.ts` | 새 파일. 순수 판단: stale 판정, 응답 수락, 오류 분류, 기능 꺼짐 판정, 이력 정렬 |
| `src/frontend/src/components/review/review.css` | 새 파일. 한글 조판, 결재란 도장, 접이식 꺾쇠, reduced-motion |
| `src/frontend/src/locales/{ko,en}/review.json` | 새 i18n 네임스페이스 `review` (i18n/index.ts가 자동 등록) |
| `src/frontend/src/pages/Work/ItemDetail.tsx` | SummaryBar 바로 아래에 `<ImpactReview>`를 붙임. 기존 메뉴, 처리 단추, 인증은 그대로 둠 |

## 디자인 계획

주제는 정보통신 부서가 받은 IT 지원 처리 건이다. 화면을 쓰는 사람은 부서원이고, 할 일은 원문을 읽고 서비스 영향을 판단해 우선순위를 정하는 것이다. 이 업무 문화의 고유한 사물은 **결재란 도장**이다. 이 도장을 화면에서 유일한 강조로 쓰고, 나머지는 기존 OMNIS 판(남색 #232e6b, Pretendard, 20px 모서리 패널) 안에서 조용히 둔다.

- 색: 먹남색 `#232e6b`(brand-500, 인용 먹선과 주 단추), 바탕 흰색 `#ffffff`, 연필 회색 `#5c6275`(gray-600, 보조 글), 긴급 신호 빨강(error-700), 확인 필요 황토(yellow-800), 일반 초록(success-700). 판정 색은 도장에만 쓴다.
- 글꼴: 기존 Pretendard 한 벌만 쓴다. 오프라인 배포라 새 웹폰트를 넣지 않는다. 판정 단어는 24px/800, 본문은 13.5~14px에 행간 1.72~1.75, 한 줄은 34~36em으로 제한한다. 줄바꿈은 `word-break: keep-all`과 `line-break: strict`로 어절 단위로 끊는다. 시각과 수치는 `tabular-nums`로 맞춘다.
- 배치: 넓은 패널(컨테이너 48rem 이상)에서는 세 칸으로 둔다. 좁은 화면이나 확대(200%)에서는 원문, 현재 영향, 결정 순서로 쌓인다. 화면 너비가 아니라 패널 너비로 판단하는 컨테이너 쿼리(`@container`, `@3xl:`)를 쓰기 때문에 사이드바가 열렸는지와 상관없이 맞게 배치된다.

```
┌ 영향 검토 ─────────────────────────────────────── [대체 결과][이전 결과] ┐
│ 원문              │ 현재 영향              │ 결정                         │
│ ┃ 인용 구절        │ 영향 설명              │ ┌제안┐  안내 한 줄            │
│ 원문 열기 · 요청상세 │ 보류 전 질문 목록      │ │긴급│  [채택][수정 후 반영][보류] │
│                   │                        │ └──┘  직접 우선순위 정하기   │
├───────────────────────────────────────────────────────────────────────────┤
│ 서비스 영향 및 보완 답변 [textarea................]      [취소][영향 분석]  │
├ ▸ 출처와 근거                                        사실 n건, 비슷한 건 n건 ┤
├ ▸ 인계                                                          초안 있음 ┤
├ ▸ 처리 이력                                                          n건 ┤
└ ▸ 사후 확인 (canClose일 때 열림)                                          ┘
```

- 원칙: 강조는 결재란 도장 한 곳에만 둔다. 첫 결과가 도착하면 도장이 한 번 찍히는 220ms 동작이 있고, `prefers-reduced-motion`이면 끈다. 나머지 움직임은 사용자가 접이식을 열 때만 생긴다.
- 기본값을 걸러 낸 결과: 세 칸을 같은 둥근 카드로 쪼개지 않고 한 패널 안에서 칸 경계선으로만 나눴다. 칸 제목에 번호(01/02/03), 대문자 eyebrow, 고정폭 라벨, 화살표 붙은 단추를 쓰지 않았다. 크림색 바탕이나 테라코타 강조도 쓰지 않았다.
- 1366×768 기준 첫 화면: 머리, 요약 줄, 영향 검토 머리, 세 칸(약 200px)이 스크롤 없이 보인다. 입력 칸은 첫 화면 아래쪽 경계에 걸린다.

## 동작 계약 (구현 기준)

- **기능 꺼짐**: `GET base`가 404나 403이면 패널을 그리지 않고 기존 상세 화면만 남긴다. 그 뒤로는 버전이 바뀌어도 다시 묻지 않는다(403이 오면 사용자 정보를 다시 읽는 동작이 반복되지 않게 하려는 것). 그 밖의 오류는 작은 줄로 알리고 "다시 시도"를 보인다.
- **발견성**: `GET base`가 성공하면 SummaryBar 바로 아래에 패널이 나온다.
- **지원 실패와 분석 성공의 독립**: `GET base/support`는 따로 불러오고, 실패하면 출처와 인계 구역에만 오류(`impact-support-error`)를 보인다. 분석과 결정은 그대로 쓸 수 있다. `similarError`는 비슷한 건 목록 자리에만 표시한다.
- **버전**: decide, handoff, close, analyze 모두 ItemDetail의 실제 `item.version`을 보낸다. 결정 단추는 `item.canProcess`, `!closed`, 결과가 stale이 아님, 아직 결정하지 않음을 모두 만족할 때만 쓸 수 있다.
- **stale 처리**:
  - 응답이 도착했을 때 보낸 시점과 itemId, version, 입력(trim 기준)을 비교한다. 하나라도 다르거나 응답의 version이 보낸 version과 다르면 결과를 버리고 `stale.dropped`를 알린다.
  - 결과가 있는 상태에서 보완 답변을 고치거나 처리 건 version이 바뀌면 결과는 화면에 남지만 `impact-stale`이 표시되고 결정 단추가 사라진다.
  - 처리 건 id가 바뀌면 ItemDetail이 `key`로 화면을 새로 만들고, 진행 중이던 분석은 unmount 시점에 abort된다.
- **중복 방지**: 분석은 AbortController가 살아 있는 동안 다시 시작하지 않는다. decide, handoff, close는 `busyRef`로 막고, 처리 중에는 단추를 끈다. 인계를 기록하면 초안을 비워 같은 내용이 두 번 기록되지 않게 한다.
- **취소와 오류 복구**:
  - 분석 중에는 "취소"를 누를 수 있다. 취소하면 입력을 그대로 두고 `cancelled`를 알린다.
  - 20초 안에 끝나지 않으면 timeout으로 처리한다. 네트워크 오류, 409 conflict, 400/422 invalid, 403, 404, 5xx도 각각 다른 문구로 알리고 "다시 시도"(`impact-retry`)를 보인다.
  - 409를 받으면 처리 건, 이력, 근거를 다시 읽는다.
- **REVIEW(확인 필요)**: 저장할 수 있는 우선순위가 아니므로 "채택"을 끄고 그 까닭을 보인다. 사용자는 "수정 후 반영"에서 일반 또는 긴급을 고르고 근거를 적거나, "보류"를 고른다.
- **결정 body**: ACCEPT는 `priority`=원안, `note`=""로 보낸다. EDIT는 사람이 고른 priority와 필수 근거를 보낸다. HOLD는 `priority`=null과 선택 메모를 보낸다. 응답이 204면 처리 건(`onChanged`=ItemDetail.load), 이력, 근거를 다시 읽는다.
- **인계**: root가 바꾼 계약을 따른다. `POST base/handoff {version, note}`(1~1000자, 이벤트 HANDOFF)를 쓰고, 기존 addNote는 쓰지 않는다. `canAnalyze && !closed`일 때만 편집하고 기록할 수 있다. 버리기와 되살리기를 지원한다.
- **수동 경로**: "직접 우선순위 정하기"를 누르면 ItemDetail의 기존 우선순위 바꾸기 창(`setAction("priority")`)이 열린다. 처리 건 부서원이고 처리 건이 끝나지 않았을 때만 보인다.
- **원문 열기**: 페이지를 벗어나지 않고 원문 칸 안에 요청 원문 전체를 펼친다. 입력 중이던 내용과 분석 결과가 사라지지 않게 하려는 것이다. 요청 상세 페이지로 가는 링크는 따로 둔다.

## 시험용 selector

계약 문구: 분석 단추는 `영향 분석`, 입력 label은 `서비스 영향 및 보완 답변`, 적용 단추는 `채택`, `수정 후 반영`, `보류`다. 분석 단추의 이름은 분석 중에도 바뀌지 않는다(`aria-busy="true"`로 진행 중임을 알린다).

| selector | 대상 |
|---|---|
| `[data-testid="impact-review"]` | 패널 전체. `data-state="ready"` 또는 `"error"`. 기능이 꺼져 있으면 요소가 없음 |
| `[data-testid="impact-review-retry"]` | 패널 읽기 실패 시 다시 시도 |
| `[data-testid="impact-result"]` | 결과가 있을 때 세 칸 묶음(계약). 속성은 `data-decision`(NORMAL/URGENT/REVIEW), `data-run-id`, `data-stale`(true/false), `data-decided`(true/false). 결과가 없으면 `impact-empty` |
| `[data-testid="impact-quote"]` / `impact-text` / `impact-questions` | 원문 인용, 영향 설명, 보류 전 질문 목록 |
| `[data-testid="impact-decision"]` | 결재란 도장(제안 판정) |
| `[data-testid="impact-open-source"]` / `impact-source-full` | 원문 열기·접기 단추(aria-expanded), 펼친 원문 |
| `getByLabel('서비스 영향 및 보완 답변')` = `[data-testid="impact-input"]` | 보완 입력(최대 1000자) |
| `getByRole('button',{name:'영향 분석'})` = `impact-analyze` | 분석 |
| `impact-cancel` | 분석 중에만 보임 |
| `impact-error` (`data-kind`=timeout/network/conflict/invalid/forbidden/notFound/server) + `impact-retry` | 분석 오류와 재시도 |
| `impact-stale` | 낡은 결과 안내 (보완 답변 수정 또는 버전 변경) |
| `impact-notice` | role=status 알림 (취소, 버린 응답, 결정 완료, 인계 기록) |
| `getByRole('button',{name:'채택'})` = `impact-accept` | REVIEW면 disabled |
| `getByRole('button',{name:'수정 후 반영'})` = `impact-edit` → `impact-edit-form`, `impact-priority-NORMAL`/`impact-priority-URGENT`, `impact-decision-note`, `impact-edit-confirm` | 수정 후 반영 |
| `getByRole('button',{name:'보류'})` = `impact-hold` → `impact-hold-form`, `impact-decision-note`, `impact-hold-confirm` | 보류 |
| `impact-form-back` | 수정·보류 입력 닫기 |
| `impact-action-error` | 결정·종결 오류 |
| `impact-manual` | 직접 우선순위 정하기 (기존 창) |
| `impact-last-decision` | 결과가 없을 때 최근 사람 결정 |
| `impact-sources` (details) → `impact-facts`, `impact-missing`, `impact-similar`, `impact-similar-error`, `impact-run`, `impact-fallback`, `impact-support-error`, `impact-support-retry` | 출처와 근거 |
| `impact-handoff` (details) → `impact-handoff-draft`, `impact-handoff-record`, `impact-handoff-discard`, `impact-handoff-restore`, `impact-handoff-error` | 인계 |
| `impact-history` (details) → `impact-history-event`(`data-action`=GENERATE/ACCEPT/EDIT/HOLD/CLOSE/HANDOFF) | 처리 이력(새 것이 위) |
| `impact-close-fold` → `impact-close-note`, `impact-close` | 사후 확인 종결 (canClose && !closed) |

접이식은 `<details>`다. 열려면 `summary`를 클릭한다. 예: `page.getByTestId('impact-history').locator('summary').click()`.

## 제약과 미확인

- 이 작업자는 지시에 따라 tsc, eslint, pnpm build, 브라우저를 실행하지 않았다. 형식과 lint는 직접 읽어서만 확인했으므로, root의 빌드와 브라우저 검증이 필요하다.
- frontend에는 vitest 같은 단위시험 실행기가 없다. 시험 파일을 넣으면 `tsconfig.app.json`(include `**/*.ts`) 빌드가 깨지므로 넣지 않았다. 순수 판단 로직은 `reviewState.ts`에 모아 두었으니 시험 실행기를 붙이면 바로 시험할 수 있다.
- 서버 계약에서 확인되지 않은 부분:
  - `Event.at`의 정렬 순서는 모른다. 그래서 화면에서 시각 내림차순으로 다시 정렬한다.
  - `similar[].href`는 앱 내부 경로("/"로 시작)일 때만 링크로 만든다.
  - provider는 OLLAMA/LOCAL 외의 값이 오면 그 값을 그대로 보인다.
- `canAnalyze=false`이면 입력과 인계 편집을 숨기고 그 까닭을 한 줄로 보인다. 결정 단추는 canProcess를 기준으로 한다.
