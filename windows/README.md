# Windows x64 설치 안내

[Studio 3.0.0 릴리스](https://github.com/MIL-PROJECT/ictwork/releases/tag/studio-v3.0.0)에 원본 설치 파일을 네 조각으로 보관했습니다. 복원할 때 조각과 완성본에 각각 약 3.33 GB가 필요합니다. 설치 공간과 임시 파일 공간도 확보하세요.

1. Studio 브랜치를 복제한 다음 루트에서 PowerShell을 여세요. GitHub 로그인 및 GitHub CLI 설치는 필요하지 않습니다.
2. 저장소 루트에서 `.\windows\Get-Installer.ps1`을 실행하세요. 네 조각을 순차로 내려받고 각각의 길이와 SHA-256을 검사합니다. 중단 후 다시 실행하면 이미 검증된 조각을 재사용합니다.
3. 검증이 완료되면 `windows\downloads\OMNIS-AI-Plus-Studio-Setup.exe`를 실행하세요. 기존 작업을 먼저 저장한 뒤 Studio를 종료하세요. 기존 Studio 2.1의 프로그램 파일을 확인한 후 업데이트합니다. 사용자 프로필은 별도 관리합니다.
4. 바탕화면에서 OMNIS AI+ Studio를 열고 **AI+ 체험 시작**으로 들어가세요. 외부 API는 별도 키가 필요합니다.

브라우저로 직접 받을 때는 릴리스의 `OMNIS-Studio-Windows.part01`부터 `part04`까지 파일 이름을 그대로 유지해서 한 폴더에 넣으세요. PowerShell에서 아래와 같이 해당 폴더를 지정하면 추가 네트워크 요청 없이 복원합니다.

```powershell
.\windows\Get-Installer.ps1 -PartsDirectory "$HOME\Downloads"
```

다른 버전의 같은 이름 파일이 이미 있으면 덮어쓰지 않습니다. `-DestinationDirectory`로 다른 폴더를 지정하세요. 분할본을 직접 실행하지 마세요.

한 다운로드 폴더에서 여러 복원 작업을 동시에 실행하면 같은 조각을 두 번 저장하려다 중단될 수 있습니다. 실행 중인 다운로드가 모두 끝난 후 같은 명령을 한 번만 다시 실행하면 저장된 조각을 검사하고 이어서 복원합니다.

원본 크기는 3,331,482,865바이트이고 SHA-256은 다음과 같습니다.

```text
ccc3a53bf194db1017b7dd58f89eb70f72895c78257fc7aef256947182bf2440
```
