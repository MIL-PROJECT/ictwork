#!/bin/bash
set -euo pipefail
if [[ "$(uname -s)" != Darwin || "$(id -u)" == 0 ]]; then
    echo '일반 사용자로 Mac에서 실행하세요.' >&2
    exit 1
fi
if [[ -n "${OMNIS_WAR_PATH:-}" && "$OMNIS_WAR_PATH" != /* ]]; then
    export OMNIS_WAR_PATH="$PWD/$OMNIS_WAR_PATH"
fi
cd "$(dirname "$0")"
ROOT="$(cd .. && pwd -P)"
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export HOMEBREW_NO_ANALYTICS=1 HOMEBREW_NO_INSTALL_CLEANUP=1
action="${1:-start}"

if [[ "$action" == update ]]; then
    cd "$ROOT"
    [[ "$(git branch --show-current)" == feat/omnis-ai-studio-v3 && -z "$(git status --porcelain)" ]] || {
        echo '작업 내용이 없는 feat/omnis-ai-studio-v3 브랜치에서만 업데이트합니다. 변경 내용을 먼저 보존하세요.' >&2
        exit 1
    }
    case "$(git remote get-url origin)" in
        https://github.com/MIL-PROJECT/ictwork|https://github.com/MIL-PROJECT/ictwork.git|git@github.com:MIL-PROJECT/ictwork.git) ;;
        *) echo '원본 Git 저장소 주소를 확인하세요.' >&2; exit 1 ;;
    esac
    git pull --ff-only origin feat/omnis-ai-studio-v3
    if [[ "${OMNIS_USE_LOCAL_BUILD:-0}" == 1 ]]; then python3 -I -B "$ROOT/mac/build_studio.py"; fi
    exec /bin/bash "$ROOT/mac/omnis.sh" start
fi

if ! command -v python3 >/dev/null || ! python3 -I -c 'import sys; sys.exit(sys.version_info < (3, 9))' 2>/dev/null; then
    echo 'Python 3.9 이상이 필요합니다. xcode-select --install 또는 brew install python 후 다시 실행하세요.' >&2
    exit 1
fi
if [[ "${OMNIS_USE_LOCAL_BUILD:-0}" == 1 && "$action" == start && ( ! -f "$ROOT/mac/omnis.war" || ! -f "$ROOT/mac/release.json" ) ]]; then
    python3 -I -B "$ROOT/mac/build_studio.py"
fi
exec python3 -I -B "$ROOT/mac/launcher.py" "$action"
