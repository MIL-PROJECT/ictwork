"""Read-only service probes apart from a separate sign-in, a local agent run and sign-out."""
import http.client
from http.cookies import SimpleCookie
import json
import math
import re
import time
from urllib.parse import urlencode


class Loopback:
    """Direct loopback HTTP. Never follow redirects, use system proxies, or share browser cookies."""

    def __init__(self, runtime, listening):
        self.runtime = runtime
        self.listening = listening
        self.cookies = {}

    def request(self, service, path, data=None, form=False, timeout=12):
        if not self.listening(service):
            raise RuntimeError("service")
        port = self.runtime[service]["port"]
        client = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
        headers = {}
        body = None
        if data is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded" if form else "application/json"
            body = urlencode(data) if form else json.dumps(data)
        if service == "web":
            if self.cookies:
                headers["Cookie"] = "; ".join(f"{k}={v}" for k, v in self.cookies.items())
            if body is not None:
                headers["X-XSRF-TOKEN"] = self.cookies["XSRF-TOKEN"]
        try:
            client.request("GET" if body is None else "POST", path, body=body, headers=headers)
            res = client.getresponse()
            if res.status not in (200, 204):
                raise RuntimeError("response")
            if service == "web":
                for key, value in res.getheaders():
                    if key.lower() == "set-cookie":
                        for name, entry in SimpleCookie(value).items():
                            if name in ("JSESSIONID", "XSRF-TOKEN"):
                                if entry.value and entry["max-age"] != "0":
                                    self.cookies[name] = entry.value
                                else:
                                    self.cookies.pop(name, None)
            return res.read(16 * 1024 * 1024)
        finally:
            client.close()


def diagnose(runtime, listening, query, model, embed, demo_hash):
    client = Loopback(runtime, listening)
    rows = []
    print("OMNIS 로컬 자가진단 · 실행 중인 전용 서비스만 점검합니다.", flush=True)

    def probe(key, label, test, enabled=True):
        # Do not store or print raw exceptions, SQL, credentials, requests, vectors or responses.
        started = time.monotonic()
        state = "SKIP"
        value = None
        if enabled:
            try:
                value = test()
                state = "PASS" if value else "FAIL"
            except Exception:
                state = "FAIL"
        rows.append({"test": key, "status": state, "ms": round((time.monotonic() - started) * 1000)})
        print(f"[{state}] {label}", flush=True)
        return value

    def ui():
        page = client.request("web", "/signin").decode()
        if 'id="root"' not in page:
            return False
        for extension in ("js", "css"):
            match = re.search(r'(?:src|href)="(/assets/index-[\w-]+\.' + extension + ')"', page)
            if not match:
                return False
            asset = client.request("web", match.group(1))
            if len(asset) < 100 or asset.lstrip().startswith(b"<"):
                return False
        return True

    def models():
        result = json.loads(client.request("ollama", "/api/tags"))
        names = {item["name"].removesuffix(":latest") for item in result["models"]}
        return {model, embed} <= names

    def vector():
        result = json.loads(client.request("ollama", "/api/embed",
                            {"model": embed, "input": ["사내 문서 분류"]}, timeout=125))
        values, = result["embeddings"]
        if len(values) <= 512 or not all(math.isfinite(x) for x in values) or not any(values):
            return None
        return len(values)

    def index_size():
        # The built-in engine stores 512 float32 values. Compare against the live BGE dimension.
        sql = ("SELECT EXISTS(SELECT 1 FROM ai_chunk c JOIN ai_source s ON c.source_pk=s.id "
               f"WHERE s.status='DONE' AND OCTET_LENGTH(c.embedding)={dimension * 4}),"
               "EXISTS(SELECT 1 FROM ai_source WHERE status='PENDING'),"
               "EXISTS(SELECT 1 FROM ai_chunk WHERE OCTET_LENGTH(embedding)=2048);")
        for _ in range(16):
            found, pending, legacy = query(sql).split("\t")
            if legacy == "1" or dimension == 512:
                return False
            if found == "1":
                return True
            if pending != "1":
                return False
            time.sleep(2)
        return False

    def demo_ready():
        # Avoid failed-login counters if the built-in demo account has been edited or disabled.
        return query("SELECT EXISTS(SELECT 1 FROM account a LEFT JOIN account_security s ON s.account_id=a.id "
                     "WHERE a.login_id='bn1-co1-admin' AND a.active AND NOT a.password_change_required "
                     "AND NOT COALESCE(s.manual_locked, FALSE) AND (s.lock_until IS NULL OR s.lock_until<=NOW()) "
                     f"AND BINARY a.password_hash='{demo_hash}');") == "1"

    def login():
        client.request("web", "/api/auth/login", {"loginId": "bn1-co1-admin", "password": "Local-Demo-Init!26"}, form=True)
        me = json.loads(client.request("web", "/api/me"))
        return me["loginId"] == "bn1-co1-admin" and not me.get("passwordChangeRequired")

    def ask():
        return json.loads(client.request("web", "/api/ai/plus/agent",
                          {"text": "지난주 프린터 출력 작업은 총 몇 건인가요?", "mode": "AUTO", "provider": "OLLAMA"},
                          timeout=60))

    def cited():
        def counts(text):
            return all(re.search(r"(?<!\d)" + number + "건", text) for number in ("84", "52", "32"))
        return answer.get("mode") == "DOCUMENT" and counts(answer["draft"]) and any(
            src["href"].startswith("/department/docs?") and "프린터" in src["title"] and
            counts(src["detail"]) and f"[{number}]" in answer["draft"]
            for number, src in enumerate(answer["sources"], 1))

    db = probe("database", "전용 MySQL 및 앱 스키마", lambda: query("SELECT DATABASE(), 1;") == "ictwork\t1")
    page = probe("ui", "로그인 화면과 JavaScript, CSS", ui)
    installed = probe("models", "Qwen과 BGE 모델 목록", models)
    dimension = probe("embed", "BGE 임베딩 생성", vector, installed)
    probe("index", "완료된 색인에 동일 차원의 벡터 존재", index_size, db and dimension)
    ready = probe("demo", "체험 계정 사용 가능", demo_ready, db)
    logged_in = probe("login", "독립 세션 로그인", login, page and ready)
    try:
        answer = probe("agent", "로컬 에이전트 요청", ask, logged_in)
        probe("citation", "문서 원문과 답변의 52건 + 32건 = 84건", cited, answer)
        probe("generation", "실제 Qwen 근거 선택", lambda: answer["provider"] == "OLLAMA" and
              answer["model"] == model and not answer.get("warning"), answer)
    finally:
        probe("logout", "진단 세션 종료",
              lambda: client.request("web", "/api/auth/logout", {}, form=True) == b"",
              "JSESSIONID" in client.cookies)

    return {"checkedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "ok": all(row["status"] == "PASS" for row in rows), "checks": rows}
