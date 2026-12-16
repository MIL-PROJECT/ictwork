# OMNIS 발표영상 제작 기록

[5분 영상과 발표자료](../materials/final) · [실행 기록](../materials/final/evidence/film-openai.json) · [공개판 편집 순서](film-openai.json)

사용자가 자주 찾는 체계 중 AI로 개선할 업무는 무엇일까요? OMNIS는 매일 반복하는 정비 요청과 접수 확인에 주목했습니다. 첫 30초에 개발 동기를 밝히고, 다음 1분은 요청자와 담당자가 같은 요청을 확인하는 과정을 보여 줍니다.

- 01:30에 Ollama와 OpenAI를 선택하는 화면을 보여 줍니다. 독자 파운데이션 모델을 군 폐쇄망에서 운영하는 방안은 검토 단계입니다.
- 01:43부터 계정에서 확인한 gpt-6.3-astra를 선택합니다. 격리된 시연 앱에서 합성 자료만 사용했습니다. 한 세션에서 계정 모델 목록을 한 번 조회했고, 외부 모델의 업무 응답 네 건을 모두 확인했습니다. 전송 전 건별로 미리보기를 검토했고 종료 후 세션에서 키를 지웠습니다.
- 01:50부터 업무 브리핑, 후속 질문, 초안 검토와 기한 변경, 원문 대조 순서로 편집했습니다. 촬영할 때는 문서를 먼저 조회한 뒤 초안을 작성했습니다. 대기 시간 일부를 줄였습니다. 표시한 시간은 각 요청에서 측정한 OMNIS 서버 응답 시간입니다.
- 03:01부터 기존 로컬 비교, 장애 시험과 분류 실험을 구분해 설명합니다. 04:22부터 개발 동기로 돌아가 사용자가 확인할 사항과 검증이 더 필요한 부분을 정리합니다.

Chromium의 기본 선택 메뉴가 녹화되도록 표시 스타일을 조정했습니다. 브라우저에 키를 입력하는 장면은 녹화하지 않았습니다. 새 녹화는 [재현 안내](../materials/final/README.md)를 참고하세요. 저장된 결과는 저장소 루트에서 python materials/final/audit.py로 검산할 수 있습니다. 외부 호출이나 API 키는 필요 없습니다.

한국어 Sohee 음성으로 합성하고 발화별 1.10~1.18배로 편집했습니다. 공개판에는 개인 복무 소개가 없습니다. 71개 장면과 자막 103개의 타임코드를 편집 순서와 공개 SRT에 담았습니다. 원본 녹화와 개인용 원고, 인증 정보는 배포하지 않습니다.

## 3.0.1 제작 기록

아래는 이전 영상 제작법입니다. 기존 film30 스크립트와 편집표는 당시 실행을 추적하기 위해 보존합니다.


이 브랜치의 새 발표 영상은 film30.json의 65개 구간, 한국어 Sohee 음성, 실제 웹 녹화와 원문 대조를 사용합니다. 이전 녹화, 설치 및 보고서 자동화는 이전 릴리스 기록입니다. 최종 파일은 [materials/final](../materials/final)에서 확인하세요.

1. [격리 시험](../materials/final/README.md)을 먼저 준비합니다. 같은 시드의 일반 업무용 별도 DB와 서버를 18087에 준비하고 초기 상태의 AI 시험 서버 18086과 분리합니다. 임시 작업 경로 OMNIS_FILM_DIR을 지정하세요. 브라우저 자동화는 Playwright Chromium을 사용합니다.
2. 저장소 루트에서 `python plus/film30_capture.py overview`를 실행합니다. 이어서 send, accept, history를 순서대로 별도 실행합니다. 새 요청이 생성되므로 시연용 새 데이터에서만 실행합니다. brief, compose, details, baseline, outage, preview는 AI 시험용 서버에서 실행합니다. outage는 전용 모델을 중지하고 재시작하므로 공유 환경에서 실행하지 마세요. 미리보기는 가짜 값을 사용하고 외부 전송 전에 취소합니다.
3. 로컬 음성 환경에서 [모델](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice)을 작업 경로 아래 voice/CustomVoice에 준비합니다. Python의 qwen-tts 0.1.1과 CUDA 지원 torch 환경에서 `python plus/film30_voice.py` 또는 film30_voice.ps1로 녹음합니다. 대체 음성 선택 후 채택한 발화만 포함합니다. 빠진 번호는 폐기한 녹음입니다.
4. 다시 합성한 경우에는 소스의 타임코드가 달라집니다. film30_mix.py의 호흡·자막·발화 시작점과 film30.json의 녹화 시점을 먼저 재조정하세요. 보내는 부서, 계정, 가상 요청 번호와 날짜를 새 실행에서 대조하세요. 원본 영상에 쓰인 요청 850012의 번호나 시간을 새 실행에 그대로 적용하지 마세요.
5. 작업용 PC의 Windows 글꼴과 Playwright Chromium, imageio-ffmpeg, numpy와 Pillow가 필요합니다. `python plus/film30_render.py mix make encode merge`는 녹화와 WAV를 합쳐 final/public 아래 영상과 SRT를 만듭니다. 별도 작업 경로에서 보관된 원본 테이크와 녹화로 이 명령을 다시 실행해 공개 MP4와 동일한 SHA-256을 확인했습니다. 원본 테이크·미편집 녹화와 개인용 도입부는 배포하지 않습니다.
6. deck30.mjs는 작업 디렉터리에서 실행합니다. 위 단계의 clips와 final/public/words.json을 읽습니다. Node.js와 @oai/artifact-tool이 필요하며 ARTIFACT_PATH에 모듈의 절대 경로를 지정할 수도 있습니다. 발표자는 PPTX의 발표자 노트에서 구간별 대본을 확인할 수 있습니다.

수정된 영상은 모델 장애 시 경고와 문서 3행을 대조합니다. 자동 검사 결과와 실제로 확인한 정보의 범위는 [리허설 기록지](../materials/final/work/리허설_기록지.md) 및 [음성·영상 제작 기록](../materials/final/work/음성_제작기록.md)에 있습니다.
