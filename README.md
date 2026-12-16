# OMNIS AI+ Studio 3.0

합성 사내 IT 데이터를 이용해 업무·결재·일정·문서를 조회하고 답변의 근거를 확인하는 데모입니다. 공개 배포판, 소스, 발표 자료와 평가 기록을 이 브랜치에 함께 보관합니다.

[공개 릴리스](https://github.com/MIL-PROJECT/ictwork/releases/tag/studio-v3.0.0) · [Windows 설치](windows/README.md) · [Mac 시작](mac/README.md) · [소스 빌드와 합성 평가](studio/README.md) · [기존 프로젝트 안내](README.ictwork.md)

## 바로 시작하기

~~~bash
git clone --branch feat/omnis-ai-studio-v3 https://github.com/MIL-PROJECT/ictwork.git
cd ictwork
~~~

- **Windows x64**에서는 루트의 PowerShell에서 `.\windows\Get-Installer.ps1`을 실행하세요. 다운로드한 4개 조각과 복원한 설치 파일의 SHA-256을 확인합니다. 완료 후 windows/downloads의 설치 파일을 직접 실행합니다. 기존 작업을 저장하고 실행 중인 앱을 먼저 종료하세요.
- **Mac**에서는 `bash mac/omnis.sh start` 또는 mac/Start.command를 사용하세요. WAR가 포함되어 있습니다. 첫 실행에서 추가 도구와 모델을 설치합니다. 공통 WAR는 Windows에서 확인했고 macOS 실기기 검증은 남아 있습니다.
- 로그인 화면에서 **AI+ 체험 시작**을 선택하고 **AI 질의응답 → 통합 업무 분석**에서 “오늘 긴급 업무와 결재 대기, 회의가 겹치는 시간을 정리해 줘”라고 입력합니다. 업무와 일정 링크를 열어 결과를 대조하세요.

데모 계정은 합성 자료 전용입니다. 실제 조직 정보, 사용자 파일, 비밀 정보를 넣지 마세요. [외부 모델](plus/CLOUD.md)은 전송 내용과 비용을 확인한 뒤 사용하세요.

## LLMOps 기말 프로젝트

| 자료 | 파일 |
| --- | --- |
| 발표 자료 | [PDF](materials/submit/OMNIS_기말프로젝트_발표자료.pdf) · [발표자 노트가 포함된 PPTX](materials/work/OMNIS_기말프로젝트_발표자료.pptx) |
| 시연 영상 | [5분 MP4](materials/work/OMNIS_시연_5분.mp4) · [자막](materials/work/OMNIS_시연_5분.srt) |
| 보고서 | [PDF](materials/work/OMNIS_기말프로젝트_보고서.pdf) · [DOCX](materials/work/OMNIS_기말프로젝트_보고서.docx) |
| 발표 대본 | [PDF](materials/work/OMNIS_발표대본_5분.pdf) · [DOCX](materials/work/OMNIS_발표대본_5분.docx) |
| 묶음과 원자료 | [제출 자료 ZIP](materials/packages/OMNIS_15주차_전체자료.zip) · [전체 자료 폴더](materials) · [실행 증거](materials/evidence) · [로그 및 재현 코드](materials/reproduce) |
| 제작과 검수 | [실험 도구](capstone) · [평가·문서·영상·패키징 코드](plus) · [촬영 자료](materials/film) · [과제 지시서](materials/brief) · [검토 이력](materials/history) |

기록에는 작성자 정보, 기존 로컬 경로와 실험 당시의 저장소 주소가 포함되어 있습니다. 현재 설치 및 업데이트에는 위 공개 브랜치와 공개 릴리스를 사용하세요. 개인 DB, 개인 설정, 실제 계정 인증정보와 세션 키는 배포 대상에서 제외했습니다.

## 평가 기록 재검산

Python 3.9 이상에서 실행할 수 있습니다. 보관된 결과와 파일 해시를 확인합니다.

~~~bash
python materials/reproduce/audit.py
python studio/check_summary.py
python mac/test_selfcheck.py
~~~

16개 합성 문항에서 기존 질의응답은 7건, 통합 업무 분석은 16건이 자동 조건을 만족했습니다. 조건은 문구, 출처 경로, 자료 없음 처리입니다. 의미 정확도나 실제 업무의 성공률은 별도 검증이 필요합니다. D2에서 직접 답이 있는 행과 다른 행이 추천됐습니다. 외부 API는 모의 응답으로 시험했습니다.
