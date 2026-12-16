"""Render and verify 12 real screen captures, local speech, authored captions, and a text transcript."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import ImageFont
import hashlib, json, os, re, subprocess, sys, wave
import imageio_ffmpeg

ROOT = Path(os.environ["OMNIS_AI_WORK"])
F = ROOT / "film"
DIST = ROOT / "dist"
DRAFT = F / "OMNIS_시연_5분.mp4"
SRT = DRAFT.with_suffix(".srt")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
SCRIPT = json.loads(Path(__file__).with_name("film30.json").read_text(encoding="utf-8"))
LENGTH = 25
IDENTITY = "개인 프로젝트 · 김경은 · OMNIS AI+ Studio 3.0"
NAMES = ("start", "brief", "document", "trend", "search", "minutes", "write")
FONT = ImageFont.truetype(r"C:\Windows\Fonts\malgun.ttf", 27)
assert len(SCRIPT) * LENGTH == 300


def ff(*args, log="error"):
    result = subprocess.run([FFMPEG, "-v", log, "-xerror", "-y", "-nostdin", *map(str, args)],
                            cwd=F, capture_output=True, check=False)
    report = result.stderr.decode("utf-8", "replace")
    if result.returncode:
        raise RuntimeError(report[-1500:])
    return report


def timecode(ms):
    return f"00:{ms // 60000:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def duration(path):
    with wave.open(str(path)) as data:
        return data.getnframes() / data.getframerate()


def textfile(name, content):
    (F / name).write_text(content, encoding="utf-8")
    return name


def overlay(file, x, y, size, color, bold=False):
    font = "malgunbd.ttf" if bold else "malgun.ttf"
    return (f"drawtext=fontfile='C\\:/Windows/Fonts/{font}':textfile={file}:expansion=none:"
            f"x={x}:y={y}:fontsize={size}:fontcolor={color}")


def prepare(n):
    key = f"{n:02d}"
    title, *sentences = SCRIPT[n - 1]
    paths = [F / "voice" / f"{key}-{j}.wav" for j in range(1, len(sentences) + 1)]
    times = [duration(path) for path in paths]
    rate = sum(times) / (LENGTH - 1.25)
    assert .84 < rate < 1.25
    inputs, filters, subs = [], [], []
    vf = [overlay(textfile(key + "-title.txt", key + "   /   " + title), 38, 886, 19, "0x86E4D5", True),
          overlay("credit.txt", "w-tw-38", 886, 17, "0xC4D8F5")]
    offset = .4
    for j, (path, sec, text) in enumerate(zip(paths, times, sentences)):
        t1 = round(offset * 1000)
        t2 = round((offset + sec / rate + .07) * 1000)
        assert FONT.getlength(text) < 1360, text
        inputs += ["-i", path]
        filters.append(f"[{j}:a]atempo={rate:.7f},aresample=48000,adelay={t1}:all=1[a{j}]")
        sub = textfile(f"{key}-{j}.txt", text)
        vf.append(overlay(sub, 36, 919, 27, "white") + f":enable='between(t,{t1/1000},{t2/1000})'")
        start = (n - 1) * LENGTH * 1000
        subs.append((start + t1, start + t2, text))
        offset += sec / rate + .11
    channels = "".join(f"[a{j}]" for j in range(len(paths)))
    filters.append(channels + f"amix=inputs={len(paths)}:normalize=0,alimiter=limit=0.93,apad,atrim=duration=25[m]")
    ff(*inputs, "-filter_complex", ";".join(filters), "-map", "[m]", "-ar", 48000, "-ac", 1, F / (key + ".wav"))
    assert duration(F / (key + ".wav")) == LENGTH
    textfile(key + ".vf", ",".join(vf))
    return subs


def narrate():
    textfile("credit.txt", IDENTITY + "     ·     가상 자료     /     자동 조작     /     속도 편집     /     합성 음성")
    subs, script = [], ["# OMNIS AI+ 5분 시연 내레이션", "", IDENTITY, "",
        "격리된 시연 환경에서 가상 사무 자료를 사용했습니다. 실제 화면 조작을 자동화하고 대기 시간을 편집했습니다. Microsoft Heami의 한국어 합성 음성을 사용했습니다.", ""]
    for n, (heading, *sentences) in enumerate(SCRIPT, 1):
        for before, after, text in prepare(n):
            subs.append(f"{len(subs)+1}\n{timecode(before)} --> {timecode(after)}\n{text}\n")
        ts = timecode((n - 1) * LENGTH * 1000)[3:8]
        script.extend([f"## {ts}  {heading}", "", " ".join(sentences), ""])
    textfile("내레이션_5분.md", "\n".join(script))
    SRT.write_text("\n".join(subs), encoding="utf-8-sig")
    textfile("audio.txt", "\n".join(f"file '{i:02d}.wav'" for i in range(1, 13)))
    print("speech + subtitles", len(subs), flush=True)


def scene(args):
    n, source, start, end, omitted = args
    name = f"{n:02d}"
    target = F / (name + ".mp4")
    seconds = end - start
    edit, offset = ["setpts=PTS-STARTPTS"], 0
    for left, right in omitted:
        if start < left < right < end:
            a, b = left - start - offset, right - start - offset
            cut = right - left
            edit.extend([f"select='not(between(t,{a:.4f},{b:.4f}))'",
                         f"setpts='PTS-if(gte(T,{b:.4f}),{cut:.4f}/TB,0)'"])
            offset += cut
    assert seconds - offset > 3.0
    dt = (LENGTH - .45) / (seconds - offset)
    edit += [f"setpts={dt:.6f}*(PTS-STARTPTS)", "fps=24", "tpad=stop_mode=clone:stop_duration=25",
             "trim=duration=25", "setsar=1", "pad=1440:972:0:0:color=0x10243D",
             "drawbox=x=26:y=786:w=224:h=58:color=0xF4F7FC:t=fill",
             overlay("account.txt", 84, 806, 15, "0x485D80", True),
             "drawbox=x=0:y=866:w=1440:h=4:color=0x294968:t=fill",
             f"drawbox=x=0:y=866:w={120*n}:h=4:color=0x52D6BC:t=fill", (F / (name + ".vf")).read_text(encoding="utf-8")]
    signature = hashlib.sha256(source.read_bytes() + (F / "credit.txt").read_bytes()
                               + str((edit, start, end, SCRIPT[n-1])).encode()).hexdigest()
    f = F / (name + ".sha")
    if not (f.exists() and target.exists() and f.read_text() == signature):
        ff("-ss", start, "-t", seconds, "-i", source, "-vf", ",".join(edit), "-an", "-c:v", "libx264",
           "-preset", "veryfast", "-threads", 3, "-crf", 20, "-pix_fmt", "yuv420p", "-frames:v", 600, target)
        f.write_text(signature, encoding="ascii")
    print("scene", n, round(seconds, 2), "edited", round(offset, 2), "MB", round(target.stat().st_size / 1e6, 2), flush=True)


def render(groups):
    textfile("account.txt", "시연 계정 가림")
    scenes = []
    for group in groups:
        data = json.loads((F / f"{group}.json").read_text(encoding="utf-8"))
        cuts = list(data["scenes"].items()) + [(None, data["end"])]
        for (n, start), (_, end) in zip(cuts, cuts[1:]):
            scenes.append((int(n), F / f"{group}.webm", start, end, data["omissions"]))
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(scene, scenes))


def verify():
    notes = ff("-i", DRAFT, "-af", "volumedetect", "-f", "null", "-", log="info")
    assert all(x in notes for x in ("Duration: 00:05:00.00", "Video: h264", "Audio: aac", "1440x972", "frame= 7200")), notes[-800:]
    samples = re.findall(r"00:(\d\d):(\d\d),(\d\d\d)", SRT.read_text(encoding="utf-8-sig"))
    times = [int(m)*60+int(s)+int(ms)/1000 for m,s,ms in samples]
    assert len(times)==120 and times == sorted(set(times)) and max(times) <= 300
    for sec in (6, 17):
        ff("-i", DRAFT, "-vf", f"select='eq(mod(n,600),{sec*24})',scale=480:324,tile=3x4",
           "-frames:v", 1, F / f"review-{sec}.png")
    report = dict(sha256=hashlib.sha256(DRAFT.read_bytes()).hexdigest(), size=DRAFT.stat().st_size, cues=60,
                  decoded=True, log=[x.strip() for x in notes.splitlines() if any(k in x for k in
                  ("Duration:","Video: h264","Audio: aac","mean_volume","max_volume","frame= 7200"))])
    textfile("video-check.json", json.dumps(report, indent=2))
    print(report, flush=True)


def finish():
    textfile("frames.txt", "\n".join(f"file '{n:02d}.mp4'" for n in range(1, 13)))
    ff("-f", "concat", "-safe", 0, "-i", "frames.txt", "-f", "concat", "-safe", 0, "-i", "audio.txt",
       "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "96k",
       "-t", 300, "-movflags", "+faststart", DRAFT)
    verify()


if __name__ == "__main__":
    flags = sys.argv[1:]
    if flags == ["publish"]:
        DIST.mkdir(exist_ok=True)
        report = json.loads((F / "video-check.json").read_text(encoding="utf-8"))
        assert report["sha256"] == hashlib.sha256(DRAFT.read_bytes()).hexdigest()
        for file in (DRAFT, SRT):
            target = DIST / file.name
            target.write_bytes(file.read_bytes())
            assert target.read_bytes() == file.read_bytes()
    elif flags == ["speech"]:
        narrate()
    elif flags == ["finish"]:
        finish()
    elif flags:
        render(flags)
    else:
        narrate()
        render(NAMES)
        finish()
