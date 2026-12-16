# Studio의 외부 모델 사용

합성 데이터로 기능을 확인하세요. OpenAI, Anthropic, Gemini의 모델 호출은 네트워크 전송과 요금이 발생할 수 있습니다. 공개 브랜치에는 공유 API 키를 포함하지 않습니다. 키를 이슈, 코드, 로그 또는 화면 캡처에 남기지 마세요.

- 기본 주소는 로그인한 세션의 `/api/ai/plus`입니다. 로컬 모델은 Ollama를 사용합니다.
- `GET /providers`에서 등록 상태를 확인합니다. `POST /key`로 현재 세션에 사용할 키를 설정합니다. 서버 재시작이나 세션 만료 후에는 재입력합니다.
- `POST /diagnostics`에서 모델 목록 조회와 통신 시험을 요청합니다. 외부 호출 시 전송 미리보기를 확인하세요.
- 일반 업무는 `POST /preview`, 통합 업무 분석은 `POST /agent/preview`로 실제 전송 예정 내용을 검토합니다. 승인한 요청에서 발급된 ticket을 각각 기본 경로와 `/agent`의 POST에 사용합니다.
- `POST /feedback`에서 활용 가능성 평가를 남깁니다. 이 평가는 객관적인 정답률과 별개입니다.

[요청 처리 코드](../src/backend/src/main/kotlin/kr/ictwork/ai/plus/PlusController.kt) · [전송 코드](../src/backend/src/main/kotlin/kr/ictwork/ai/plus/CloudTransport.kt)
