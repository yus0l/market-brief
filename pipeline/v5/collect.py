# v5 모으기 (코드만): 구글 뉴스 RSS(종목·업종) + KRX 일별매매 + SEC 공시 → 한 파일. AI 안 씀
# 사용: python3 pipeline/v5/collect.py KR|US out.json  (env: KRX_API_KEY, SEC_USER_AGENT)
# 받는 범위: 지난 업데이트 마감(window.py)부터 지금까지 — 구글 when:Nd의 N을 그만큼(월요일 3일)
import json, math, os, sys, time, re, socket, urllib.request, urllib.parse, urllib.error, datetime as dt
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(__file__)); import window
from email.utils import parsedate_to_datetime
KST = dt.timezone(dt.timedelta(hours=9))
CFG = json.load(open(os.path.join(os.path.dirname(__file__), "../../config/v5/stocks.json"), encoding="utf-8"))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
GAP, RETRY = 15, (30, 60, 120)
last = [0.0]
def fetch(url, headers=None, gap=GAP):
    for i, w in enumerate((0,) + RETRY):
        wait = max(w, gap - (time.time() - last[0]))
        if wait > 0: time.sleep(wait)
        last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {"User-Agent": UA}), timeout=30) as r:
                return r.read().decode("utf-8", "replace"), None
        except Exception as e:
            err = getattr(e, "code", None) or type(e).__name__
    return None, str(err)
def gnews(q, ko, days=1):
    loc = "hl=ko&gl=KR&ceid=KR:ko" if ko else "hl=en-US&gl=US&ceid=US:en"
    body, err = fetch(f"https://news.google.com/rss/search?q={urllib.parse.quote_plus(q)}+when:{days}d&{loc}")
    if body is None or "<rss" not in body[:500]: return [], err or "차단 페이지"
    out = []
    for it in ET.fromstring(body).iter("item"):
        src = it.find("source"); t = it.findtext("title") or ""; outlet = src.text if src is not None else ""
        if outlet and t.endswith(" - " + outlet): t = t[: -len(outlet) - 3]
        out.append({"title": t, "outlet": outlet, "url": it.findtext("link"),
                    "time": parsedate_to_datetime(it.findtext("pubDate")).astimezone(KST).isoformat()})
    return out, None
def krx(bas):
    key = os.environ.get("KRX_API_KEY", "").strip(); rows = []
    for api in ("stk_bydd_trd", "ksq_bydd_trd"):
        b, e = fetch(f"https://data-dbg.krx.co.kr/svc/apis/sto/{api}?basDd={bas}", {"AUTH_KEY": key}, gap=1)
        try: rows += json.loads(b).get("OutBlock_1") or []
        except Exception: pass
    return rows
def sec(cik, since):
    ua = os.environ.get("SEC_USER_AGENT", "").strip()
    if not ua: return [], "SEC_USER_AGENT 없음"
    b, e = fetch(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", {"User-Agent": ua}, gap=1)
    if not b: return [], e
    r = json.loads(b)["filings"]["recent"]; out = []
    for i in range(len(r["form"])):
        t = r["acceptanceDateTime"][i]
        when = dt.datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(KST)
        if when >= since:
            acc = r["accessionNumber"][i].replace("-", "")
            out.append({"form": r["form"][i], "time": when.isoformat(), "desc": r["primaryDocDescription"][i],
                        "url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{r['primaryDocument'][i]}"})
    return out, None
MK, OUT = sys.argv[1], sys.argv[2]
t0 = time.time(); now = dt.datetime.now(KST); W = window.of(MK, now)
days = max(1, math.ceil((now - W["start"]).total_seconds() / 86400))
res = {"market": MK, "collected": now.isoformat(), "window": {k: v.isoformat() for k, v in W.items()}, "days": days,
       "stocks": {}, "sectors": {}, "prices": {}, "log": []}
for s in CFG[MK]:
    arts, err = gnews(s["q"], MK == "KR", days)
    d = {"query": s["q"], "articles": arts, "err": err}
    if MK == "US": d["filings"], d["sec_err"] = sec(s["cik"], W["start"])
    res["stocks"][s["code"]] = d
    print(MK, s["name"], len(arts), err, flush=True)
for sec_name in dict.fromkeys(s["sector"] for s in CFG[MK]):
    for q in CFG["sectors"][sec_name]:
        arts, err = gnews(q, MK == "KR", days)
        res["sectors"].setdefault(sec_name, []).append({"query": q, "articles": arts, "err": err})
        print("업종", sec_name, q, len(arts), err, flush=True)
t1 = time.time()
if MK == "KR":   # 오늘 값이 없으면 하루씩 뒤로 (월요일 → 금요일, 쉬는 날 건너뜀)
    want = {s["code"] for s in CFG["KR"]} | {s["name"] for s in CFG["KR"]}; code = {s["name"]: s["code"] for s in CFG["KR"]}
    for back in range(0, 8):
        bas = (now - dt.timedelta(days=back)).strftime("%Y%m%d")
        if (now - dt.timedelta(days=back)).weekday() >= 5: continue
        rows = [r for r in krx(bas) if r.get("ISU_CD") in want or r.get("ISU_NM") in want]
        if rows:
            res["prices"] = {"basDd": bas, "src": "KRX", "rows": {code.get(r["ISU_NM"], r["ISU_CD"]): {k: r[k] for k in ("ISU_NM", "TDD_CLSPRC", "CMPPREVDD_PRC", "FLUC_RT")} for r in rows}}
            break
    print("KRX", res["prices"].get("basDd"), len(res["prices"].get("rows", {})), flush=True)
res["secs"] = {"rss": round(t1 - t0), "price": round(time.time() - t1)}
res["counts"] = {"stocks": len(res["stocks"]), "articles": sum(len(v["articles"]) for v in res["stocks"].values()) + sum(len(x["articles"]) for L in res["sectors"].values() for x in L),
                 "errors": sum(bool(v["err"]) for v in res["stocks"].values()) + sum(bool(x["err"]) for L in res["sectors"].values() for x in L)}
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
