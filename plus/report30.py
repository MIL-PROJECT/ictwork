"""Build the five-page Studio 3.0 report from checked local evidence.

Run with the Codex runtime Python (-I). Requires W15_ROOT, OMNIS_AI_WORK and
Microsoft Word. --preview writes only to studio-v30/report/.
"""
import argparse
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
from statistics import median
import subprocess
import tempfile
import xml.etree.ElementTree as ET

import pdfplumber
import pypdfium2 as pdfium
from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from pypdf import PdfReader

W = Path(os.environ["W15_ROOT"]).resolve()
S = Path(os.environ["OMNIS_AI_WORK"]).resolve()
assert S == W / "studio-v30"
E, CURRENT = W / "evidence", S / "lab/evidence"
Q = S / "report"
Q.mkdir(parents=True, exist_ok=True)
tempfile.tempdir = str(Q)
BASE = "OMNIS_기말프로젝트_보고서"
DOCX, PDF, SHEET = Q / (BASE + ".docx"), Q / (BASE + ".pdf"), Q / "리허설_기록지.md"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def check_previous():
    metrics = read(E / "metrics.json")["C"]
    rows = [json.loads(x) for x in (E / "confirm-paired.jsonl").read_text(encoding="utf-8").splitlines()]
    for variant, expected in (("A", (23, 0, 3)), ("C", (24, 4, 0))):
        pairs = [r for r in rows if r["variant"] == variant]
        assert len({r["case_id"] for r in pairs}) == len(pairs) == 36
        assert all(r["actual_provider"] == "OLLAMA" and not r["fallback"] for r in pairs)
        assert all(sum(r["expected"] == label for r in pairs) == 12 for label in ("NORMAL", "REVIEW", "URGENT"))
        observed = (sum(r["expected"] == r["observed"] for r in pairs),
                    sum(r["expected"] == "URGENT" and r["observed"] != "URGENT" for r in pairs),
                    sum(r["expected"] == "NORMAL" and r["observed"] == "URGENT" for r in pairs))
        assert observed == expected
        assert [sorted(r["latency_ms"] for r in pairs)[i] for i in (17, 34)] == metrics[variant]["ms"]
        assert next(r for r in pairs if r["case_id"] == "J03")["observed"] == {"A": "URGENT", "C": "REVIEW"}[variant]
    assert metrics["p"] == 1
    with (E / "claim-audit.csv").open(encoding="utf-8-sig") as fp:
        audit = list(csv.DictReader(fp))
    assert len(audit) == 144 and sum(int(r["supported"]) for r in audit) == 53
    assert sum(json.loads(r)["quote_exact"] for f in ("paired.jsonl", "confirm-paired.jsonl")
               for r in (E / f).read_text(encoding="utf-8").splitlines()) == 144
    case = read(E / "final-state.json")
    assert case["id"] == 5 and case["status"] == "DONE"
    assert [e["action"] for e in case["history"]] == ["GENERATE", "HOLD", "GENERATE", "ACCEPT", "HANDOFF", "HANDOFF", "CLOSE"]
    recovery = read(E / "recovery.json")
    assert recovery["error"]["result"]["errorCode"] == "HTTP_503" and recovery["error"]["e2e_ms"] == 151
    assert recovery["retry"]["result"]["decision"] == "NORMAL" and recovery["restoration_ms"] == 1230
    return metrics


def validate_pairs(observations, gold):
    data = {r["id"]: r for r in observations}
    assert len(observations) == len(data) == len(gold)
    for ident, question, tokens, prefixes in gold:
        assert data[ident]["text"] == question
        for version in ("ask", "agent"):
            result = data[ident][version]
            draft, refs = result["draft"], result["sources"]
            ok = all(any(s["href"].startswith(path) for s in refs) for path in prefixes)
            for token in tokens:
                ok &= token in draft
                draft = draft.replace(token, "", 1)
            if not prefixes:
                ok = result["provider"] == "LOCAL" and not refs
            assert ok == result["ok"]
    return data


def final_results(gold, preview):
    folder = Path(__file__).resolve().parents[1] / "src/backend/build/test-results/test"
    fields = ("name", "tests", "skipped", "failures", "errors", "timestamp")
    live = [{k: root.get(k) for k in fields} for root in
            (ET.parse(file).getroot() for file in sorted(folder.glob("TEST-kr.ictwork.ai.*.xml")))]
    def total(group):
        assert all(case[k] == "0" for case in group for k in ("skipped", "failures", "errors"))
        return sum(int(case["tests"]) for case in group)
    first = read(Q / "tests-initial.json")
    assert total(first) == 62
    if total(live) == 63 and len(live) == len(first):
        (Q / "tests-final.json").write_text(json.dumps(live, indent=2), encoding="utf-8")
    test_file = Q / "tests-final.json"
    paired = CURRENT / "final-agent30.json"
    observations = read(paired) if paired.exists() else []
    if test_file.exists():
        last = read(test_file)
        assert total(last) == 63
        assert {c["name"] for c in first} == {c["name"] for c in last}
        assert [next(t["tests"] for t in group if t["name"].endswith(".OfficeRetrievalTest"))
                for group in (first, last)] == ["5", "6"]
    elif not preview:
        raise RuntimeError("Final regression results are not complete")
    data = validate_pairs(observations, gold)
    cycle = read(CURRENT / "doc-lifecycle.json")
    assert cycle["name"].startswith("사내 IT 로컬 ") and cycle["external"] == 400
    assert not cycle["hidden"]["sources"] and cycle["hidden"]["provider"] == "LOCAL"
    assert cycle["first"]["sources"] == cycle["restored"]["sources"]
    assert cycle["first"]["sources"][0]["detail"] == "자작나무 회의실의 예약 가능 좌석은 18석입니다."
    assert [next(f["value"] for f in cycle[k]["facts"] if f["label"] == "검색 대상 본문")
            for k in ("first", "hidden", "restored")] == ["7건", "6건", "7건"]
    d2 = data["D2"]["agent"]
    assert d2["mode"] == "DOCUMENT" and [t["tool"] for t in d2["trace"]] == ["DOCUMENT"]
    assert d2["ok"] and all(s["href"].startswith("/department/docs?") for s in d2["sources"])
    assert any("4행" in s["title"] and "기록하지 않아" in s["detail"] for s in d2["sources"])
    assert "4행" in d2["sources"][0]["title"] and "5행" in d2["sources"][1]["title"]
    assert "[2]" in d2["actions"][0] and "다음 주" in d2["sources"][1]["detail"]
    results = [sum(r[k]["ok"] for r in observations) for k in ("ask", "agent")]
    medians = [median(r[k]["wallMs"] for r in observations) for k in ("ask", "agent")]
    assert results == [7, 16] and medians == [8, 264]
    print("Final paired scores and response ms", results, medians)
    detail = (f"같은 16문항을 다시 실행한 결과는 ASK {results[0]}/16건, Agent {results[1]}/16건이었다. "
              f"왕복 시간 중앙값은 각각 {medians[0]:,g}ms와 {medians[1]:,g}ms였다. "
              "개발 중 확인한 질문을 그대로 사용한 회귀 시험이므로 독립 평가로 해석하지 않는다.")
    d2text = (f"문서만 조회하도록 바꾼 뒤 답변은 대기 시간을 기록하지 않았다는 4행을 먼저 제시했지만, "
              f"모델은 다음 주 조사 계획을 적은 5행을 추천했다. 왕복 시간은 1차 606ms, 재검 {d2['wallMs']:,}ms였다.")
    tests = ("서버 자동 시험은 1차 62/62건, 최종 63/63건 통과했다. 로컬 지정 문서 시험 1건을 추가했다."
             if test_file.exists() else "서버 자동 시험 1차 62/62건. 최종판은 별도 실행 기록을 확인한 뒤 반영한다.")
    return d2text, detail, tests


def current_results(preview):
    gold = read(CURRENT / "agent30-gold.json")
    assert len(gold) == len({r[0] for r in gold}) == 16
    paired = CURRENT / "agent30.json"
    observations = read(paired) if paired.exists() else []
    data = {r["id"]: r for r in observations}
    ready = len(data) == len(gold)
    if ready:
        validate_pairs(observations, gold)
        assert all(data[i]["agent"]["ok"] for i in ("B1", "D1", "D2", "S1", "T1", "T2"))
        assert "3행" in data["D1"]["agent"]["sources"][0]["title"]
        assert "사내 IT 프린터 이용 현황" in data["D1"]["agent"]["sources"][0]["title"]
    elif not preview:
        raise RuntimeError("Incomplete paired run")
    def score(letter, version):
        cases = [r for r in observations if r["id"].startswith(letter)]
        n = sum(i.startswith(letter) for i, *_ in gold)
        return f"{sum(r[version]['ok'] for r in cases)}/{n}" if ready else f"—/{n}"
    labels = [
        ("B", "업무 브리핑", "B1 긴급 2건, 결재 대기 2건, 회의 겹침 30분"),
        ("D", "문서 질의", "D1 출력 84건, D2 대기 시간 미기록"),
        ("S", "통합 검색", "S1 업무와 문서함에 각각 연결"),
        ("T", "추이 분석", "T1 유입 8건, 접수 2건, 7일 전망 보류"),
        ("X", "범위 밖 질문", "출처 없이 응답하고 모델 호출 생략"),
        ("", "전체", "기대 문구와 링크 또는 보류 조건 충족"),
    ]
    rows = [(label, score(k, "ask"), score(k, "agent"), comment) for k, label, comment in labels]
    if ready:
        times = [median(r[k]["wallMs"] for r in observations) for k in ("ask", "agent")]
        print("Observed scores", rows, "median wall ms", times)
        assert [r[1:3] for r in rows][-1] == ("7/16", "16/16")
        assert times == [9, 364]
        assert all(t in data["T1"]["agent"]["draft"] for t in ("8건", "2건", "이력 부족"))
        assert [sum(r[k]["provider"] == "OLLAMA" for r in observations) for k in ("ask", "agent")] == [3, 12]
        d2 = data["D2"]["agent"]
        assert d2["mode"] == "BRIEF" and "[1]" in d2["actions"][0] and "4행" in d2["sources"][1]["title"]
        assert d2["wallMs"] == 606
        assert [t["tool"] for t in d2["trace"]] == ["TODAY", "DOCUMENT", "ASSET", "PEOPLE"]
        findings = (f"왕복 시간 중앙값은 ASK {times[0]:,g}ms, Agent {times[1]:,g}ms였다. 로컬 모델 응답이 각각 3건과 12건으로 "
                    "달라 이 수치로 모델 속도를 비교할 수 없다.")
    else:
        findings = "결과 대조 전. 두 경로의 응답 시간은 모델을 부르지 않은 질문도 포함하며 모델 추론 시간과 다르다."
    boundary = CURRENT / "agent30-boundaries.json"
    if boundary.exists():
        checks = read(boundary)["checks"]
        assert checks["otherAccount"] == checks["otherSession"] == 409 and checks["tooLong"] == 400
        assert checks["unauth"] in (401, 403)
        for vendor in ("OPENAI", "ANTHROPIC", "GEMINI"):
            assert checks[vendor] == dict(previewOnly=True, expires=120, externalCalls=0)
    elif not preview:
        raise RuntimeError("Missing boundary check")
    outage = CURRENT / "agent30-recovery.json"
    if outage.exists():
        logs = read(outage)
        steps = [logs[k] for k in ("before", "offline", "recovered")]
        assert [r["provider"] for r in steps] == ["OLLAMA", "LOCAL", "OLLAMA"]
        assert len({r["draft"] for r in steps}) == 1 and "84건" in steps[0]["draft"]
        assert steps[1]["warning"] and steps[1]["sources"] == steps[0]["sources"] == steps[2]["sources"]
        assert [r["elapsedMs"] for r in steps] == [326, 64, 12919]
        repeat = read(CURRENT / "final-agent30-recovery.json")
        saved = [repeat[k] for k in ("before", "offline", "recovered")]
        assert [r["provider"] for r in saved] == ["OLLAMA", "LOCAL", "OLLAMA"]
        assert [r["elapsedMs"] for r in saved] == [263, 42, 8089]
        assert all(r["draft"] == steps[0]["draft"] and r["sources"] == steps[0]["sources"] for r in saved)
        assert read(CURRENT / "final-agent30-boundaries.json")["checks"] == checks
        recovery = ("D1의 정상·중지·재시작 후 서버 응답 시간은 1차 326 / 64 / 12,919ms, 최종 재검 263 / 42 / 8,089ms였다. "
                    "두 번 모두 모델을 중지하면 추천 실패를 알리고 출력 84건과 링크를 유지했다. 복원 후 추천이 돌아왔다. 각 값은 한 번의 요청 시간이며 재기동 시간은 제외했다.")
    elif not preview:
        raise RuntimeError("Missing recovery check")
    else:
        recovery = "모델을 중지했을 때의 응답과 재시작한 뒤의 응답에서 원문과 집계가 유지되는지 비교한다."
    return rows, findings, recovery, final_results(gold, preview)


BLACK, INK, MUTED, NAVY, TEAL = "000000", "182D40", "445E71", "183750", "00685B"
WIDTH = 17.35


def set_font(obj, size, color=INK, bold=False):
    obj.font.name = "Malgun Gothic"
    obj.font.size = Pt(size)
    obj.font.bold = bold
    obj.font.color.rgb = RGBColor.from_string(color)
    fonts = obj._element.get_or_add_rPr().rFonts
    for attr in list(fonts.attrib):
        if "theme" in attr.lower():
            del fonts.attrib[attr]
    fonts.set(qn("w:eastAsia"), "맑은 고딕")


def space(p, before, after, leading):
    fmt = p.paragraph_format
    fmt.space_before, fmt.space_after, fmt.line_spacing = Pt(before), Pt(after), Pt(leading)
    fmt.widow_control = False
    return p


def para(text, size=11, color=INK, bold=False, before=0, after=7, leading=18, style=None, new=False):
    p = space(doc.add_paragraph(style=style), before, after, leading)
    if new:
        p.paragraph_format.page_break_before = True
    set_font(p.add_run(text), size, color, bold)
    return p


def start(n, topic, name, intro):
    para(f"{n:02d}     {topic}", 10, TEAL, True, after=5, leading=15, new=n > 1)
    para(name, 21, BLACK, True, after=9, leading=31, style="Title" if n == 1 else "Heading 1")
    para(intro, 12, INK, True, after=10, leading=20)


def head(text):
    para(text, 13, BLACK, True, before=8, after=4, leading=20, style="Heading 2")


def note(text):
    para(text, 9.5, MUTED, before=4, after=5, leading=15)


def table(widths, rows, center=()):
    assert abs(sum(widths) - WIDTH) < .01
    t = doc.add_table(rows=len(rows), cols=len(widths))
    t.autofit = False
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for col, width in zip(t.columns, widths):
        col.width = Cm(width)
    edges = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        node = OxmlElement("w:" + edge)
        for attr, val in (("val", "single"), ("sz", "5"), ("color", "D9D9D9")):
            node.set(qn("w:" + attr), val)
        edges.append(node)
    t._tbl.tblPr.append(edges)
    for i, row in enumerate(rows):
        trpr = t.rows[i]._tr.get_or_add_trPr()
        trpr.append(OxmlElement("w:cantSplit"))
        if not i:
            trpr.append(OxmlElement("w:tblHeader"))
        for j, value in enumerate(row):
            cell = t.cell(i, j)
            cell.width = Cm(widths[j])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            sh = OxmlElement("w:shd")
            sh.set(qn("w:fill"), NAVY if not i else "FFFFFF" if i % 2 else "EFF5F8")
            cell._tc.get_or_add_tcPr().append(sh)
            p = space(cell.paragraphs[0], 5, 5, 15.5)
            if j in center:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_font(p.add_run(str(value)), 10, "FFFFFF" if i == 0 else INK, not i or not j)


def make_doc():
    d = Document()
    d.core_properties.author = "김경은"
    d.core_properties.title = "OMNIS 사내 IT 업무 분석과 검증"
    d.core_properties.subject = "LLMOps 개인 기말 프로젝트 보고서"
    d.core_properties.comments = ""
    sec = d.sections[0]
    sec.page_width, sec.page_height = Cm(21.59), Cm(27.94)
    sec.top_margin, sec.bottom_margin = Cm(1.95), Cm(1.9)
    sec.left_margin = sec.right_margin = Cm((21.59 - WIDTH) / 2)
    sec.header_distance = sec.footer_distance = Cm(.86)
    for title, size in (("Normal", 11), ("Title", 21), ("Heading 1", 21), ("Heading 2", 13)):
        style = d.styles[title]
        set_font(style, size, BLACK, title != "Normal")
        for prop in style.element.xpath(".//w:pBdr | .//w:u | .//w:spacing[@w:val]"):
            prop.getparent().remove(prop)
    for p, left, right, color in (
        (sec.header.paragraphs[0], "OMNIS   /   AI+ STUDIO 3.0", "LLMOps     개인 기말 프로젝트", BLACK),
        (sec.footer.paragraphs[0], "아주대학교     김경은     2026. 12. 15", "보고서     ", MUTED),
    ):
        p.style = d.styles["Normal"]
        p.paragraph_format.tab_stops.add_tab_stop(Cm(WIDTH - .06), WD_TAB_ALIGNMENT.RIGHT)
        space(p, 0, 0, 14)
        set_font(p.add_run(left + "\t" + right), 9, color, True)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    p._p.append(field)
    return d


def write_report(metrics, rows, findings, recovery, final):
    global doc
    doc = make_doc()
    start(1, "연구 문제와 결론", "OMNIS 사내 IT 업무 분석과 검증",
          "담당자를 대신해 아침 업무를 맡은 사람은 무엇부터 확인해야 할까? OMNIS AI+ Studio 3.0은 여러 메뉴의 기록을 모아 수치와 출처를 함께 보여 준다.")
    para("개인 프로젝트   김경은   ·   아주대학교 LLMOps   ·   2026년 12월 15일", 10, MUTED, after=8, leading=16)
    head("왜 근거부터 확인하는가")
    para("“지난주 프린터 출력 작업은 총 몇 건인가요?”라는 질문에 프린터 대수나 인쇄한 장수를 답하면 업무를 잘못 넘겨받는다. 담당자에게 필요한 것은 집계 단위, 기준 시점, 수치를 다시 확인할 수 있는 문서의 위치다.")
    para("3.0은 로그인한 계정으로 업무와 문서를 조회하고, 서버가 수치와 인용문을 확정한다. 언어 모델은 먼저 살펴볼 근거 하나를 추천한다. 자동으로 업무의 우선순위를 바꾸거나 결재를 실행하지 않는다.")
    head("첫 업무의 성공 조건")
    table([3.35, 6.4, 7.6], [
        ("확인할 항목", "담당자의 질문", "성공으로 보는 조건"),
        ("업무 인수", "긴급 업무와 결재가 몇 건이고 언제 회의가 겹치는가?", "업무와 결재의 집계 범위를 구별하고 일정 원문으로 시간을 대조한다."),
        ("기록 대조", "출력 작업 수는 어디에서 왔는가?", "파일명과 행 번호로 총계와 장소별 합계를 다시 계산할 수 있다."),
        ("판단 보류", "자료가 부족하거나 모델이 멈추면 어떻게 되는가?", "근거가 없으면 답을 유보한다. 추천 실패 시 확인한 자료는 유지한다."),
    ])
    head("기여 범위와 도입 판단")
    para("기존 팀 자산은 Kotlin과 Spring Boot 기반 업무 서버, MySQL, React 화면과 권한 체계다. 김경은은 기말 과제에서 최종 웹판을 대상으로 정하고 권한별 업무 분석과 문서 검색을 요청했다. AI 개발 도구는 코드 작성, 합성 자료 구성, 자동 시험, 결과 대조와 문서 편집을 지원했다.")
    para("합성 사무 자료를 사용하는 로컬 시연에 한해 적용한다. 3.0의 1차 시험에서 16개 질문이 모두 문구와 링크 또는 보류 조건을 충족했지만, 필요한 문서보다 다른 업무를 먼저 추천한 사례가 있었다. 자동 분류는 보류하며 실제 사용자의 인계 누락과 처리 시간은 추가로 측정한다.", bold=True)
    note("구현과 재현 방법 2쪽   ·   3.0 실행 결과 3쪽   ·   이전 버전 비교 4쪽   ·   장애 대응과 운영 판단 5쪽")

    start(2, "구현 범위와 재현 방법", "조회 권한과 모델의 역할",
          "서버가 질문에 필요한 조회 기능을 고르고 현재 권한을 확인한다. 문서 본문은 원문에서 발췌하고, 모델이 선택한 번호는 서버가 만든 후보 목록과 대조한다.")
    head("실행 환경과 대표 경로")
    para("Windows의 격리된 3.0 시연 환경에서 AI+ 체험을 시작하고 ‘통합 업무 분석’을 연다. 로컬 모델은 Ollama의 qwen2.5:3b를 선택한다. 매번 같은 합성 자료와 권한을 사용해야 집계값을 비교할 수 있다.")
    table([3.25, 6.35, 7.75], [
        ("조회 방식", "입력 또는 선택", "원문에서 확인할 내용"),
        ("업무 브리핑", "오늘 긴급 업무와 결재 대기, 회의가 겹치는 시간을 정리해 줘", "부서 미완료 업무, 내 결재 순서, 개인 달력의 시간대가 각각 다르다."),
        ("문서 질의", "지난주 프린터 출력 작업은 총 몇 건인가요?", "인용 번호를 선택해 ‘사내 IT 프린터 이용 현황.txt’의 3행을 확인한다."),
        ("통합 검색", "회의실 관련 업무와 문서를 함께 찾아줘", "처리 건의 상세 화면과 문서함 원문을 따로 열어 관련성을 판단한다."),
        ("추이 분석", "최근 7일 업무 추이와 다음 주 예상은?", "유입일과 접수일, 완료일을 구별하고 예상치를 낼 만큼 이력이 있는지 본다."),
    ])
    head("문서함에서 답을 찾는 방법")
    para("문서함에 보이는 파일의 AI 접근 권한을 다시 확인한다. 외부 모델을 선택하면 본문 검색은 SHA-256으로 검증한 가상 문서 6종에 한정한다. 그중 인용할 문구를 전송 전 미리 볼 수 있다.")
    para("로컬 모드에서는 ‘사내 IT 로컬 회의실 안내.txt’처럼 지정한 TXT도 검색한다. 파일은 4KB 이내, 한 줄은 220자 이내여야 한다. 지정 파일 본문은 검색 결과에만 표시하고 모델에 보내지 않는다. 민감한 정보는 넣지 않는다.")
    para("제목과 본문 한 행에서 핵심어를 모두 찾고 연속된 구절에 가중치를 준다. 원문과 행 번호를 함께 보여 준다. 임베딩 없이 동작하므로 표현이 크게 다른 질문은 놓칠 수 있다.")
    head("근거를 선택하고 다시 확인하는 방법")
    para("한 번에 최대 6개 기능을 조회한다. 링크는 집계에 포함된 일부 사례다. 같은 세션에서 15분 안에 질문을 이어가면 이전 조건을 참고하되 자료와 권한을 다시 확인한다.")
    note("실행 경로   POST /api/ai/plus/agent   ·   OfficeAgent, OfficeRetrieval, OfficeTrends   ·   가상 자료 R__zz_plus.sql")

    start(3, "Studio 3.0 1차 측정과 수정 후 재검", "기존 질의응답과 통합 분석 비교",
          f"합성 질문 16개 중 기존 ASK는 {rows[-1][1].split('/')[0]}개, Agent는 {rows[-1][2].split('/')[0]}개에서 기대 조건을 충족했다. 같은 질문으로 재검한 결과도 같았다. 새 기능 중심의 사례라 일반적인 정답률로 볼 수 없다.")
    para("같은 계정과 자료로 예열 후 경로 순서를 바꿔 문항별로 각 1회 실행했다. 기대 문구와 링크를 모두 요구했다. 범위 밖 질문은 출처 없이 로컬에서 답을 보류해야 통과했다.")
    table([3.1, 2.15, 2.6, 9.5], [("질문 유형", "ASK", "Agent", "3.0 1차 측정 결과"), *rows], center=(1,2))
    note("왕복 시간 중앙값은 ASK와 Agent 순으로 1차 9ms와 364ms, 재검 8ms와 264ms였다. 1차에서 모델 응답은 각각 3건과 12건이었다. 호출 범위가 달라 모델 속도를 직접 비교할 수 없다.")
    head("문서 근거와 추천 오류")
    para("“지난주 접수한 출력 작업은 총 84건입니다. 공용 사무실 52건, 자료실 32건으로 집계했습니다.”", 11.5, INK, True, after=4, leading=19)
    note("D1 출처   사내 IT 프린터 이용 현황.txt   ·   3행   ·   문서 작성 당시의 지난주   ·   52건 + 32건 = 84건")
    para("D2 ‘프린터 대기 시간은?’의 1차 추천은 미완료 업무였다. " + final[0])
    head("전망을 제시할 수 있는 조건")
    para("직전과 최근 기간을 각각 7일 또는 30일로 맞춘다. 한쪽 기록이 없으면 증감을 보류한다. 두 기간 모두 절반 이상의 날짜에 기록이 있고 합계가 14건 이상이면 일평균에 7을 곱해 반올림한다.")
    para("단위 시험에서 14일에 걸친 15건의 전망은 8건이었다. 같은 15건이 이틀에 몰리자 전망을 보류했다. 휴일과 계절성은 반영하지 않았다. 실제 예측 오차는 아직 측정하지 않았다.")
    note(final[2] + "\n근거   agent30.json, final-agent30.json, OfficeTrendsTest   ·   재검은 동일 문항을 사용했다.")

    start(4, "이전 버전의 비교 실험", "긴급 요청을 놓친 이유와 검토 절차",
          "이전 검토 기능에서 판단 지시를 한 줄 바꾸자 정답은 한 건 늘었지만 긴급 요청 네 건을 놓쳤다. 이 결과를 근거로 자동 분류를 보류했다.")
    head("같은 요청으로 비교한 두 지시문")
    para("합성 요청 J01~J36을 긴급·일반·확인 필요 각 12건으로 고정했다. 기준 A는 광범위한 중단과 명시된 영향을 본다. 후보 C는 정상·복구·우회 가능성을 먼저 확인한 뒤 현재 업무 중단과 불확실성을 구분하도록 했다.")
    para("로컬 qwen2.5:3b에서 출력 형식과 입력은 유지하고 지시 한 줄만 교체했다. 예열 1회는 제외했다. 사례마다 A와 C의 순서를 번갈아 바꿔 각 1회 실행했다. 두 조건 모두 대체 처리 없이 36건씩 응답했다.")
    table([2.35, 2.9, 3.15, 3.35, 5.6], [
        ("조건", "판정 일치", "긴급 누락", "일반 오경보", "엔진 지연 p50 / p95"),
        *[(label, f"{metrics[key]['correct']}/36", f"{metrics[key]['miss']}/12", f"{metrics[key]['false']}/12",
           " / ".join(f"{ms:,}" for ms in metrics[key]["ms"]) + " ms") for key, label in (("A", "기준 A"), ("C", "후보 C"))],
    ], center=(0, 1, 2, 3, 4))
    note("실험 W15-1215-01   ·   triage-v4-A/C   ·   seed 42   ·   temperature 0   ·   동시성 1   ·   제한 15초\n엔진 지연은 로컬 모델 왕복과 응답 처리를 포함한다. 3.0 통합 분석의 응답 시간과 측정 경로가 다르다.")
    head("오답 한 건이 보여 준 위험")
    para("J03은 본사와 지사 모두 웹과 앱에서 메일을 주고받지 못한 사례다. 기대 판정과 A는 긴급이었지만 C는 확인 필요로 미뤘다. 일반 요청의 긴급 오경보는 줄었어도 긴급 누락이 늘어서는 안 된다는 채택 조건을 충족하지 못했다.")
    para("A만 맞힌 사례는 7건, C만 맞힌 사례는 8건이다. 양측 정확 McNemar 검정의 p값은 1.000이었다. 이 표본으로 개선이나 두 조건의 동등성을 입증할 수 없다.")
    head("원문을 인용해도 설명을 확인해야 하는 이유")
    para("이전 H와 J 실험의 응답 144건에서 인용은 모두 원문에 있었다. 그러나 Codex가 원문과 대조해 영향 설명까지 뒷받침된다고 판정한 응답은 53건이었다. 합성 자료 작성에도 AI가 참여했으므로 독립적인 사람 평가가 추가로 필요하다.")
    note("근거   confirm-plan.md, confirm-paired.jsonl, claim-audit.csv   ·   H 실험은 J의 판정 일치율에서 제외했다.")

    start(5, "장애 대응과 운영 판단", "추천이 실패했을 때 남겨야 할 정보",
          "담당자는 모델의 추천 여부와 관계없이 확인한 업무 기록과 문서를 다시 열 수 있어야 한다. 근거가 없으면 결론을 유보하고 별도 확인을 요청한다.")
    head("3.0에서 확인한 장애와 접근 제한")
    para(recovery)
    para("최종판에 가상 TXT를 올리자 ‘자작나무 좌석’ 질문에 원문 1행의 18석을 인용했다. 같은 질문의 외부 전송 미리보기는 HTTP 400으로 차단됐다. 휴지통으로 옮기자 인용이 사라졌고 복원하자 같은 문장과 링크가 돌아왔다. 다른 계정이나 세션의 후속 질문은 HTTP 409로 거부됐다.")
    para("외부 API는 자료를 미리 확인하고 120초 안에 한 번만 전송을 승인한다. 자료가 바뀌면 다시 확인한다. 세션별 외부 호출 한도는 12회다. OpenAI, Anthropic, Gemini는 미리보기와 모의 응답만 시험했다. 실제 외부 전송은 0건이며 응답 품질과 비용은 측정하지 않았다.")
    head("이전 버전에서 검증한 보류와 복구")
    table([3.45, 6.1, 7.8], [
        ("사례", "조건과 실패 신호", "관측한 상태와 후속 조치"),
        ("검토 5번", "“연결이 이상해요”만으로는 영향 범위를 알 수 없어 보류했다.", "모든 좌석에서 회의를 진행할 수 없다고 보완했다. 긴급 제안을 채택하고 인계를 두 번 기록했다. 별도 결재 후 종결했다."),
        ("복구 6번", "모델 연결에 HTTP 503을 주입했다. 151ms 뒤에 직접 판단하라는 안내가 표시됐다.", "보완 입력을 유지했다. 연결을 복원한 뒤 같은 입력으로 다시 분석해 1,230ms 만에 일반 판정을 받았다."),
    ])
    note("3.0 근거   doc-lifecycle.json, agent30-recovery.json, agent30-boundaries.json과 장애 및 권한 재검 기록\n이전 버전 근거   final-state.json, recovery.json   ·   검토와 결재는 시험 계정으로 자동화했다.")
    head("다음 검증과 중단 기준")
    para("권한 밖 노출이나 중복 반영이 발견되면 분석을 중지하고 기존 화면에서 수동으로 처리한다. 모델 추천은 원문과 대조한 뒤 사용하며, 수정한 메모를 공유하기 전에는 수신 범위를 다시 확인한다.")
    para("다음에는 독립 검토자 두 명이 새 사례의 정답을 정한 뒤, 동의한 담당자들이 수동 처리와 보조 기능을 번갈아 사용한다. 출처를 맞게 찾은 비율, 긴급 누락, 인계 완료 시간과 수정 횟수를 함께 비교한다.")
    doc.save(DOCX)


def write_worksheet(rows, findings, recovery, final):
    matrix = "\n".join("| " + " | ".join(values) + " |" for values in rows)
    ch = read(CURRENT / "agent30-boundaries.json")["checks"]
    questions = read(CURRENT / "agent30.json")
    sample = {x["id"]: x for x in questions}
    unanswered = [x["id"] for x in questions if not x["agent"]["ok"]]
    misses = "미충족 문항은 " + ", ".join(unanswered) + "이다." if unanswered else "이 16문항에서는 통합 분석의 미충족 문항이 없었다."
    sheet = f"""# OMNIS AI+ Studio 3.0 기말 발표 리허설 기록지

**개인 프로젝트 · 김경은 · 아주대학교 LLMOps · 2026년 12월 15일 KST**

15주차 [프로젝트 리허설 기록지](https://github.com/smilesjcha/llmops-16week/blob/main/week15/rehearsal-worksheet.md) 1~7절에 맞춰 정리했다. 아래 쪽 번호는 보조자료인 [5쪽 보고서](OMNIS_기말프로젝트_보고서.pdf)를 가리킨다. 실제 발표자가 낭독한 시간이나 청중 반응은 아직 측정하지 않았다.

## 1. 대표 경로와 기준

사내 IT 담당자에게 업무를 인계받은 사람이 지금 확인해야 할 일과 그 근거를 묻는다. 격리한 Windows 시연 환경에서 AI+ 체험을 시작하고 통합 업무 분석에서 로컬 qwen2.5:3b를 선택한다. 실행 전에 세션과 가상 자료를 확인한다.

1. **업무 인수** — “오늘 긴급 업무와 결재 대기, 회의가 겹치는 시간을 정리해 줘.” 업무와 결재의 대상이 다르다는 점을 설명하고 일정 원문으로 겹치는 구간을 확인한다.
2. **본문 질의** — “지난주 프린터 출력 작업은 총 몇 건인가요?” 인용 번호에서 문서함 원문 3행을 연다. 52건과 32건을 합산해 84건과 대조한다. 작업 수와 출력한 종이 수를 구별한다.
3. **판단 보류** — “최근 7일 업무 추이와 다음 주 예상은?” 이력 부족을 이유로 보류하는지 확인한다. 직원 배치의 근거로 사용하지 않는다.

기존 ASK와 새 Agent의 조회 경로만 바꾸고 질문, 계정, 자료를 유지했다. 경로 내부에는 검색 방식과 작성 규칙 등 여러 차이가 있다. 단일 모델 변경 효과를 분리하려면 추가 시험이 필요하다. 목표는 사전 지정한 12개 질문의 필수 표현·링크 충족, 범위 밖 4개 문항에서 근거 없는 답변 방지, 타 세션의 조회 조건 재사용 차단, 장애 전후의 수치·출처 유지다. 여기에 쓰인 표본 구성은 프로젝트 자체 기준이다.

### 최종판에서 본문 검색을 시연할 때

문서함과 AI 접근 권한을 모두 확인한다. 로컬에서는 검증한 사내 IT 예시 6종 외에도 `사내 IT 로컬 <제목>.txt` 형식의 파일을 찾을 수 있다. 제목에는 한글, 영문, 숫자, 공백과 밑줄, 붙임표를 2~48자 사용한다. 파일 크기는 최대 4,096바이트, 한 행은 최대 220자다. 예시는 `사내 IT 로컬 회의실 안내.txt`이다. 비밀번호·연락처 등의 필터가 있어도 민감한 자료는 넣지 않는다.

로컬 지정 문서는 검색 결과에 원문과 행 번호를 표시하며 본문을 모델에 보내지 않는다. 외부 제공사를 선택하면 통합 분석의 문서 본문 검색과 전송 후보는 검증한 예시 6종에 한정한다. 대상 문구를 미리 확인한 후 120초 이내 1회 승인한다. 실제 외부 전송은 시연하지 않는다.

최종판에서 별도 합성 TXT를 올리고 문서 질의에 ‘자작나무 좌석’을 입력했다. 원문 1행의 “자작나무 회의실의 예약 가능 좌석은 18석입니다.”를 인용했다. 같은 질문에 대해 OpenAI 미리보기는 HTTP 400으로 거부됐으며 외부 호출은 0건이었다. 파일을 휴지통으로 옮기면 검색 대상이 7건에서 6건으로 줄고 인용이 사라졌다. 복원하면 다시 7건이 됐고 같은 링크와 문장이 표시됐다. 이 시험은 16개 사전 질문과 별도로 수행했다. 실행 기록은 doc-lifecycle.json이다.

## 2. 3.0의 사전 고정 1차 실행 증거

3.0 자료의 경로는 작업 폴더 `studio-v30/lab/evidence/`, 이전 검토 기능의 근거는 `W15-1215-01/evidence/` 기준이다. 이력과 시연 전용 자료는 로컬에 보관한다.

| 질문 유형 | 기존 ASK | 3.0 Agent | 3.0 관측 결과 |
|---|---:|---:|---|
{matrix}

합성 질문 16개를 사전에 고정했다. 예열 1회 후 문항마다 ASK와 Agent 순서를 바꿔 각각 한 번 실행했다. 통과 기준은 정해 둔 문구가 중복 횟수까지 맞고 각 범주에 필요한 링크 경로가 있는 것이다. 범위 밖 질문은 출처가 비어 있고 로컬 응답인 경우 통과로 집계했다. 이 기준만으로 링크의 모든 내용이나 문장 전체의 정확성을 검증할 수 없다.

{findings} {misses}

| 구분 | 조건과 기대 | 관측과 확인 위치 |
|---|---|---|
| 정상 B1 | 오늘의 긴급 업무, 결재 대기, 회의 겹침을 함께 확인 | {sample['B1']['agent']['draft'].replace(chr(10),' / ')} · agent30.json |
| 정상 D1 | 프린터 출력 총계와 장소별 건수를 확인 | {sample['D1']['agent']['sources'][0]['title']} · agent30.json |
| 통합 S1 | 같은 주제의 업무와 문서에 각각 연결 | 두 종류의 링크를 확인했다. 제목이 비슷한 자료는 원문에서 다시 구분한다. |
| 추이 T1 | 유입과 접수, 완료 시점을 구별하고 이력 부족 시 보류 | {sample['T1']['agent']['draft'].replace(chr(10),' / ')} · agent30.json |
| 실패 D1 | 로컬 모델 중지 전후 수치와 문서 유지 | {recovery} agent30-recovery.json, final-agent30-recovery.json |
| 경계 | 다른 계정·세션의 이전 요청 재사용, 비로그인, 501자 입력을 거부 | 각각 HTTP {ch['otherAccount']}, {ch['otherSession']}, {ch['unauth']}, {ch['tooLong']} · agent30-boundaries.json |
| 외부 호출 | 전송 승인 전 외부 호출 없음 | OpenAI·Anthropic·Gemini 미리보기만 시험했다. 실제 외부 호출 0건 · agent30-boundaries.json |

원본 질문은 agent30-gold.json, 두 경로의 응답과 왕복 시간은 agent30.json, 비교 절차는 plus/agent30_eval.py에 있다. 질문별 자료 수는 조회된 사례 수로 설명하고 전체 업무 수와 구별한다.

## 3. 가장 큰 결함과 변경 한 가지

3.0의 D2 “프린터 대기 시간은?”은 1차 평가에서 통과했으나 필요 이상의 내용을 보여 줬다. ‘대기’라는 낱말을 보고 브리핑을 선택해 업무·문서·자산·담당자를 모두 조회했다. 대기 시간을 기록하지 않았다는 문서 4행은 두 번째 근거였다. 모델은 미완료 업무를 첫 번째로 추천했다.

‘대기 시간’이 들어간 질문을 문서 질의로 보내도록 변경했다. {final[0]} 단회 값으로 속도 개선을 단정하지 않는다.

{final[1]} 근거는 final-agent30.json이다.

{final[2]} Gradle의 9개 시험 묶음에서 실패, 오류와 건너뛴 사례를 확인했다. 추가한 OfficeRetrievalTest는 명시한 파일명과 원문 첫 행을 확인하고 잘못된 이름, 과도하게 긴 줄, 전화번호와 URL을 거부한다. 이 단위 시험 수와 16개 API 질문 수는 따로 집계한다.

### 이전 검토 기능에서 확인한 긴급 누락

이전 검토 기능의 문제는 현재 업무가 멈춰 있어도 모델이 긴급 처리를 보류할 수 있다는 것이다. 합성 사례 J03에서 본사와 지사의 웹·앱 메일 송수신이 모두 불가능했지만 이전 조치 안내도 포함돼 있었다. 과거의 대안이 현재의 중단보다 먼저 해석될 수 있다는 가설을 세울 수 있다. 모델 내부의 원인은 확인하지 못했다.

판단 지시 한 줄을 바꾼 A/C 비교에서 같은 36개 사례에 대해 판정 일치는 23건에서 24건, 일반 오경보는 3/12건에서 0/12건으로 바뀌었다. 반면 긴급 누락이 0/12건에서 4/12건으로 늘었다. J03에서 A는 긴급, C는 확인 필요였다. C 채택을 보류했다. 실험 근거는 confirm-plan.md와 confirm-paired.jsonl에 있다.

이전 업무 5번은 확인 필요 제안 후 담당자가 직접 보류했다. “모든 좌석 사용 불가, 회의 진행 불가”를 보완한 뒤 긴급 제안을 채택했다. 인계 두 건과 별도 결재 뒤 종결 한 건을 final-state.json에서 확인했다. 업무 6번의 HTTP 503 주입 후에는 151ms에 직접 판단 안내가 보였고, 복원 후 동일 입력의 일반 판정까지 1,230ms가 걸렸다. 이 값은 이전 recovery.json의 기록이다. 3.0 문서 검색의 장애 시험과 구분한다.

## 4. 운영 판단과 발표 범위

- **채택 범위** — 가상 문서와 계정으로 원문 확인을 연습하는 로컬 시연이다. 업무 변경과 최종 승인은 담당자가 별도 화면에서 한다.
- **보류** — 실제 조직 자료 공개, 긴급 자동 분류와 무인 승인, 실제 외부 모델 성능 비교는 보류한다. 출처를 바르게 골랐는지, 인계에 걸리는 시간이 줄었는지 독립 검토자와 사용자에게 추가로 확인한다.
- **장애 시** — 추천이 없으면 현재 자료와 경고를 확인하고 원문을 직접 연다. 자료가 바뀌면 다시 조회한다. 권한 밖 노출이 보이면 시연을 중지하고 원래 업무 화면으로 돌아간다. 오류를 만들기 위해 발표 중 모델이나 서버를 끄지 않는다.
- **발표 대체 자료** — 김경은이 발표 직전 3쪽 비교표와 5쪽 복구 결과를 확인한다. 연결이 끊기면 PDF의 해당 쪽을 보여 주며 사전에 실행한 관측임을 밝힌다.

## 5. 기말 제출 형식과 필수 항목

공식 제출 선택은 **발표 자료 PDF 한 건**이다. 보고서 PDF와 편집 가능한 Word 원본, 이 기록지는 별도 보조자료다. 공개 지침과 기존 확인 기록의 마감은 2026년 12월 17일 목요일 23시 59분 한국시간이다. 최신 LMS 공지, 제출 여부와 교수자 측 열람 여부는 이 문서에서 확인하지 않았다.

발표 자료를 제출하기 전에 개인 프로젝트 표기, 프로젝트명과 참여자 김경은, 최초 문제와 실제 화면, 평가 조건·비교표, 실패·복구, 한계와 다음 개선이 있는지 확인한다. 인터넷을 끊은 상태에서도 표와 그림을 읽을 수 있어야 한다. 로컬 실행 데이터, 세션 식별자, 키와 계정 자료는 첨부하지 않는다.

## 6. 5분 리허설 계획

| 예상 구간 | 담당 | 보고서 | 장면과 전환 문장 |
|---|---|---|---|
| 0:00–0:35 | 김경은 | 1쪽 | 담당자가 자리를 비운 상황을 설명한다. “우선 오늘의 일을 한 번에 물어보겠습니다.” |
| 0:35–2:05 | 김경은 | 2~3쪽 | B1을 조회하고 D1 원문 3행에서 총계와 단위를 대조한다. “같은 질문을 기존 기능에도 넣어 봤습니다.” |
| 2:05–3:10 | 김경은 | 3~4쪽 | 16개 질문 비교와 이전 J03의 긴급 누락을 구분한다. “이번에는 답변을 돕는 모델이 꺼졌을 때를 보겠습니다.” |
| 3:10–4:20 | 김경은 | 5쪽 | D1의 정상·중지·복구 결과와 타 세션 거부를 보여 준다. “이 결과로 어디까지 맡길 수 있을까요?” |
| 4:20–5:00 | 김경은 | 1·5쪽 | 로컬 합성 시연만 채택하고 자동 분류를 보류한 이유와 다음 사용자 시험을 정리한다. |

실제 종료 시각과 청중이 이해하기 어려워한 장면은 연습 뒤 기록한다. 수정 담당은 김경은이다.

### 예상 질문

1. **모델이 84건을 계산했나요?** 문서 3행의 수치를 그대로 보여 줍니다. 대조할 때 52건과 32건을 더합니다. 모델은 먼저 볼 근거 번호를 고릅니다.
2. **더 잘 맞은 이유가 모델 변경인가요?** 기존 기능과 통합 분석은 검색할 수 있는 범위와 답변 구성 방식도 다릅니다. 이 비교로 모델만의 효과는 분리할 수 없습니다.
3. **전망이 없으면 업무가 없다는 뜻인가요?** 두 기간의 날짜별 기록과 전체 사건 수가 부족하면 계산을 멈춥니다. 누락 기록을 0건으로 간주하지 않습니다.
4. **외부 API가 실제로 동작했나요?** 3.0에서는 제공사별 전송 자료와 승인 절차를 로컬에서 확인했습니다. 외부 모델에 실제로 요청을 보내거나 비용을 재지 않았습니다.

## 7. 평가 항목과 근거 위치

| 평가 항목 | 배점 | 보고서 쪽과 근거 | 남은 한계 |
|---|---:|---|---|
| 문제와 사용자 가치 | 15 | 1쪽 인수 불확실성과 성공 조건 | 현업 사용자의 절감 시간 미측정 |
| 핵심 기능과 재현성 | 25 | 2~3쪽 대표 입력, 버전, 원문 위치와 계산 | 외부 본문은 가상 예시 6종, 지정 TXT는 로컬 전용 |
| 검증과 결과 해석 | 25 | 3~4쪽 질문 유형별 비교와 이전 A/C 단일 변경 | 합성 사례, 소표본, 의미 평가는 별도 필요 |
| 운영 위험과 실패 대응 | 20 | 5쪽 모델 중지와 복구, 이전 HTTP 503 주입 | 단일 PC 시험, 외부 연결 미실행 |
| 결론과 전달 | 15 | 1·5쪽 채택 범위와 후속 검증 | 실제 발표와 청중 반응 미확인 |

배점 근거는 [15주차 강의안 45쪽](https://smilesjcha.github.io/llmops-16week/week15/lecture/#slide-45)이다. 위 표는 증거 위치를 안내하며 예상 성적을 나타내지 않는다.
"""
    assert len(re.findall(r"^## [1-7]\.", sheet, flags=re.M)) == 7
    SHEET.write_text(sheet, encoding="utf-8")


def export_word():
    # CreateInstance uses a fresh Word instance. Do not attach to an interactive document.
    cmd = r"""
$ErrorActionPreference='Stop'
$word=[Activator]::CreateInstance([Type]::GetTypeFromProgID('Word.Application'))
$opened=$null
try {
    if ($word.Documents.Count -ne 0) { $word=$null; throw 'No separate Word instance' }
    $word.Visible=$false
    $word.DisplayAlerts=0
    $word.AutomationSecurity=3
    $opened=$word.Documents.Open($env:REPORT_DOCX,$false,$true,$false)
    $opened.Repaginate()
    $opened.ExportAsFixedFormat($env:REPORT_PDF,17,$false,0,0,1,1,0,$true,$true,1)
    Write-Output ('Word pages '+$opened.ComputeStatistics(2))
} finally {
    if ($null -ne $opened) { $opened.Close(0) }
    if ($null -ne $word) { $word.Quit(0) }
}
"""
    subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", cmd],
                   check=True, timeout=90, cwd=Q, env={**os.environ, "REPORT_DOCX": str(DOCX), "REPORT_PDF": str(PDF),
                                                      "TEMP": str(Q), "TMP": str(Q)})


def render_pages():
    # The Windows runtime lacks bundled soffice/Poppler. Use the skill's rasterization
    # workflow with the independent native Word PDF and the bundled PDFium rasterizer.
    def raster_pdf(path, dpi, output_folder, **kwargs):
        rendered = []
        pdf = pdfium.PdfDocument(path)
        try:
            for i in range(len(pdf)):
                target = Path(output_folder) / f"word-{i+1}.png"
                page = pdf[i]
                bitmap = page.render(scale=dpi / 72)
                bitmap.to_pil().save(target)
                bitmap.close()
                page.close()
                rendered.append(str(target))
        finally:
            pdf.close()
        return rendered

    engine = Path.home() / ".codex/plugins/cache/openai-primary-runtime/documents/26.1123.11515/skills/documents/render_docx.py"
    spec = importlib.util.spec_from_file_location("docx_renderer", engine)
    renderer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(renderer)
    renderer.convert_to_pdf = lambda *args, **kwargs: (str(PDF), "Word 17 PDF export")
    renderer.convert_from_path = raster_pdf
    renderer.rasterize(str(DOCX), str(Q), 110, False, False)
    count = len(PdfReader(PDF).pages)
    print("PDF pages", count)
    with pdfplumber.open(PDF) as pdf:
        audits = []
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            assert not re.search(r"(?i)https?://|[a-z]:\\|@|\ufffd", text)
            body = [c for c in page.chars if 47 < c["top"] < page.height - 45 and c["text"].strip()]
            assert body and all(0 <= c["x0"] <= c["x1"] <= page.width + .1 for c in body)
            audits.append({"page": i, "hangul": len(re.findall("[가-힣]", text)),
                           "bottom": round(max(c["bottom"] for c in body), 1),
                           "min_size": round(min(c["size"] for c in body), 1)})
            (Q / f"page-{i}.txt").write_text(text, encoding="utf-8")
        print(audits)
    return count


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    metrics = check_previous()
    results = current_results(args.preview)
    write_report(metrics, *results)
    export_word()
    n = render_pages()
    if args.preview:
        return
    assert n == 5
    write_worksheet(*results)
    assert len(Document(DOCX).tables) == 5
    dest = S / "dist"
    dest.mkdir(exist_ok=True)
    for p in (DOCX, PDF, SHEET):
        target = dest / p.name
        shutil.copyfile(p, target)
        assert hashlib.sha256(p.read_bytes()).digest() == hashlib.sha256(target.read_bytes()).digest()
    assert len(PdfReader(dest / PDF.name).pages) == 5


if __name__ == "__main__":
    main()
