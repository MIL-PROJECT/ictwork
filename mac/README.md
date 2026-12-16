# OMNIS AI+ Studio를 Mac에서 시작하기

공개 브랜치를 복제한 후 Finder에서 **mac/Start.command**를 열거나 아래 터미널 명령을 실행하세요. 배포용 WAR가 포함되어 처음부터 소스를 빌드할 필요가 없습니다. Windows에서 공통 WAR를 검증했습니다. 실제 Mac에서의 설치와 실행은 아직 확인하지 않았습니다.

## 처음 한 번

1. 아래 명령으로 Studio 브랜치를 복제하세요. 이전에 이 브랜치를 사용했다면 변경한 파일을 보존하고 Update.command를 실행하세요.
2. Apple Silicon Mac에서는 기본 경로의 Homebrew를 사용합니다. Homebrew가 없으면 공식 설치 프로그램 실행 여부를 묻습니다. Mac의 관리자 암호나 GitHub 인증은 본인이 직접 입력하세요. Python 3.9 이상이 필요합니다. Git과 Python 준비 메시지가 나오면 `xcode-select --install`로 Apple Command Line Tools를 설치하고 다시 시작하세요.
3. 실행기는 mac/bundled 폴더의 WAR와 release.json에 기록된 SHA-256을 대조합니다. 기존 설치를 확인하고 JDK 17, MySQL 8.4, Ollama 중 필요한 도구를 준비합니다. 소스 빌드판에서 사용하던 프로필은 유지됩니다.
4. 전용 폴더에 [Qwen 2.5 3B](https://ollama.com/library/qwen2.5:3b) 약 1.9GB와 [BGE-M3](https://ollama.com/library/bge-m3) 약 1.2GB를 처음 한 번 내려받습니다. 두 모델은 합계 약 3.1GB입니다. 의존성, DB, 업데이트 전 백업을 위한 여유 공간도 필요합니다. 최초 준비 중에는 터미널을 열어 두세요.
5. 로컬 로그인 화면이 열리고 실행기가 끝나면 터미널을 닫아도 됩니다. 브라우저를 닫아도 서비스는 계속 실행됩니다. **Stop.command**로 종료하세요.

```bash
git clone --branch feat/omnis-ai-studio-v3 https://github.com/MIL-PROJECT/ictwork.git
cd ictwork
bash mac/omnis.sh start
```

일반 체험 버튼은 격리된 합성 데이터의 `bn1-co1-admin` 계정에 연결됩니다. 이 계정은 체험용 고정 암호를 사용하므로 실데이터나 비밀 자료를 넣지 마세요. 시스템 관리자는 `sysadmin`이며 새 프로필을 만들 때 Mac에서 무작위 초기 암호를 생성합니다. 다음 명령으로 **본인의 Mac에서만** 초기 암호를 확인하고 변경하세요. 변경 후 이 파일은 최신 암호를 반영하지 않습니다. 변경한 암호는 재실행과 업데이트 시 보존합니다.

```bash
open -t "$HOME/Library/Application Support/OMNIS Studio Source/login.txt"
```

## 실행과 업데이트

| Finder 파일 | 터미널 명령 | 기능 |
| --- | --- | --- |
| Start.command | `bash mac/omnis.sh start` | 설치 및 시작. 정상 실행 중이면 기존 화면을 다시 엽니다. |
| Status.command | `bash mac/omnis.sh status` | 서비스 상태와 실제 포트를 표시합니다. |
| Check.command | `bash mac/omnis.sh check` | 실행 중인 앱의 화면 파일, 시연 로그인, 인용, 모델과 DB 색인을 점검합니다. |
| Stop.command | `bash mac/omnis.sh stop` | 이 프로필이 기록한 프로세스의 소유자, 시작 시각과 명령을 확인한 뒤 정상 종료합니다. |
| Logs.command | `bash mac/omnis.sh logs` | 서비스별 마지막 20줄을 표시합니다. 로그는 공유 전 개인 정보를 직접 확인하세요. |
| Update.command | `bash mac/omnis.sh update` | Studio 브랜치를 fast-forward로 업데이트하고 새 배포판을 실행합니다. |

업데이트 전에 입력 중인 내용을 저장하세요. 실행기는 새 WAR 검증을 마치면 기존 서비스를 종료하고 DB, 첨부 자료와 설정을 포함하는 `profile` 폴더를 `backups`에 복사합니다. 그 뒤 새 WAR로 시작합니다. 기존 모델과 이전 WAR는 남습니다. 일반 시작은 Git 업데이트를 강제하지 않습니다. 다른 컴퓨터에서 저장소를 복제해도 개인 DB, 업로드나 API 키가 복제되지는 않습니다.

## 설치 후 자가진단

Start.command로 로그인 화면이 열린 후 **Check.command**를 두 번 클릭하세요. 자가진단은 현재 Mac에 실행 중인 전용 서비스만 확인합니다. 진단 자체는 외부 네트워크 연결, 모델 다운로드나 유료 API 호출을 하지 않습니다.

- 전용 MySQL에 접속하고 앱의 로그인 HTML, JavaScript와 CSS 파일을 가져옵니다. 브라우저 안에서 화면 렌더링이나 조작까지 시험하지는 않습니다.
- 두 모델의 설치 여부, BGE-M3의 실제 임베딩 생성, 완료된 DB 색인 중 같은 차원의 벡터가 한 개 이상 존재하는지 확인합니다. 전체 자료의 색인 완료나 검색 품질을 보장하지 않습니다.
- 시연 계정이 초기 상태인지 확인하고 별도 세션으로 로그인합니다. 브라우저 세션은 유지합니다. 시연 계정의 로그인 기록이 갱신될 수 있습니다. 암호가 바뀌었거나 계정이 잠겨 있으면 로그인 시도를 생략합니다.
- 시연 문서의 프린터 출력 작업을 묻고, 문서 링크와 인용문 및 답변에서 52건과 32건을 더한 84건을 확인합니다. 문서 작성 당시의 지난주 기준입니다. AI의 근거 선택은 `OLLAMA`와 `qwen2.5:3b`를 모두 확인해야 통과합니다. 로컬 규칙만으로 같은 답을 받으면 인용은 통과해도 모델 검사는 실패합니다. 진단 세션은 로그아웃합니다.

결과는 `~/Library/Application Support/OMNIS Studio Source/check.json`에 저장됩니다. 최근 한 번의 검사 시각, 종합 통과 여부와 항목별 상태·처리 시간만 남깁니다. 모든 항목이 PASS이면 종료 코드는 0입니다. FAIL은 확인 실패, SKIP은 앞 단계가 충족되지 않아 검사를 생략했다는 뜻입니다. 초기 색인이나 모델 전환 중이면 잠시 후 다시 확인하세요. 시연 문서를 변경했다면 인용 검사에 실패할 수 있습니다.

## 저장 위치와 네트워크

- 모든 실행 데이터는 `~/Library/Application Support/OMNIS Studio Source/`에 있습니다. 전용 폴더는 0700, 자격 증명 파일은 0600입니다. 백업에도 인증 정보가 있으므로 저장소에 추가하거나 공유하지 마세요.
- `profile/mysql`은 전용 MySQL 8.4 데이터 디렉터리입니다. 기존 MySQL 서비스와 기본 DB를 사용하지 않습니다. 초기 계정 설정 중에는 네트워크를 차단하고 사용자 전용 Unix 소켓을 사용합니다.
- 기본 포트는 웹 18086, MySQL 13386, Ollama 12467입니다. 모두 `127.0.0.1`에만 바인딩하고 점유된 포트는 자동 대체합니다. `runtime.json`의 각 `port` 값과 Status.command에서 실제 포트를 확인하세요.
- 최초 다운로드와 명시적 업데이트에는 GitHub, Homebrew 및 Ollama 모델 저장소 연결이 필요합니다. 전용 Ollama는 클라우드 모델을 끄고 `qwen2.5:3b`와 `bge-m3`를 한 번에 하나씩 교대로 로드합니다. 별도의 외부 AI 제공자 기능은 사용자 지정과 전송 확인이 필요하고 해당 제공자 요금이 발생할 수 있습니다. 설치 과정에서 외부 AI API 키를 요구하지 않습니다.
- 새 프로필은 기존 질의응답의 색인에도 Ollama를 사용합니다. 이전 버전에서 이미 LOCAL 색인을 만든 프로필은 벡터 혼합을 피하기 위해 기존 방식을 유지합니다. 이전 프로필에서 BGE-M3로 전환하려면 시스템 관리자 AI 설정에서 Ollama를 선택하고 Status.command의 실제 Ollama 주소와 `qwen2.5:3b`를 지정하세요. 설정을 저장하면 앱이 색인을 다시 만듭니다. 관리자가 저장한 설정은 기본값에 우선합니다.
- 시간대는 원본 앱과 동일하게 서울 기준입니다. 시연용 일정은 초기 DB 생성일의 영향을 받습니다.

## Intel Mac과 별도 도구 경로

[Ollama의 macOS 요구 사항](https://docs.ollama.com/macos)은 Sonoma 14 이상이며 Intel에서는 CPU만 사용합니다. [Homebrew](https://docs.brew.sh/Installation)의 설치 지원과 macOS 버전은 각 패키지에 따라 다릅니다. [MySQL 8.4](https://formulae.brew.sh/formula/mysql@8.4), [OpenJDK 17](https://formulae.brew.sh/formula/openjdk@17), [Ollama](https://formulae.brew.sh/formula/ollama)의 현재 Mac 사전 빌드 목록은 Apple Silicon 기준입니다. Intel은 기존 설치를 우선 찾습니다. 자동 설치에 의존하지 말고 아래 도구를 준비하세요.

- [Temurin JDK 17](https://adoptium.net/temurin/releases/?version=17)에서 해당 CPU용 JDK를 선택합니다. `/usr/libexec/java_home -v 17`로 설치 경로를 확인합니다.
- [MySQL Community Server](https://dev.mysql.com/downloads/mysql/)에서 macOS x86_64용 8.4 tar 압축 파일을 선택할 수 있는 경우 `~/Applications/mysql-8.4…`에 압축을 풉니다. 시스템 MySQL 서비스는 시작하지 않아도 됩니다.
- [Ollama](https://ollama.com/download/mac)를 Applications에 설치하세요. 기존 Ollama 서비스와 모델 폴더는 별도로 관리합니다.

패키지가 기본 경로에 없을 때는 아래 명령의 경로를 실제 위치로 바꿔 실행하세요. 이 방식은 Apple Silicon에서도 사용할 수 있습니다.

```bash
OMNIS_JAVA_HOME="$(/usr/libexec/java_home -v 17)" \
OMNIS_MYSQL_HOME="$HOME/Applications/mysql-8.4" \
OMNIS_OLLAMA="/Applications/Ollama.app/Contents/Resources/ollama" \
bash mac/omnis.sh start
```

## 문제 확인 및 복구

- Finder에서 실행 권한 오류가 나면 저장소 루트에서 `bash mac/omnis.sh start`로 시작할 수 있습니다. macOS의 보안 설정은 그대로 두세요.
- 중단 후에는 Logs.command에서 원인을 확인하고 Start.command를 다시 실행하세요. 프로세스 정보가 달라진 경우 다른 서비스를 임의로 종료하지 않습니다. Mac을 재시동한 뒤 다시 확인하세요. 데이터 폴더나 인증 파일을 지우지 마세요.
- 복구가 필요하면 Stop.command와 Status.command로 중지 상태를 확인하세요. 현재 profile 폴더를 보관하고 backups의 .complete가 있는 사본으로 복원하세요. 이전 설치에 사용한 WAR와 release.json도 함께 보관해야 합니다.
- 자동 검증에서 `OMNIS_NO_BROWSER=1`은 화면 열기만 생략합니다. `OMNIS_WAR_PATH`로 이미 받은 WAR 경로를 지정하면 포함된 파일보다 우선하며 동일한 SHA-256 검증을 거칩니다.

## 선택 사항인 소스 빌드

JDK 17, Node.js 22.18, pnpm과 Python 3.9 이상을 준비합니다. 배포용 파일과 로컬 빌드는 각기 다른 경로에 저장합니다. 기존 로컬 빌드를 실행하려면 아래의 두 번째 명령만 실행하세요.

~~~bash
python3 mac/build_studio.py
OMNIS_USE_LOCAL_BUILD=1 bash mac/omnis.sh start
~~~
