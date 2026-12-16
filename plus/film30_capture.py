"""Record isolated demo UI. All model calls are local, sequential, and explicitly submitted."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from urllib.parse import urlsplit
from time import monotonic
import os, json, sys, shutil
import imageio_ffmpeg

ORIGIN = "http://127.0.0.1:18086"
OUT = Path(os.environ["OMNIS_AI_WORK"]) / "film"
OUT.mkdir(exist_ok=True)
SIZE = dict(width=1440, height=866)
GROUPS = {1: "start", 2: "brief", 5: "document", 7: "trend", 8: "search", 10: "minutes", 11: "write"}


def limit_network(route):
    req = route.request
    if not req.url.startswith((ORIGIN + "/", "data:", "blob:")):
        return route.abort()
    path = urlsplit(req.url).path
    if path.startswith("/api/ai/plus") and req.method == "POST":
        if path not in ("/api/ai/plus", "/api/ai/plus/agent") or req.post_data_json.get("provider") != "OLLAMA":
            return route.abort()
    route.continue_()


def record(ctx, group):
    name = GROUPS[group]
    p = ctx.new_page()
    start = monotonic()
    p.set_default_timeout(11000)
    get, wait = p.get_by_test_id, p.wait_for_timeout
    scenes, calls, omissions = {}, [], []

    def now():
        return round(monotonic() - start, 3)

    def mark(scene):
        scenes[scene] = now()
        print("scene", scene, flush=True)

    def center(el, delay=450):
        el.evaluate("(el) => el.scrollIntoView({block:'center',behavior:'instant'})")
        wait(delay)

    def tap(el, after=680):
        el.hover()
        wait(440)
        el.click()
        wait(after)

    def ask(question):
        tap(get("plus-text"), 200)
        for i in range(0, len(question), 3):
            p.keyboard.insert_text(question[i:i + 3])
            wait(110)
        wait(580)

    def run(agent=True, keyboard=False):
        suffix = "/api/ai/plus" + ("/agent" if agent else "")
        button = get("office-agent-run" if agent else "plus-run")
        assert button.is_enabled()
        if not keyboard:
            button.hover()
        wait(500)
        before = now()
        with p.expect_response(lambda r: r.url == ORIGIN + suffix and r.request.method == "POST", timeout=69000) as response:
            if keyboard:
                get("office-agent-input").press("Control+Enter")
            else:
                button.click()
        result = response.value
        assert result.ok, (name, result.status)
        event = result.json()
        assert event["provider"] in ("OLLAMA", "LOCAL")
        if keyboard:
            assert result.request.post_data_json.get("previousRunId")
        after = now()
        if after - before > 1.7:
            omissions.append([before + 1.15, after - .22])
        calls.append(dict(mode=event["mode"], model=event["model"], provider=event["provider"],
                          ms=event["elapsedMs"], sources=len(event["sources"]), warning=event.get("warning")))
        print(calls[-1], flush=True)
        target = get("office-agent-answer" if agent else "plus-draft")
        target.wait_for(timeout=11000)
        assert (target.inner_text() if agent else target.input_value()).strip()
        wait(750)
        center(get("office-agent-result") if agent else target, 1550)

    def example(mode):
        center(get("office-agent-input"), 600)
        tap(get("office-agent-example-" + mode), 1400)
        assert get("office-agent-mode").input_value() == mode
        assert get("office-agent-input").input_value()
        get("office-agent-mode").hover()
        wait(1200)

    try:
        url = "/signin" if group == 1 else "/approvals/request" if group == 11 else "/ai"
        p.goto(ORIGIN + url, wait_until="domcontentloaded")
        get("plus-sample" if group == 1 else "plus-edit-request" if group == 11 else "office-agent").wait_for()
        wait(850)
        mark(group)
        if group == 1:
            wait(3200)
            tap(get("plus-sample"))
            p.wait_for_url("**/ai")
            get("office-agent").wait_for()
            wait(2700)
            assert get("plus-home").get_by_test_id("plus-provider").input_value() == "OLLAMA"
            center(get("office-agent"), 2450)
        elif group == 2:
            example("BRIEF")
            wait(1300)
            run()
            wait(1100)
            mark(3)
            citation = get("office-agent-answer").get_by_role("button").first
            center(citation, 980)
            tap(citation, 1500)
            trace = get("office-agent-trace")
            tap(trace.locator("summary"), 1200)
            center(trace, 2300)
            center(get("office-agent-followup-0"), 1200)
            mark(4)
            tap(get("office-agent-followup-0"), 1400)
            assert get("office-agent-context").is_checked()
            center(get("office-agent-input"), 2200)
            run(keyboard=True)
            center(get("office-agent-answer"), 750)
            tap(get("office-agent-new"), 1000)
        elif group == 5:
            example("DOCUMENT")
            run()
            center(get("office-agent-sources"), 2700)
            mark(6)
            center(get("office-agent-edit"), 850)
            tap(get("office-agent-edit"))
            field = get("office-agent-draft")
            field.focus()
            field.press("Control+End")
            field.press("Enter")
            p.keyboard.insert_text("인수인계 메모 · 집계 기간과 작업 단위 확인")
            wait(1550)
            tap(get("office-agent-edit"), 1700)
            with p.expect_download() as download:
                tap(get("office-agent-export"))
            download.value.save_as(OUT / "인수인계_예시.md")
            wait(1350)
        elif group == 7:
            example("TREND")
            run()
            center(get("office-agent-answer"), 2200)
            center(get("office-agent-result").locator("dl"), 2600)
        elif group == 8:
            example("SEARCH")
            run()
            center(get("office-agent-sources"), 3000)
            mark(9)
            link = get("office-agent-sources").locator("a").first
            url = link.get_attribute("href")
            assert url and url.startswith("/") and not url.startswith("//")
            wait(650)
            tap(link, 2000)
            assert p.url.startswith(ORIGIN + "/") and not p.url.endswith("/ai")
            wait(2600)
            p.mouse.wheel(0, 240)
            wait(2400)
        elif group == 10:
            center(get("plus-guide-MINUTES"), 1600)
            tap(get("plus-guide-MINUTES"))
            ask("주간 회의 메모. 프린터 교체 예산 확인, 다음 회의 전까지 계정 정리 목록 작성.")
            run(agent=False)
            wait(1900)
        elif group == 11:
            wait(1000)
            tap(get("plus-edit-request"), 850)
            ask("인쇄실 공용 프린터 사용 안내문을 목요일까지 공유해 주세요.")
            run(agent=False)
            wait(1150)
            mark(12)
            tap(get("plus-insert"), 1100)
            field = p.locator("#request-content")
            assert "목요일" in field.input_value()
            center(field, 1050)
            field.focus()
            wait(1800)
            field.select_text()
            wait(1550)
            field.press("End")
            wait(1850)
        end = now()
        p.screenshot(path=OUT / (name + "-end.png"))
        p.close()
        target = OUT / (name + ".webm")
        p.video.save_as(target)
        p.video.delete()
        payload = dict(scenes=scenes, end=end, calls=calls, omissions=omissions)
        target.with_suffix(".json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf8")
    finally:
        if not p.is_closed():
            p.close()
            p.video.delete()


def main():
    # Use the installed recorder offline without writing to the shared Playwright cache.
    recorder = OUT / "recorder" / "ffmpeg-1013" / "ffmpeg-win64.exe"
    if not recorder.exists():
        recorder.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(imageio_ffmpeg.get_ffmpeg_exe(), recorder)
    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(recorder.parents[1])
    selected = [int(a) for a in sys.argv[1:]] or list(GROUPS)
    if 1 not in selected:
        selected.insert(0, 1)
    with sync_playwright() as pw:
        exe = next((Path(os.environ["LOCALAPPDATA"]) / "ms-playwright").glob("chromium-*/chrome-win64/chrome.exe"))
        browser = pw.chromium.launch(executable_path=str(exe), headless=True, args=[
            "--disable-background-networking", "--disable-gpu", "--no-first-run",
            "--disable-component-update", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
        ])
        ctx = browser.new_context(viewport=SIZE, record_video_size=SIZE, record_video_dir=str(OUT / "raw"),
                                  service_workers="block", locale="ko-KR", timezone_id="Asia/Seoul")
        ctx.route("**/*", limit_network)
        ctx.route_web_socket("**/*", lambda ws: ws.close())
        try:
            for group in selected:
                record(ctx, group)
        finally:
            ctx.close()
            browser.close()


if __name__ == "__main__":
    main()
