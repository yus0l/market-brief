"""v4 검사기 시험 — 키·네트워크 없이. python3 pipeline/test_v4.py
가짜 1년 값으로 '크게' 판단·연결표 방향·한국 영향·기록 전환·태그를 확인한다."""
import datetime as dt, json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import v4, v4_data
from v4_cells import find_link, load_links

T = dt.date(2026, 11, 28)
tmp = pathlib.Path(tempfile.mkdtemp()); v4.V4D, v4.V4W = tmp / "data", tmp / "web"; v4.V4D.mkdir(); v4.V4W.mkdir()

def series(jump_day, jump, base, calc):
    """잔잔한 300일 + jump_day에 큰 변화. 날짜는 평일만."""
    d, pts, v, i = dt.date(2025, 9, 1), [], base, 0
    while d <= T:
        if d.weekday() < 5:
            step = (0.01 if i % 2 else -0.01) * (1 if calc == "diff" else base / 100)
            v = v + step + (jump if d.isoformat() == jump_day else 0); pts.append((d.isoformat(), round(v, 4))); i += 1
        d += dt.timedelta(days=1)
    big, sd = v4_data.big_days(pts, calc)
    return {"points": pts, "sd": sd, "calc": calc, "big": big, "source": {"name": "test", "url": "https://x"}}

H = {"us_10y": series("2026-11-20", +0.3, 4.0, "diff"), "sp500": series("2026-11-23", -300, 7000, "log"),
     "usdkrw": series("2026-11-24", +40, 1400, "log"), "kospi": series("2026-11-10", 0, 4700, "log"), "vix": series("2026-11-10", 0, 20, "log")}
(v4.V4D / "history.json").write_text(json.dumps({"cells": H}), encoding="utf-8")

S2 = [{"name": "A", "url": "https://a.com/1"}, {"name": "B", "url": "https://b.com/1"}]
def draft(**kw):
    c = {"key": "k", "name": "미국 물가 급등", "kind": "macro", "date": "2026-11-19", "sources": S2, "gdelt_query": "q",
         "attention": {"pass": True, "z": 3.0, "base": "3개월"}}
    c.update(kw.pop("cand", {}))
    F = {"start_reason": {"text": "물가가 예상보다 크게 올랐어요", "sources": S2},
         "nodes": [{"id": "n1", "cell": "us_10y", "parents": ["start"], "reason": "금리 인하가 늦어질 거란 기사가 늘며 금리가 올랐어요", "reason_sources": S2},
                   {"id": "n2", "cell": "sp500", "parents": ["n1"], "reason": "돈 빌리는 비용이 늘 거란 걱정에 주식이 내렸어요", "reason_sources": S2},
                   {"id": "n3", "cell": "usdkrw", "parents": ["n1"], "reason": "달러가 강해지며 원/달러가 올랐어요", "reason_sources": S2}],
         "future": {"release_code": None, "header": "원화가 더 약해진다면?", "start": {"cell": "usdkrw", "dir": "up"},
                    "nodes": [{"id": "f1", "cell": "kospi", "parent": "fstart", "link": 11, "reason": "외국인이 팔기 쉬워서요"}]}}
    F.update(kw.pop("flow", {}))
    return {"date": T.isoformat(), "candidates": [c], "flows": {c["key"]: F}}

def run(d):
    p = tmp / "d.json"; p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    log = v4.build(p, T); out = json.loads((v4.V4W / "cases.json").read_text(encoding="utf-8")); return log, out

fails = 0
def ok(name, cond):
    global fails
    print(("ok  " if cond else "FAIL"), name); fails += (not cond)

# 1. 정상: 사례 1개, 칸 3개(+시작), 앞으로 코스피 = 연결 11(약함) → 미지수
log, out = run(draft())
c = out["cases"][0] if out["cases"] else {}
ok("사례 생성", log["passed"] == ["2026-11-19-k"] and c.get("status") == "live")
ok("칸 3개 + 시작", [n["id"] for n in c.get("flow", [])] == ["start", "n1", "n2", "n3"])
ok("크게 움직인 날 = 11/20", c["flow"][1]["date"] == "2026-11-20")
ok("연결표로 이어진 칸(금리↑→주식↓ = 5번)", c["flow"][2]["link"] == 5)
ok("앞으로 코스피 = 미지수(연결 11 약함)", c["future"]["nodes"][0]["tag"] == "unknown")
ok("발표 없음 → 조건이 타이틀, 조건 줄 없음", c["future"]["title"] == "앞으로 원화가 더 약해진다면?" and c["future"]["header"] is None)

# 2. 이유 없는 칸은 빠진다
_, out = run(draft(flow={"nodes": [{"id": "n1", "cell": "us_10y", "parents": ["start"], "reason": "", "reason_sources": S2},
                                   {"id": "n3", "cell": "usdkrw", "parents": ["start"], "reason": "달러가 강해지며 원/달러가 올랐어요", "reason_sources": S2}]}))
ok("이유 없는 칸 제외", [n["id"] for n in out["cases"][0]["flow"]] == ["start", "n3"])

# 2-2. 연결표만 있고 이유 매체 2곳이 없으면 빠진다 (기획 11/28: 이유 근거 = 매체 2곳만)
_, out = run(draft(flow={"nodes": [{"id": "n1", "cell": "us_10y", "parents": ["start"], "reason": "금리 인하가 늦어질 거란 기사가 늘며 금리가 올랐어요", "reason_sources": S2},
                                   {"id": "n2", "cell": "sp500", "parents": ["n1"], "reason": "돈 빌리는 비용이 늘 거란 걱정에 주식이 내렸어요"},
                                   {"id": "n3", "cell": "usdkrw", "parents": ["n1"], "reason": "달러가 강해지며 원/달러가 올랐어요", "reason_sources": S2}]}))
ok("연결표만 있는 이유 → 칸 제외", [n["id"] for n in out["cases"][0]["flow"]] == ["start", "n1", "n3"])

# 3. 연결표 방향이 안 맞고 매체 2곳도 없으면 빠진다 (금리↑ → 주식↑ 이라고 우김)
L = find_link("rate_us", 1, "stock_us", 1, load_links())
ok("연결표: 금리↑→주식↑ 없음", L is None)

# 4. 크게 움직인 날이 없는 칸은 빠진다 (vix는 잔잔)
_, out = run(draft(flow={"nodes": [{"id": "n1", "cell": "vix", "parents": ["start"], "reason": "불안이 커져 올랐어요", "reason_sources": S2},
                                   {"id": "n3", "cell": "usdkrw", "parents": ["start"], "reason": "달러가 강해지며 원/달러가 올랐어요", "reason_sources": S2}]}))
ok("크게 안 움직인 칸 제외", "n1" not in [n["id"] for n in out["cases"][0]["flow"]])

# 5. 한국 칸까지 안 이어지면 사례 아님
log, out = run(draft(flow={"nodes": [{"id": "n1", "cell": "us_10y", "parents": ["start"], "reason": "금리 인하가 늦어질 거란 기사가 늘며 금리가 올랐어요", "reason_sources": S2}], "future": None}))
ok("한국 영향 없음 → 사례 아님 + 앞 사례는 기록으로", not log["passed"] and out["cases"][0]["status"] == "record")

# 6. 주목도 못 넘으면 사례 아님
log, _ = run(draft(cand={"key": "k2", "attention": {"pass": False, "z": 1.2, "base": "3개월"}}))
ok("주목도 미달 → 사례 아님", not log["passed"])

# 7. 다시 넘으면 기존 사례에 날짜 이어 붙임
log, out = run(draft(cand={"same_as": "2026-11-19-k"}))
c = next(x for x in out["cases"] if x["id"] == "2026-11-19-k")
ok("다시 주목 매체 2곳 없음 → 안 붙임", c["status"] == "record" and len(c["event"]["dates"]) == 1)
log, out = run(draft(cand={"same_as": "2026-11-19-k", "attention": {"pass": True, "z": 3.0, "day": "2026-11-27"}, "reexpand": {"2026-11-27": S2}}))
c = next(x for x in out["cases"] if x["id"] == "2026-11-19-k")
ok("다시 주목 → 날짜 추가", c["status"] == "live" and len(c["event"]["dates"]) == 2 and c["event"]["dates"][1] == {"date": "2026-11-27", "label": "다시 주목", "sources": S2})

# 8. 사건 출처 1곳·해석 이름은 사례 아님
log, _ = run(draft(cand={"key": "k3", "sources": S2[:1]})); ok("사건 출처 1곳 → 아님", not log["passed"])

# 9. 조사
ok("조사 가/이", v4.josa("미국 CPI") == "미국 CPI가" and v4.josa("미국 물가 발표") == "미국 물가 발표가" and v4.josa("금통위 결정") == "금통위 결정이")

# 10. D8 아직 남은 일
R = "회사가 결론까지 조사한다고 밝혔어요. 결과에 따라 주가가 흔들릴 수 있어요"
OFF = [{"name": "공시", "url": "https://sec.gov/x", "official": True}]
P = [{"name": "이사회 조사", "date": "2026-11-23", "reason": R, "sources": OFF, "effect_sources": S2},
     {"name": "법무부 조사", "date": "2026-11-24", "reason": R, "sources": S2, "effect_sources": S2},
     {"name": "매체 1곳", "date": "2026-11-24", "reason": R, "sources": S2[:1], "effect_sources": S2},
     {"name": "영향 근거 없음", "date": "2026-11-24", "reason": R, "sources": S2, "effect_sources": S2[:1]},
     {"name": "끝난 일", "date": "2026-11-20", "resolved": "2026-11-26", "reason": R, "sources": S2, "effect_sources": S2},
     {"name": "말투", "date": "2026-11-24", "reason": "주가가 오를 거예요", "sources": S2, "effect_sources": S2},
     {"name": "미래 소식", "date": "2026-11-30", "reason": R, "sources": S2, "effect_sources": S2}]
log, out = run(draft(cand={"key": "kp"}, flow={"pending": P})); c = next(x for x in out["cases"] if x["id"] == "2026-11-19-kp")
ok("남은 일: 근거 갖춘 2개만, 최근 순", [x["name"] for x in c.get("pending", [])] == ["법무부 조사", "이사회 조사"])
ok("남은 일 태그 없음", all("tag" not in x for x in c["pending"]))
log, out = run(draft(cand={"key": "kq"})); ok("남은 일 없음 → 필드 없음", "pending" not in next(x for x in out["cases"] if x["id"] == "2026-11-19-kq"))

# 11. D7 태그: 헤더부터 끝 칸까지 약한 연결·깨지는 때가 하나라도 있으면 미지수
FU = {"release_code": None, "header": "금리가 더 오른다면?", "start": {"cell": "us_10y", "dir": "up"},
      "nodes": [{"id": "f1", "cell": "sp500", "parent": "fstart", "link": 5, "reason": "돈 빌리는 비용이 늘어서 더 내리기 쉬워요"},
                {"id": "f2", "cell": "kospi", "parent": "f1", "link": 15, "reason": "한국 주식은 미국 주식을 따라 움직이기 쉬워서요"}]}
log, out = run(draft(cand={"key": "kt"}, flow={"future": FU})); c = next(x for x in out["cases"] if x["id"] == "2026-11-19-kt")
ok("D7 끝까지 강한 연결 → 악재", c["future"]["nodes"][-1]["tag"] == "bad")
FU["nodes"][0]["unknown_why"] = "요즘은 금리와 주식이 같이 움직여서 방향을 말하기 어려워요"
log, out = run(draft(cand={"key": "kv"}, flow={"future": FU})); c = next(x for x in out["cases"] if x["id"] == "2026-11-19-kv")
ok("D7 깨지는 때 매체 2곳 없음 → 악재 유지", c["future"]["nodes"][-1]["tag"] == "bad")
FU["nodes"][0]["unknown_sources"] = S2
log, out = run(draft(cand={"key": "ku"}, flow={"future": FU})); c = next(x for x in out["cases"] if x["id"] == "2026-11-19-ku")
ok("D7 중간 칸에 깨지는 때 → 끝 칸 미지수", c["future"]["nodes"][-1]["tag"] == "unknown")

# 12. 매체 아닌 곳(개인 블로그 등)은 근거로 안 셈
ok("블로그 제외", v4.doms([{"url": "https://www.alainguillot.com/x"}, {"url": "https://a.blogspot.com/y"}, {"url": "https://www.cnbc.com/z"}]) == {"cnbc.com"})

log, out = run({"date": T.isoformat(), "candidates": []})
ok("후보 0 + 검색 기록 없음 → errors", any("검색 0회에서 멈춤" in e for e in log["errors"]))
log, out = run({"date": T.isoformat(), "candidates": [], "searches": [{"q": f"q{i}", "seen": []} for i in range(12)], "rejected": [{"name": "x", "why": "y"}]})
ok("후보 0 + 검색 12회 모두 오늘 기사 0건 → errors", any("오늘·어제 기사 0건" in e for e in log["errors"]))
log, out = run({"date": T.isoformat(), "candidates": [], "searches": [{"q": f"q{i}", "seen": ["t"]} for i in range(12)], "rejected": [{"name": "x", "why": "y"}]})
ok("후보 0 + 검색 12회 + 본 기사 있음 → 에러 없음, rejected 남김", not log["errors"] and log["rejected"] and log["searches"] == 12)
print("\n실패", fails); sys.exit(1 if fails else 0)
