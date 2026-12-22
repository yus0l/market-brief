# 회차 기록 한 줄 (사용량 2주 기록용 · 12/2 PM): 모으기 시작·시간·기사 수 / 정리(AI) 시작·끝·시간 / 종목 성공·실패 / 잠근 시각
# collect_start = collected.json "collected"(collect.py 시작 시각). 12/21 전엔 거기서 걸린 시간을 또 빼서 일찍 적혔음
# 사용: python3 pipeline/v5/runlog.py <날짜 폴더> [runs.jsonl]  → 파일을 주면 같은 시장·날짜 줄을 바꿔 씀(하루 한 줄 · 12/22 다시 정리하면 두 줄 되던 것), 없으면 표준 출력
import json, os, sys, datetime as dt
D = sys.argv[1]; K = dt.timezone(dt.timedelta(hours=9)); j = lambda f: json.load(open(os.path.join(D, f), encoding="utf-8"))
c, done = j("collected.json"), j("done.json"); b = j("build-stats.json") if os.path.exists(os.path.join(D, "build-stats.json")) else {}
start = dt.datetime.fromisoformat(c["collected"]); secs = sum(c.get("secs", {}).values())
ai = lambda k: dt.datetime.fromisoformat(done[k]) if done.get(k) else None
row = {"market": c["market"], "date": c["window"]["date"],
       "collect_start": start.isoformat(timespec="seconds"), "collect_secs": secs,
       "stocks": c.get("counts", {}).get("stocks"), "articles": c.get("counts", {}).get("articles"), "fetch_errors": c.get("counts", {}).get("errors"),
       "ai_start": done.get("started"), "ai_end": done.get("finished"),
       "ai_secs": round((ai("finished") - ai("started")).total_seconds()) if ai("started") and ai("finished") else None,
       "ok": sum("error" not in v for v in b.values()), "fail": sum("error" in v for v in b.values()),
       "news": sum(v.get("fresh", 0) + v.get("day", 0) for v in b.values()),
       "mixed": {k: v.get("mixed", 0) for k, v in b.items() if "error" not in v},
       "queries": {x["query"]: [len(x["articles"]), len(x.get("full") or []), x.get("calls")] for x in list(c["stocks"].values()) + [y for L in c.get("sectors", {}).values() for y in L] + c.get("brief", [])},   # 검색어별 [받은 수, 나눠도 100건인 칸 수, 호출 수] (12/3 기획)
       "brief": {k: v.get("brief", 0) for k, v in b.items() if "error" not in v},
       "topic": {k: v.get("topic", {}) for k, v in b.items() if "error" not in v},
       "icon": {k: v.get("icon", {}) for k, v in b.items() if "error" not in v},   # 종목별 icon 분포, "" = 빈 icon
       "press": {k: v["n"] if not v.get("err") else v["err"] for k, v in (c.get("press") or {}).items()},   # 언론사 RSS 피드별 받은 건수(또는 오류)
       "pressBig": {k: len(v.get("pressBig", [])) for k, v in b.items() if "error" not in v},   # 종목별 본문 맞춘 큰 카드 수
       "sealed": dt.datetime.now(K).isoformat(timespec="seconds")}
line = json.dumps(row, ensure_ascii=False)
if len(sys.argv) > 2:
    F = sys.argv[2]; old = open(F, encoding="utf-8").read().splitlines() if os.path.exists(F) else []
    keep = [x for x in old if x.strip() and not ((r := json.loads(x)).get("market") == row["market"] and r.get("date") == row["date"])]
    open(F, "w", encoding="utf-8").write("\n".join(keep + [line]) + "\n")
else:
    print(line)
