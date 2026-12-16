# OMNIS 소스 빌드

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

WAR는 src/backend/build/libs에 생성됩니다. 합성 시연용 데이터와 전용 모델을 준비하세요. 일반 사용은 위의 Mac 안내 또는 [Windows 설치 안내](../windows/README.md)를 따르세요.

[이번 실행의 비교표와 재현 방법](../materials/final/README.md) · [새 기록 검산](../materials/final/audit.py) · [외부 모델 사용](../plus/CLOUD.md)

이 폴더의 cases.json과 check_summary.py는 12월 15일 실험을 검산하는 과거 자료입니다. 새 결과는 저장소 루트에서 python materials/final/audit.py로 확인합니다.
