# v5 모으기 (코드만): 구글 뉴스 RSS(종목·업종) + KRX 일별매매 + SEC 공시 → 한 파일. AI 안 씀
# 사용: python3 pipeline/v5/collect.py out.json  (env: KRX_API_KEY, SEC_USER_AGENT)
import json, os, sys, time, re, socket, urllib.request, urllib.parse, urllib.error, datetime as dt
import xml.etree.ElementTree as ET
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
        except (urllib.error.URLError, socket.timeout, ConnectionError, TimeoutError) as e:
            err = getattr(e, "code", None) or type(e).__name__
    return None, str(err)
def gnews(q, ko):
    loc = "hl=ko&gl=KR&ceid=KR:ko" if ko else "hl=en-US&gl=US&ceid=US:en"
    body, err = fetch(f"https://news.google.com/rss/search?q={urllib.parse.quote_plus(q)}+when:1d&{loc}")
    if body is None or "<rss" not in body[:500]: return [], err or "차단 페이지"
    out = []
    for it in ET.fromstring(body).iter("item"):
        src = it.find("source"); t = it.findtext("title") or ""; outlet = src.text if src is not None else ""
        if outlet and t.endswith(" - " + outlet): t = t[: -len(outlet) - 3]
        out.append({"title": t, "outlet": outlet, "url": it.findtext("link"),
                    "time": parsedate_to_datetime(it.findtext("pubDate")).astimezone(KST).isoformat()})
    return out, None
def krx(bas):
    key = os.environ.get("KRX_API_KEY", ""); rows = []
    for api in ("stk_bydd_trd", "ksq_bydd_trd"):
        b, e = fetch(f"https://data-dbg.krx.co.kr/svc/apis/sto/{api}?basDd={bas}", {"AUTH_KEY": key}, gap=1)
        try: rows += json.loads(b).get("OutBlock_1") or []
        except Exception: pass
    return rows
def sec(cik, since):
    ua = os.environ.get("SEC_USER_AGENT", "")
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
t0 = time.time(); now = dt.datetime.now(KST)
res = {"collected": now.isoformat(), "stocks": {}, "sectors": {}, "prices": {}, "log": []}
for mk in ("KR", "US"):
    for s in CFG[mk]:
        arts, err = gnews(s["q"], mk == "KR")
        d = {"query": s["q"], "articles": arts, "err": err}
        if mk == "US": d["filings"], d["sec_err"] = sec(s["cik"], now - dt.timedelta(days=2))
        res["stocks"][s["code"]] = d
        print(mk, s["name"], len(arts), err, flush=True)
for sec_name, qs in CFG["sectors"].items():
    for q in qs:
        arts, err = gnews(q, not re.search(r"[A-Za-z]{4}", q))
        res["sectors"].setdefault(sec_name, []).append({"query": q, "articles": arts, "err": err})
        print("업종", sec_name, q, len(arts), err, flush=True)
t1 = time.time()
want = {s["code"] for s in CFG["KR"]} | {s["name"] for s in CFG["KR"]}
for bas in (now.strftime("%Y%m%d"), (now - dt.timedelta(days=1)).strftime("%Y%m%d")):
    rows = [r for r in krx(bas) if r.get("ISU_CD") in want or r.get("ISU_NM") in want]
    if rows:
        code = {s["name"]: s["code"] for s in CFG["KR"]}
        res["prices"] = {"basDd": bas, "rows": {code.get(r["ISU_NM"], r["ISU_CD"]): {k: r[k] for k in ("ISU_NM", "TDD_CLSPRC", "CMPPREVDD_PRC", "FLUC_RT")} for r in rows}}
        break
print("KRX", res["prices"].get("basDd"), len(res["prices"].get("rows", {})), flush=True)
res["secs"] = {"rss_sec": round(t1 - t0), "krx": round(time.time() - t1)}
json.dump(res, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
