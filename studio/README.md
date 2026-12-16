# OMNIS AI+ Studio 3.0

사내 IT 업무를 가정한 로컬 데모입니다. 업무, 결재, 일정, 문서를 로그인 권한에 따라 조회합니다. 사용자가 원문 링크와 추천 근거를 확인한 후 직접 결정하는 방식입니다. 합성 예시로만 사용하세요.

## 소스와 실행

```bash
git clone --branch feat/omnis-ai-studio-v3 https://github.com/MIL-PROJECT/ictwork.git
cd ictwork
```

Mac은 [mac 안내](../mac/README.md)에 따라 Python 3.9 이상을 준비한 후 `bash mac/omnis.sh start`로 시작합니다. 배포 WAR가 포함돼 있습니다. 최초 도구와 모델 설치에 시간이 걸립니다. `bash mac/omnis.sh check`로 진단합니다. 개발용 프로필을 따로 사용하며 macOS 실기기 기동은 검증하지 않았습니다.

Windows PowerShell에서는 JDK 17과 Node.js, pnpm을 준비하고 다음 명령으로 웹 화면과 서버를 하나의 WAR로 빌드합니다.

```powershell
$env:VITE_OMNIS_PLUS = 'demo'
Set-Location src/backend
.\gradlew.bat bootWar --no-daemon --max-workers=2 "-Dorg.gradle.jvmargs=-Xmx1536m -XX:ActiveProcessorCount=3 -XX:+UseSerialGC" "-Pkotlin.compiler.execution.strategy=in-process"
```

검증 환경은 Windows, Node.js 22.18, pnpm 12.6, Gradle 8.6입니다. Gradle 기본 설정에서는 Kotlin 컴파일러의 메모리가 부족했습니다. 위 설정으로 다시 빌드한 WAR 안의 파일 1,840개를 기존 Studio 3.0 배포본과 SHA-256으로 대조했습니다. 압축 시각은 다릅니다.

WAR는 `src/backend/build/libs`에 생성됩니다. 실행에는 격리된 MySQL, 모델, 서버 환경 변수가 필요합니다. [기본 개발 안내](../README.md), [mac/launcher.py](../mac/launcher.py)의 web 함수, [Windows 시험 도구](../plus/harness.py)를 참고하세요. 기존 업무 DB에 시연용 마이그레이션을 적용하지 마세요. 체험 계정을 쓰는 앱은 로컬에서만 실행하세요.

## 확인할 기능

1. **AI+ 체험 시작**으로 합성 데이터에 로그인합니다.
2. **AI 질의응답 → 통합 업무 분석**에서 ‘오늘 긴급 업무와 결재 대기, 회의가 겹치는 시간을 정리해 줘’라고 입력하고 업무·결재·달력 링크를 엽니다.
3. ‘회의실 관련 업무와 문서를 함께 찾아줘’로 자료 선택 결과를 확인합니다. ‘내일 식당 점심 메뉴는?’처럼 자료가 없는 질문과 비교해 보세요.
4. 외부 모델은 사용자가 설정한 세션에서만 사용하세요. [외부 API 처리 범위](../plus/CLOUD.md)를 확인하고 실제 조직 데이터나 비밀 정보를 입력하지 마세요.

## 합성 평가 요약

동일한 16개 문항에 대한 보관된 마지막 실행을 집계했습니다. 필수 문구의 빈도와 출처 경로를 대조합니다. 자료가 없는 경우에는 출처가 비어 있고 LOCAL 처리인지 확인했습니다. 아래 명령은 합성 예시와 요약 수치만 읽습니다.

```bash
python studio/check_summary.py
python mac/test_selfcheck.py
```

| 항목 | 기존 질의응답 | 통합 업무 분석 |
| --- | ---: | ---: |
| 자동 조건 통과 | 7/16 | 16/16 |
| 응답 시간 중앙값 | 8 ms | 264 ms |

동일 문항을 수정과 재검증에 사용했습니다. D2에서는 직접 답이 있는 행과 다른 행이 추천됐습니다. 이 수치는 실사용 의미 정확도나 독립 평가 점수를 나타내지 않습니다. 모델 중단 실험에서는 OLLAMA → LOCAL → OLLAMA 전환을 관찰했습니다. 외부 사업자 API는 모의 응답으로 시험했습니다.

[합성 문항과 집계 내역](cases.json) · [평가 코드](../plus/agent30_eval.py) · [합성 데이터](../src/backend/src/main/resources/db/plus) · [서버](../src/backend/src/main/kotlin/kr/ictwork/ai/plus) · [웹 화면](../src/frontend/src/components/plus)

[발표와 보고서](../materials/work) · [평가 원본](../materials/evidence) · [재검산 및 실행 로그](../materials/reproduce) · [Windows 설치](../windows/README.md)

이 브랜치의 과제 및 실험 자료는 당시 경로와 실행 조건을 보존했습니다. plus 아래 패키징과 장애 시험 코드는 전용 실험 경로 및 별도 런타임을 전제로 합니다. 일반 실행 단계에는 필요하지 않습니다. 개인 DB와 계정 설정, API 키는 포함하지 않습니다.
