"""Local OMNIS Studio launcher. Only uses the Python standard library."""
import fcntl
import hashlib
import http.client
import json
import os
from pathlib import Path
import platform
import re
import secrets
import shutil
import signal
import socket
import subprocess as sp
import sys
import tempfile
import time
import zipfile

HERE = Path(__file__).resolve().parent
HOME = Path.home()
BASE = HOME / "Library/Application Support/OMNIS Studio Source"
DATA = BASE / "profile"
DB = DATA / "mysql"
LOGS = BASE / "logs"
CACHE = BASE / "releases"
LIVE = BASE / "runtime.json"
LOGIN = BASE / "login.txt"
KEYS = DATA / "credentials.json"
ACTIVE = DATA / "installed.json"
INDEX_ENGINE = DATA / "index-engine"
HOST = "127.0.0.1"
MODEL = "qwen2.5:3b"
EMBED = "bge-m3"
NAMES = ("web", "mysql", "ollama")
SEED = "$2a$10$OZda4fvZaA5H42SMfEp0.enXwl2cqzAflMS4D9PQgDEteVwMA6NQm"
DEMO = "$2b$12$yk3bmg6ARaWcA.OpWOIw2O3qMsEMtghYpzecJw58Td8xB2fG/RxXu"
ENV = {"HOME": str(BASE), "PATH": os.environ["PATH"], "LANG": "en_US.UTF-8", "TZ": "Asia/Seoul"}
runtime = {}
children = {}


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def write(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False, encoding="utf8") as f:
        f.write(data if isinstance(data, str) else json.dumps(data))
    os.replace(f.name, path)


def read(path):
    return json.loads(path.read_text("utf8"))


def output(*cmd, **kwargs):
    return sp.check_output(cmd, text=True, stderr=sp.STDOUT, timeout=15, **kwargs).strip()


def find_exe(*paths):
    return next((Path(p).resolve() for p in paths if p and os.path.isfile(p) and os.access(p, os.X_OK)), None)


def dependency(formula, binary, *paths, install=True):
    prefix = Path("/opt/homebrew" if platform.machine() == "arm64" else "/usr/local")
    brew_bin = prefix / "opt" / formula / "bin" / binary
    installed = find_exe(*paths, brew_bin, shutil.which(binary) if binary != "java" else None)
    if installed:
        return installed
    check(install, f"{formula} 경로를 확인하세요.")
    check(platform.machine() == "arm64", f"Intel Mac에 {formula}를 설치하세요. mac/README.md를 확인하세요.")
    brew = prefix / "bin/brew"
    if not brew.exists():
        check(sys.stdin.isatty() and input("Homebrew 공식 설치 프로그램을 실행할까요? [y/N] ").lower() == "y",
              "https://brew.sh/ 에서 Homebrew를 준비하세요.")
        script = sp.check_output(["/usr/bin/curl", "-q", "-fsSL", "--proto", "=https", "--proto-redir", "=https",
                                  "--max-time", "90", "https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh"])
        sp.run(["/bin/bash", "-c", script.decode()], check=True)
    print(f"필수 도구 설치 중 · {formula}", flush=True)
    flags = ["--skip-post-install"] if formula == "mysql@8.4" else []
    sp.run([brew, "install", *flags, formula], check=True, timeout=1800)
    check(brew_bin.is_file(), f"{brew_bin} 설치 경로를 확인하세요.")
    return brew_bin.resolve()


def mysql_binary(install=True):
    mysql = os.environ.get("OMNIS_MYSQL_HOME")
    return dependency("mysql@8.4", "mysqld", Path(mysql) / "bin/mysqld" if mysql else None,
                      *HOME.glob("Applications/mysql-8.4*/bin/mysqld"), *Path("/usr/local").glob("mysql-8.4*/bin/mysqld"),
                      install=install)


def tools():
    jdk = os.environ.get("OMNIS_JAVA_HOME")
    if not jdk:
        try:
            jdk = output("/usr/libexec/java_home", "-F", "-v", "17")
        except sp.CalledProcessError:
            pass
    java = dependency("openjdk@17", "java", Path(jdk) / "bin/java" if jdk else None)
    mysqld = mysql_binary()
    ollama = dependency("ollama", "ollama", os.environ.get("OMNIS_OLLAMA"),
                        "/Applications/Ollama.app/Contents/Resources/ollama")
    jver = output(java, "-version", env=ENV).splitlines()[0]
    mver = output(mysqld, "--no-defaults", "--version", env=ENV)
    check(re.search(r'version "17[."]', jver) and (java.parent / "javac").exists(), "JDK 17 경로를 확인하세요.")
    check(re.search(r"Ver 8\.4\.", mver), "OMNIS_MYSQL_HOME에 MySQL 8.4 경로를 지정하세요.")
    print(jver, mver, sep="\n")
    return java, mysqld, ollama


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            sha.update(chunk)
    return sha.hexdigest()


def release():
    local = os.environ.get("OMNIS_USE_LOCAL_BUILD") == "1"
    folder = HERE if local else HERE / "bundled"
    spec = read(folder / "release.json")
    sha = spec["sha256"]
    expected_origin = "local-build" if local else "studio-release"
    check(spec["version"] == "3.0.0" and spec.get("origin") == expected_origin
          and re.fullmatch("[a-f0-9]{64}", sha),
          "빌드 정보가 올바르지 않습니다. 해당 브랜치의 파일을 확인하세요.")
    bundled = Path(os.environ.get("OMNIS_WAR_PATH") or folder / "omnis.war")
    check(bundled.is_file() and digest(bundled) == sha,
          "WAR가 없거나 파일이 손상되었습니다. 빌드 방식과 SHA-256을 확인하세요.")
    war = CACHE / (sha + ".war")
    if not war.is_file() or digest(war) != sha:
        with tempfile.TemporaryDirectory(dir=CACHE) as folder:
            copy = Path(folder) / "omnis.war"
            shutil.copyfile(bundled, copy)
            check(digest(copy) == sha, "빌드 파일의 SHA-256이 일치하지 않습니다.")
            copy.replace(war)
    return spec, war


def identity(pid):
    if pid in children and children[pid].poll() is not None:
        return ""
    try:
        return output("/bin/ps", "-ww", "-p", str(pid), "-o", "uid=", "-o", "lstart=", "-o", "command=", env=ENV)
    except sp.CalledProcessError:
        return ""


def owned(name):
    proc = runtime.get(name)
    if not proc:
        return False
    current = identity(proc["pid"])
    if not current:
        return False
    check(current == proc["identity"] and current.split()[0] == str(os.getuid()),
          f"{name} PID의 소유자 또는 실행 정보가 달라 자동 제어를 중지합니다.")
    return True


def listening(name):
    if not owned(name):
        return False
    p = runtime[name]
    cmd = ["/usr/sbin/lsof", "-nP", "-a", "-p", str(p["pid"]), "-iTCP@" + HOST + ":" + str(p["port"]), "-sTCP:LISTEN"]
    return sp.run(cmd, stdout=sp.DEVNULL, stderr=sp.DEVNULL, timeout=5).returncode == 0


def spawn(name, command, port, extra=None):
    with (LOGS / (name + ".log")).open("ab") as log:
        p = sp.Popen(command, cwd=DATA, env={**ENV, **(extra or {})}, start_new_session=True,
                     stdin=sp.DEVNULL, stdout=log, stderr=sp.STDOUT)
    children[p.pid] = p
    token = identity(p.pid)
    check(token, f"{name} 프로세스가 바로 종료됐습니다.")
    runtime[name] = dict(pid=p.pid, identity=token, port=port)
    write(LIVE, runtime)


def wait_for(name, ready, timeout):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        check(owned(name), f"{name} 시작 중 프로세스가 종료됐습니다.")
        try:
            if ready():
                return
        except (OSError, http.client.HTTPException):
            pass
        time.sleep(1)
    raise RuntimeError(f"{name} 시작 제한 시간 {timeout}초를 초과했습니다.")


def stop_one(name, keep_socket=False):
    if owned(name):
        pid = runtime[name]["pid"]
        os.kill(pid, signal.SIGTERM)
        for _ in range(120):
            if not owned(name):
                break
            time.sleep(.5)
        check(not owned(name), f"{name} 정상 종료를 기다렸다 다시 실행하세요.")
    record = runtime.pop(name, {})
    write(LIVE, runtime)
    path = record.get("socket", "")
    if not keep_socket and re.fullmatch(r"/tmp/omnis-[a-z0-9_]+/mysql\.sock", path):
        try:
            Path(path).parent.rmdir()  # only remove empty, private socket directories
        except OSError:
            pass


def stop():
    for name in NAMES:
        stop_one(name)


def port(preferred):
    with socket.socket() as s:
        try:
            s.bind((HOST, preferred))
        except OSError:
            s.bind((HOST, 0))
        return s.getsockname()[1]


def get(name, path):
    client = http.client.HTTPConnection(HOST, runtime[name]["port"], timeout=3)
    try:
        client.request("GET", path)
        r = client.getresponse()
        return r.read() if r.status == 200 else None
    finally:
        client.close()


def llama(binary):
    number = port(12467)
    extra = dict(OLLAMA_HOST=f"{HOST}:{number}", OLLAMA_MODELS=str(BASE / "models"), OLLAMA_NO_CLOUD="1",
                 OLLAMA_NUM_PARALLEL="1", OLLAMA_MAX_LOADED_MODELS="1", OLLAMA_NOPRUNE="1",
                 OLLAMA_CONTEXT_LENGTH="4096", OLLAMA_KEEP_ALIVE="10m")
    spawn("ollama", [binary, "serve"], number, extra)
    wait_for("ollama", lambda: listening("ollama") and get("ollama", "/api/version"), 60)
    print("Ollama", json.loads(get("ollama", "/api/version"))["version"], flush=True)
    def available():
        return {m["name"].removesuffix(":latest") for m in json.loads(get("ollama", "/api/tags"))["models"]}

    for model in (MODEL, EMBED):
        if model not in available():
            print(f"{model} 모델을 OMNIS 전용 폴더에 받습니다.", flush=True)
            sp.run([binary, "pull", model], env={**ENV, **extra}, check=True, timeout=3600)
        check(listening("ollama") and model in available(), f"{model} 모델을 확인하지 못했습니다.")


def mysql_client(binary, sql, required=True):
    cmd = [binary.parent / "mysql", f"--defaults-file={DATA / 'client.cnf'}", "--protocol=SOCKET",
           "--socket=" + runtime["mysql"]["socket"], "--connect-timeout=3", "--batch", "--skip-column-names"]
    result = sp.run(cmd, input=sql, text=True, env=ENV, capture_output=True, timeout=15)
    if required:
        check(result.returncode == 0, "전용 MySQL 작업 실패. 계정 파일과 로그를 확인하세요.")
    return result.stdout.strip() if not result.returncode else None


def mysql(binary):
    check(not DB.is_symlink(), "데이터베이스 폴더는 링크일 수 없습니다.")
    # A short private socket path also works for long or non-ASCII home directories.
    sockdir = tempfile.mkdtemp(prefix="omnis-", dir="/tmp")
    sock = sockdir + "/mysql.sock"
    if not KEYS.exists():
        check(not DB.exists() and not ACTIVE.exists(), "기존 DB의 인증 파일이 없습니다. 프로필 백업을 확인하세요.")
        write(KEYS, {name: "Aa9!" + secrets.token_hex(16) for name in ("root", "app", "initial")})
    keys = read(KEYS)
    write(DATA / "client.cnf", "[client]\nuser=root\npassword=" + keys["root"] + "\n")
    base = [binary, "--no-defaults", f"--basedir={binary.parent.parent}", "--bind-address=" + HOST,
            "--mysqlx=OFF", "--skip-log-bin", "--character-set-server=utf8mb4", "--collation-server=utf8mb4_0900_ai_ci",
            "--max-connections=40", "--innodb-buffer-pool-size=96M", "--secure-file-priv=NULL",
            "--socket=" + sock, f"--pid-file={DATA / 'mysqld.pid'}"]
    initialized = DATA / "mysql.ready"
    if not DB.exists():
        check(not initialized.exists() and not ACTIVE.exists(), "기존 DB가 없습니다. 백업 확인 전에는 다시 만들지 않습니다.")
        with tempfile.TemporaryDirectory(dir=DATA) as stage:
            initial = Path(stage) / "data"
            with (LOGS / "mysql-init.log").open("ab") as log:
                sp.run([*base, "--initialize-insecure", "--skip-networking", f"--datadir={initial}"],
                       stdout=log, stderr=sp.STDOUT, check=True, timeout=300, cwd=DATA, env=ENV)
            initial.rename(DB)
    base.append(f"--datadir={DB}")

    def launch(options, number):
        spawn("mysql", base + options, number)
        runtime["mysql"]["socket"] = sock
        write(LIVE, runtime)
        wait_for("mysql", lambda: (not number or listening("mysql")) and
                 mysql_client(binary, "SELECT 1;", required=False) == "1", 120)

    if not initialized.exists():
        check(not ACTIVE.exists(), "기존 프로필의 DB 초기화 기록이 없습니다. 백업을 확인하세요.")
        script = DATA / "bootstrap.sql"
        # During bootstrap only the private socket is active. A restart reuses the same secrets.
        write(script, f"""ALTER USER 'root'@'localhost' IDENTIFIED BY '{keys["root"]}';
CREATE DATABASE IF NOT EXISTS ictwork CHARACTER SET utf8mb4;
CREATE USER IF NOT EXISTS 'ictwork'@'127.0.0.1' IDENTIFIED BY '{keys["app"]}';
GRANT ALL ON ictwork.* TO 'ictwork'@'127.0.0.1';
""")
        try:
            launch(["--skip-networking", "--init-file=" + str(script)], 0)
            check(mysql_client(binary, "SELECT COUNT(*) FROM mysql.user WHERE user='ictwork' AND host='127.0.0.1';") == "1",
                  "격리된 MySQL 앱 계정을 확인할 수 없습니다.")
            stop_one("mysql", keep_socket=True)
            write(initialized, "ok\n")
        finally:
            script.unlink(missing_ok=True)
    number = port(13386)
    launch([f"--port={number}"], number)
    return keys


def admin_hash(java, war):
    if not LOGIN.exists():
        write(LOGIN, "Mac9!" + secrets.token_hex(10) + "\n")
    password = LOGIN.read_text().strip()
    check(re.fullmatch(r"Mac9![0-9a-f]{20}", password), "초기 관리자 암호 파일을 확인하세요.")
    with tempfile.TemporaryDirectory(dir=BASE) as folder, zipfile.ZipFile(war) as archive:
        jars = []
        for prefix in ("spring-security-crypto-", "spring-jcl-"):
            entry, = [n for n in archive.namelist() if n.startswith("WEB-INF/lib/" + prefix) and n.endswith(".jar")]
            target = Path(folder) / Path(entry).name
            target.write_bytes(archive.read(entry))
            jars.append(str(target))
        encoded = output(java, "-cp", os.pathsep.join(jars), HERE / "Hash.java", input=password + "\n", env=ENV)
    check(re.fullmatch(r"\$2[aby]\$12\$[./0-9a-zA-Z]{53}", encoded), "관리자 암호 해시 생성에 실패했습니다.")
    return encoded


def web(java, war, mysql_bin, keys):
    number = port(18086)
    llm = runtime["ollama"]["port"]
    dbport = runtime["mysql"]["port"]
    # Older profiles already have 512-dimensional LOCAL vectors. Let the app's provider-change
    # transaction rebuild those indexes if an administrator explicitly switches to Ollama.
    if not INDEX_ENGINE.exists():
        write(INDEX_ENGINE, "LOCAL" if ACTIVE.exists() else "OLLAMA")
    provider = INDEX_ENGINE.read_text().strip()
    check(provider in ("OLLAMA", "LOCAL"), "기존 색인 방식이 올바르지 않습니다.")
    url = (f"jdbc:mysql://{HOST}:{dbport}/ictwork?connectionTimeZone=%2B09:00&forceConnectionTimeZoneToSession=true"
           "&preserveInstants=false&characterEncoding=UTF-8&allowPublicKeyRetrieval=true&useSSL=false")
    extra = dict(SPRING_DATASOURCE_URL=url, SPRING_DATASOURCE_USERNAME="ictwork",
                 SPRING_DATASOURCE_PASSWORD=keys["app"], ICTWORK_INITIALPASSWORD=keys["initial"],
                 SPRING_DATASOURCE_HIKARI_MAXIMUMPOOLSIZE="6", SPRING_DATASOURCE_HIKARI_MINIMUMIDLE="1")
    command = [java, "-Dfile.encoding=UTF-8", "-Xmx640m", "-XX:ActiveProcessorCount=4", "-jar", war,
               "--server.address=" + HOST, f"--server.port={number}", "--spring.profiles.active=demo",
               "--spring.flyway.locations=classpath:db/migration,classpath:db/seed,classpath:db/plus",
               "--ictwork.ai.enabled=true", "--ictwork.ai.provider=" + provider, f"--ictwork.ai.base-url=http://{HOST}:{llm}",
               "--ictwork.ai.chat-model=" + MODEL, "--ictwork.ai.embed-model=" + EMBED,
               "--ictwork.plus.enabled=true", "--ictwork.plus.cloud-enabled=true",
               "--ictwork.review.enabled=true", "--ictwork.review.variant=A", "--ictwork.review.model=" + MODEL,
               f"--ictwork.review.port={llm}"]
    first = not ACTIVE.exists()
    hashed = admin_hash(java, war) if first else None
    print("OMNIS 시작 중 · 최초 데이터 구성에 시간이 걸릴 수 있습니다.", flush=True)
    spawn("web", command, number, extra)
    wait_for("web", lambda: listening("web") and get("web", "/signin"), 300)
    if first:
        # Only the untouched synthetic seed accounts in our newly created schema qualify.
        result = mysql_client(mysql_bin, f"""USE ictwork;
UPDATE account SET password_hash=CASE login_id WHEN 'sysadmin' THEN '{hashed}' ELSE '{DEMO}' END,
password_change_required=FALSE WHERE login_id IN ('bn1-co1-admin','sysadmin') AND password_hash='{SEED}';
SELECT COUNT(*) FROM account WHERE login_id IN ('bn1-co1-admin','sysadmin') AND password_hash <> '{SEED}';
""")
        check(result == "2", "시연 계정의 초기 상태를 확인할 수 없습니다.")


def snapshot():
    backup = BASE / "backups" / (time.strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(3))
    print("업데이트 전 종료된 DB와 설정을 백업합니다.", backup)
    shutil.copytree(DATA, backup)
    write(backup / ".complete", "ok\n")


def healthy():
    try:
        return all(listening(n) for n in NAMES) and bool(get("web", "/signin")) and bool(get("ollama", "/api/version"))
    except (OSError, http.client.HTTPException):
        return False


def start():
    spec, war = release()
    current = read(ACTIVE) if ACTIVE.exists() else None
    changing = current is not None and current != spec
    if changing:
        old = tuple(map(int, current["version"].split(".")))
        new = tuple(map(int, spec["version"].split(".")))
        check(new >= old, "이전 버전으로 DB를 열 수 없습니다. 최신 Studio 브랜치을 확인하세요.")
    if changing or not INDEX_ENGINE.exists() or not healthy():
        java, mysqld, ollama = tools()
        stop()
        if changing:
            snapshot()
        try:
            llama(ollama)
            keys = mysql(mysqld)
            web(java, war, mysqld, keys)
            check(healthy(), "실행 상태 확인 실패")
            write(ACTIVE, spec)
        except BaseException:
            stop()
            raise
    origin = f"http://{HOST}:{runtime['web']['port']}/signin"
    print("OMNIS AI+ Studio", spec["version"], origin, flush=True)
    print("일반 체험은 ‘AI+ 체험 시작’ 버튼을 사용하세요. sysadmin 최초 암호 파일", LOGIN)
    if os.environ.get("OMNIS_NO_BROWSER") != "1":
        sp.run(["/usr/bin/open", origin], check=False)


def main(action):
    check(sys.platform == "darwin" and os.geteuid() != 0, "일반 사용자 Mac 환경이 필요합니다.")
    os.umask(0o077)
    for folder in (BASE, DATA, LOGS, CACHE):
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        check(not folder.is_symlink() and folder.stat().st_uid == os.getuid(), f"{folder} 소유권을 확인하세요.")
        folder.chmod(0o700)
    if action == "logs":
        print("로그 폴더", LOGS)
        for path in sorted(LOGS.glob("*.log")):
            print("\n---", path.name, "---")
            lines = output("/usr/bin/tail", "-n", "20", path)
            if KEYS.exists():
                for key in read(KEYS).values():
                    lines = lines.replace(key, "[비공개]")
            print(lines)
        return
    with (BASE / ".lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("다른 OMNIS 실행기가 작업 중입니다.") from None
        if LIVE.exists():
            runtime.update(read(LIVE))
        if action == "start":
            start()
        elif action == "check":
            import runpy
            inspect = runpy.run_path(str(HERE / "selfcheck.py"))["diagnose"]

            def query(sql):
                check(listening("mysql") and re.fullmatch(r"(?:/private)?/tmp/omnis-[a-z0-9_]+/mysql\.sock",
                      runtime["mysql"].get("socket", "")), "전용 DB 미확인")
                return mysql_client(mysql_binary(install=False), "USE ictwork; " + sql)

            result = inspect(runtime, listening, query, MODEL, EMBED, DEMO)
            report = BASE / "check.json"
            write(report, json.dumps(result, ensure_ascii=False, indent=2) + "\n")
            print("자가진단 결과", report)
            check(result["ok"], "미확인 항목이 있습니다. Start.command로 시작한 뒤 README의 진단 안내를 확인하세요.")
        elif action == "stop":
            stop()
            print("전용 서비스가 중지되었습니다.")
        elif action == "status":
            for name in NAMES:
                print(name, f"{HOST}:{runtime[name]['port']}" if listening(name) else "중지")
            check(healthy(), "모든 서비스가 준비되지 않았습니다.")
        else:
            raise RuntimeError("명령은 start, status, check, stop, logs, update 중 하나입니다.")


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except (KeyboardInterrupt, Exception) as error:
        if isinstance(error, (sp.CalledProcessError, sp.TimeoutExpired)):
            detail = f"{Path(error.cmd[0]).name} 도구 실행 실패 또는 시간 초과"
        else:
            detail = str(error) or "중단되었습니다."
        print(f"OMNIS · {detail}\n로그 폴더 {LOGS}", file=sys.stderr)
        sys.exit(1)
