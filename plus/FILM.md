# OMNIS 공개판 제작 기록

이 브랜치의 새 발표 영상은 film30.json의 65개 구간, 한국어 Sohee 음성, 실제 웹 녹화와 원문 대조를 사용합니다. 이전 녹화, 설치 및 보고서 자동화는 이전 릴리스 기록입니다. 최종 파일은 [materials/final](../materials/final)에서 확인하세요.

1. [격리 시험](../materials/final/README.md)을 먼저 준비합니다. 같은 시드의 일반 업무용 별도 DB와 서버를 18087에 준비하고 초기 상태의 AI 시험 서버 18086과 분리합니다. 임시 작업 경로 OMNIS_FILM_DIR을 지정하세요. 브라우저 자동화는 Playwright Chromium을 사용합니다.
2. 저장소 루트에서 `python plus/film30_capture.py overview`를 실행합니다. 이어서 send, accept, history를 순서대로 별도 실행합니다. 새 요청이 생성되므로 시연용 새 데이터에서만 실행합니다. brief, compose, details, baseline, outage, preview는 AI 시험용 서버에서 실행합니다. outage는 전용 모델을 중지하고 재시작하므로 공유 환경에서 실행하지 마세요. 미리보기는 가짜 값을 사용하고 외부 전송 전에 취소합니다.
3. 로컬 음성 환경에서 [모델](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice)을 작업 경로 아래 voice/CustomVoice에 준비합니다. Python의 qwen-tts 0.1.1과 CUDA 지원 torch 환경에서 `python plus/film30_voice.py` 또는 film30_voice.ps1로 녹음합니다. 대체 음성 선택 후 채택한 발화만 포함합니다. 빠진 번호는 폐기한 녹음입니다.
4. 다시 합성한 경우에는 소스의 타임코드가 달라집니다. film30_mix.py의 호흡·자막·발화 시작점과 film30.json의 녹화 시점을 먼저 재조정하세요. 보내는 부서, 계정, 가상 요청 번호와 날짜를 새 실행에서 대조하세요. 원본 영상에 쓰인 요청 850012의 번호나 시간을 새 실행에 그대로 적용하지 마세요.
5. 작업용 PC의 Windows 글꼴과 Playwright Chromium, imageio-ffmpeg, numpy와 Pillow가 필요합니다. `python plus/film30_render.py mix make encode merge`는 녹화와 WAV를 합쳐 final/public 아래 영상과 SRT를 만듭니다. 별도 작업 경로에서 보관된 원본 테이크와 녹화로 이 명령을 다시 실행해 공개 MP4와 동일한 SHA-256을 확인했습니다. 원본 테이크·미편집 녹화와 개인용 도입부는 배포하지 않습니다.
6. deck30.mjs는 작업 디렉터리에서 실행합니다. 위 단계의 clips와 final/public/words.json을 읽습니다. Node.js와 @oai/artifact-tool이 필요하며 ARTIFACT_PATH에 모듈의 절대 경로를 지정할 수도 있습니다. 발표자는 PPTX의 발표자 노트에서 구간별 대본을 확인할 수 있습니다.

수정된 영상은 모델 장애 시 경고와 문서 3행을 대조합니다. 자동 검사 결과와 실제로 확인한 정보의 범위는 [리허설 기록지](../materials/final/work/리허설_기록지.md) 및 [음성·영상 제작 기록](../materials/final/work/음성_제작기록.md)에 있습니다.
