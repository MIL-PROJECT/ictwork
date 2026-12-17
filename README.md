# OMNIS

공군 정보통신 체계정비 통합관리체계를 가상 사무실 데이터로 시연합니다. 요청자는 정비 진행 상황을 이력에서 바로 확인합니다. 담당자는 AI 업무지원으로 관련 기록을 모아 보고, 추천된 근거를 원문과 대조할 수 있습니다. 실제 부대의 운용 자료는 사용하지 않습니다.

[5분 공개 영상](https://github.com/MIL-PROJECT/ictwork/releases/download/omnis-w15-design/OMNIS-public.mp4) · [발표 자료](https://github.com/MIL-PROJECT/ictwork/releases/tag/omnis-w15-design) · [설치 파일](https://github.com/MIL-PROJECT/ictwork/releases/tag/omnis-v3.0.1) · [재현 안내](materials/final/README.md) · [15주차 평가 대응표](materials/final/work/평가대응표.md)

## 시작하기

~~~bash
git clone --branch feat/omnis-ai-studio-v3 https://github.com/MIL-PROJECT/ictwork.git
cd ictwork
~~~

- [Windows x64](windows/README.md)에서는 PowerShell에서 .\windows\Get-Installer.ps1을 실행합니다. 네 조각과 복원한 설치 파일의 SHA-256을 확인한 뒤 windows/downloads/OMNIS-Setup.exe를 실행하세요.
- [Mac](mac/README.md)에서는 bash mac/omnis.sh start를 사용합니다. 공통 WAR는 포함되어 있습니다. Mac 실기기 설치와 기동은 이번 검증 범위에 포함하지 않았습니다.
- **시연 시작** 후 **AI 질의응답 → 통합 업무 분석**에 “지난주 프린터 출력 작업은 총 몇 건인가요?”를 입력하세요. 인용 번호로 문서 3행을 열어 합계를 확인하세요. [외부 API](plus/CLOUD.md)는 선택 사항입니다. 개인 자료나 실제 업무 기록을 입력하지 마세요.

## 기말 프로젝트 공개판

| 자료 | 파일 |
|---|---|
| 영상과 자막 | [MP4](materials/final/submit/OMNIS_기말프로젝트_발표영상_5분.mp4) · [SRT](materials/final/work/OMNIS_기말프로젝트_발표영상_5분.srt) |
| 발표자료 | [PDF](materials/final/work/OMNIS_기말프로젝트_발표자료.pdf) · [발표자 노트 포함 PPTX](materials/final/work/OMNIS_기말프로젝트_발표자료.pptx) · [오프라인 HTML](https://github.com/MIL-PROJECT/ictwork/releases/download/omnis-w15-design/OMNIS-presentation.html) |
| 보고서 | [PDF](materials/final/work/OMNIS_기말프로젝트_보고서.pdf) · [DOCX](materials/final/work/OMNIS_기말프로젝트_보고서.docx) |
| 대본과 질의응답 | [PDF](materials/final/work/OMNIS_발표대본_5분.pdf) · [리허설 기록지](materials/final/work/리허설_기록지.md) |
| 원자료 | [합성 시험 결과](materials/final/evidence) · [검산 코드](materials/final/audit.py) · [촬영과 편집](plus/FILM.md) |

영상 01:30에 모델 선택 창을 엽니다. 01:43에 OpenAI의 gpt-6.3-astra를 선택하고 계정에서 조회한 목록과 대조합니다. 합성 자료로 업무 브리핑, 결재 후속 질문, 요청서 초안, 문서 원문 조회를 시연했습니다. [실행 기록](materials/final/evidence/film-openai.json)에서 네 건의 응답과 세션에서 키를 지운 결과를 확인할 수 있습니다. 폐쇄망용 독자 파운데이션 모델은 도입 제안입니다.

별도 로컬 시험에서 예열 후 합성 16문항을 같은 조건에서 교대로 입력했습니다. 기본 질의는 7개, 통합 분석은 16개가 자동 조건을 통과했고 왕복 중앙값은 각각 6 ms, 219.5 ms였습니다. 대기 시간 질문에서 추천한 5행과 직접 근거 4행이 달랐습니다. 의미 정확도와 업무 절감률은 별도 평가가 필요합니다.

~~~bash
python materials/final/audit.py
python mac/test_selfcheck.py
~~~

[소스 빌드](studio/README.md) · [이전 실험 보관 안내](materials/README.md) · [기존 웹 개발 안내](README.ictwork.md)

배포 식별자는 omnis-v3.0.1입니다. 기존 프로필 폴더, 환경변수, DB, API, 브랜치명, 과거 실험 표기는 호환성과 재검산을 위해 유지합니다.
