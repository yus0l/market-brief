"""키 없이 조립·검사 경로를 확인하는 테스트 (11/26 한국은행 사건, 출처 있는 값만)."""
import json, sys, pathlib, datetime as dt
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build import assemble, upcoming, load_schedule
from collect import fmt_variants
from validate import validate
today = dt.date(2026, 11, 26)
S = lambda n, node, v, p, d, u: {"name": n, "node": node, "value": v, "prev": p, "date": d, "unit": u, "source": {"name": "test", "url": "https://example.org"}}
facts = {"series": {"kr_base": S("기준금리", "rate", 3.25, 3.00, "2026-11-26", "%"), "kospi": S("코스피", "stock", 4711.21, 4697.6, "2026-11-26", "")}, "errors": []}
facts["allowed_numbers"] = sorted({x for s in facts["series"].values() for x in fmt_variants(s["value"]) | fmt_variants(s["prev"]) | fmt_variants(s["value"] - s["prev"]) | fmt_variants((s["value"] / s["prev"] - 1) * 100)})
U = [{"name": "a", "url": f"https://news.example/{i}"} for i in range(3)]
st = lambda node, dir=None, us=None, kr=None: {"node": node, "dir": dir, "us": us, "kr": kr}
draft = {"interests": [{"key": "cpi", "mention": "많음", "dir": "up", "sources": U, "trigger": "물가 재상승 뉴스", "trigger_sources": U[:2], "fact": "요즘 물가가 다시 오른다는 뉴스가 많아요.", "fact_sources": U[:1], "watch": "시장은 다음 물가 발표가 예상보다 높게 나올지 보고 있어요"},
                       {"key": "rate", "mention": "보통", "dir": "up", "sources": U, "trigger": "한은 금리 인상", "trigger_sources": U[:2], "fact": "11/26 한국은행이 기준금리를 올렸어요.", "fact_sources": U[:1], "watch": "시장은 12/2 한국 소비자물가가 계속 오를지 지켜보고 있어요", "market_type": "M1", "market_sources": []},  # 명세 §3-6 통과 예시
                       {"key": "job", "mention": "적음", "dir": "down", "sources": U[:1], "trigger": None, "trigger_sources": [], "fact": None, "fact_sources": [], "watch": "시장은 고용 지표가 꺾이는지 보고 있어요"}],
  "events": [
   {"id": "bok", "type": "E1", "chip": "한국은행 금리", "head": "한국은행 기준금리 인상", "kind": "done", "schedule_code": "BOK", "expect": "예상대로",
    "actual_src": "https://www.etoday.co.kr/news/view/2652786", "expect_src": "https://www.mt.co.kr/economy/2026/11/22/2026112009065366740", "spread": True,
    "real": [st("rate", kr="up")], "realPath": [], "next": ["fx", "cpi"],
    "opts": {"a": {"label": "물가가 잡히면", "path": [["rate", "fx"], ["fx", "cpi"], ["rate", "cpi"]], "state": [st("fx", "down"), st("cpi", "down")], "cond": [{"text": "금리", "dir": "up", "done": True}, {"text": "원화 강세", "dir": None, "done": False}], "out": ""},
             "b": {"label": "물가가 안 잡히면", "path": [["cpi", "rate"], ["rate", "stock"]], "state": [st("cpi", "up"), st("stock", kr="down")], "cond": [{"text": "물가", "dir": "up", "done": False}, {"text": "추가 인상", "dir": None, "done": False}], "out": ""}},
    "judge_keys": [{"key": "kospi", "side_if_up": "good"}, {"key": "usdkrw", "side_if_up": "bad"}],
    "confirm": [{"label": "먼저", "what": "원/달러 환율", "when": "며칠~몇 주"}, {"label": "최종", "what": "1월 금통위", "when": "1/14"}],
    "sources": [{"name": "이투데이", "url": "https://www.etoday.co.kr/news/view/2652786"}, {"name": "서울신문", "url": "https://www.seoul.co.kr/news/economy/finance/2026/11/26/20261126500036"}]},
   {"id": "bad", "type": "E8", "chip": "나쁜 예", "head": "삼성전자 매수 유력", "kind": "done", "schedule_code": None, "expect": None, "actual_src": None, "expect_src": None, "spread": False,
    "real": [st("stock", us="up")], "realPath": [["oil", "stock"]], "next": [], "opts": {"a": {"label": "x", "path": [], "state": [], "cond": [{"text": "x", "dir": None, "done": False}], "out": "12.5% 오를 것"},
    "b": {"label": "y", "path": [], "state": [], "cond": [{"text": "y", "dir": None, "done": False}], "out": ""}}, "judge_keys": [], "confirm": [], "sources": [{"name": "a", "url": "u"}]}]}
out = assemble(today, facts, draft, upcoming(load_schedule(), today), None)
final, errs = validate(out, facts)
print("사건", [e["id"] for e in final["events"]], "| 관심사", [(x["rank"], x["name"], x["reason"]["label"], x["sentence"]) for x in final["interests"]])
print("관심사 오류:", [x for x in errs if x.startswith("관심사")])
e0 = out["events"][0]; print("결과 줄:", e0["result"]["text"]); print("판단 재료:", e0["judge"]["items"])
print("\n".join(errs))
pathlib.Path(__file__).resolve().parent.parent.joinpath("web/mock/pipeline-test.json").write_text(json.dumps(final, ensure_ascii=False, indent=1), encoding="utf-8")

# 언급 근거 = 최근 3일 기사만 (검수 11/29)
import build
_t = dt.date(2026, 11, 28)
_s = [{"name": "A", "url": "https://x.kr/2026/11/06/1"}, {"name": "B", "url": "https://y.kr/n/2026082711001767395"},
      {"name": "C", "url": "https://z.com/a", "date": "2026-11-27"}, {"name": "D", "url": "https://w.com/b"}]
assert [s["name"] for s in build.recent_srcs(_s, _t)] == ["C", "D"], build.recent_srcs(_s, _t)
print("최근 3일 출처 ok")
