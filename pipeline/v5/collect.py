# v5 모으기 (코드만): 구글 뉴스 RSS(종목·업종) + KRX 일별매매 + SEC 공시 → 한 파일. AI 안 씀
# 사용: python3 pipeline/v5/collect.py KR|US out.json  (env: KRX_API_KEY, SEC_USER_AGENT)
# 받는 범위: 지난 업데이트 마감(window.py)부터 지금까지 — 구글 날짜 칸(after:/before:, 한국 17:00 경계)으로 나눠 받아 합침
import json, math, os, sys, time, re, glob, socket, urllib.request, urllib.parse, urllib.error, datetime as dt
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(__file__)); import window
from email.utils import parsedate_to_datetime
KST = dt.timezone(dt.timedelta(hours=9))
CFG = json.load(open(os.path.join(os.path.dirname(__file__), "../../config/v5/stocks.json"), encoding="utf-8"))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
GAP, RETRY = 15, (30, 60, 120)
last = [0.0]
def fetch(url, headers=None, gap=GAP, retry=RETRY):
    for i, w in enumerate((0,) + retry):
        wait = max(w, gap - (time.time() - last[0]))
        if wait > 0: time.sleep(wait)
        last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {"User-Agent": UA}), timeout=30) as r:
                return r.read().decode("utf-8", "replace"), None
        except Exception as e:
            err = getattr(e, "code", None) or type(e).__name__
    return None, str(err)
PT = ZoneInfo("America/Los_Angeles")   # 구글 뉴스 after:/before: 날짜는 미국 서부 날짜 (= 한국 17:00 경계, 여름 16:00) · 12/2 시험
def chunks(start, now):
    """받는 범위를 구글 날짜 칸으로 나눔: 검색어당 100건 상한에 장 중 기사가 잘리지 않게 (12/2 사용자)"""
    d, last, out = start.astimezone(PT).date(), now.astimezone(PT).date(), []
    while d < last: out.append(f"after:{d} before:{d + dt.timedelta(days=1)}"); d += dt.timedelta(days=1)
    return out + [f"after:{last}"]
def gnews1(q, ko):
    loc = "hl=ko&gl=KR&ceid=KR:ko" if ko else "hl=en-US&gl=US&ceid=US:en"
    body, err = fetch(f"https://news.google.com/rss/search?q={urllib.parse.quote_plus(q)}&{loc}")
    if body is None or "<rss" not in body[:500]: return [], err or "차단 페이지"
    out = []
    for it in ET.fromstring(body).iter("item"):
        src = it.find("source"); t = it.findtext("title") or ""; outlet = src.text if src is not None else ""
        if outlet and t.endswith(" - " + outlet): t = t[: -len(outlet) - 3]
        out.append({"title": t, "outlet": outlet, "url": it.findtext("link"), "site": src.get("url", "") if src is not None else "",   # 매체 사이트 주소 (3-37 매체 이름 풀기용)
                    "time": parsedate_to_datetime(it.findtext("pubDate")).astimezone(KST).isoformat()})
    return out, None
BLOCK = set(CFG.get("block_outlets", []))   # 개인 의견 글 매체(네이버 블로그·프리미엄콘텐츠·머니스토리) — AI에 넘기기 전에 뺌 (08-정리규칙 ⓪ · 12/2 기획)
blocked = [0]
SPLIT = {True: ["주가", "실적", "AI", "미국"], False: ["stock", "AI", "earnings", "China"]}
def leaf(q, c, ko, depth=0):
    """한 날짜 칸이 100건 상한이면 낱말 하나로 '있음/없음' 둘로 나눠 다시 받음(겹치지 않음, 합치면 전체). 최대 4번 나눔 (12/3 기획)"""
    a, e = gnews1(f"{q} {c}", ko)
    if len(a) < 100 or depth >= len(SPLIT[ko]): return a, [e] if e else [], [f"{q} {c}"] if len(a) >= 100 else [], 1
    w = SPLIT[ko][depth]; base = f"({q})" if " OR " in q else q
    out, errs, full, n = [], [], [], 1
    for sub in (f"{base} {w}", f"{base} -{w}"):
        a2, e2, f2, n2 = leaf(sub, c, ko, depth + 1); out += a2; errs += e2; full += f2; n += n2
    return out, errs, full, n
calls = [0]
def gnews(q, ko, parts):
    """날짜 칸마다 받아 합침. 같은 링크는 한 번. 칸이 상한이면 나눠 받고(leaf), 그래도 100건인 칸만 full로 표시"""
    arts, seen, errs, full = [], set(), [], []
    for c in parts:
        a, e, f, n = leaf(q, c, ko); calls[0] += n
        errs += [f"{c}: {x}" for x in e]; full += f
        for x in a:
            if x["outlet"] in BLOCK: blocked[0] += 1; continue
            if x["url"] not in seen: seen.add(x["url"]); arts.append(x)
    return arts, ("; ".join(errs) or None), full
def krx(bas):
    key = os.environ.get("KRX_API_KEY", "").strip(); rows = []
    if not key: return rows
    for api in ("stk_bydd_trd", "ksq_bydd_trd"):   # 재시도 짧게: 날짜를 거슬러 여러 번 부르니 07:00 마감을 넘기지 않게
        b, e = fetch(f"https://data-dbg.krx.co.kr/svc/apis/sto/{api}?basDd={bas}", {"AUTH_KEY": key}, gap=1, retry=(5,))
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
t0 = time.time(); now = dt.datetime.now(KST); W = window.of(MK, now, os.environ.get("MANUAL") == "true")
for k in ("start", "end"):   # 한 번만 범위를 바꿔 다시 받을 때 (12/8 사용자: 예약 지연으로 빠진 12/4~12/7 소식을 12/8 판에)
    if os.environ.get(f"V5_{k.upper()}"): W[k] = dt.datetime.fromisoformat(os.environ[f"V5_{k.upper()}"]); print("범위 바꿈", k, W[k])
DATA = os.environ.get("V5_DATA")   # 비공개 저장소 {시장} 폴더 (예: data/KR)
if MK == "KR" and os.environ.get("MANUAL") != "true" and not os.environ.get("V5_END"):
    W["end"] = now   # 받기 범위 끝 = 실제로 모은 시각(모으기 시작) — 고정 07:00이면 07:00 전 늦게 받은 검색어 뒤 기사·07:00~ 다시 받은 기사가 빠짐 (12/21 사용자 · 문서/50-소식모으기)
if MK == "KR" and DATA and not os.environ.get("PREV") and not os.environ.get("V5_START"):
    # 다음 판 시작 = 앞 판 끝 (빠짐·겹침 없게 · 12/21 사용자). 앞 판 collected.json window.end는 추가 회차까지 반영된 마지막 끝
    import glob as _g
    prev_cols = [f for f in sorted(_g.glob(f"{DATA}/*/collected.json")) if os.path.basename(os.path.dirname(f)) < str(W["date"])][-1:]   # 이름 주의: fetch()가 쓰는 last와 겹치면 안 됨 (12/21 실패)
    if prev_cols:
        pe = dt.datetime.fromisoformat(json.load(open(prev_cols[0], encoding="utf-8"))["window"]["end"])
        if pe != W["start"] and pe < W["end"]: print("받기 시작 = 앞 판 끝", W["start"], "→", pe); W["start"] = pe
PREV = os.environ.get("PREV")   # 추가 회차 (00-방향 3-5-5 · 12/3 사용자): 저장한 기사는 두고 지난 마감 뒤 ~ 새 마감만 받음
if PREV:
    pw = json.load(open(PREV, encoding="utf-8"))["window"]
    W["start"] = dt.datetime.fromisoformat(pw["end"])
    if W["end"] <= W["start"]: print("추가로 받을 범위 없음", W["start"], W["end"]); sys.exit(3)
parts = chunks(W["start"], now)
res = {"market": MK, "collected": now.isoformat(), "window": {k: v.isoformat() for k, v in W.items()}, "parts": parts,
       "stocks": {}, "sectors": {}, "prices": {}, "log": []}
for s in CFG[MK]:
    b0, k0 = blocked[0], calls[0]; arts, err, full = gnews(s["q"], MK == "KR", parts); q = s["q"]
    if len(arts) < 3 and s.get("q_alt") and not PREV:   # 남은 기사가 3건 미만이면 대체 검색어로 넓힘 (12/2 기획)
        q = s["q_alt"]; a2, err, full = gnews(q, MK == "KR", parts)
        have = {x["url"] for x in arts}; arts += [x for x in a2 if x["url"] not in have]
    more = {}
    for mq in s.get("q_more", []):   # 보조 검색어: 언제나 더 받아 종목 기사로 합침 (문서/50-소식모으기 검색어 [4-2-1] · 12/30 사용자: NAVER 데이터센터·전력)
        a3, e3, f3 = gnews(mq, MK == "KR", parts); have = {x["url"] for x in arts}; new3 = [x for x in a3 if x["url"] not in have]
        arts += new3; full = (full or []) + (f3 or []); err = err or e3; more[mq] = len(new3)
    d = {"query": q, "articles": arts, "err": err, "full": full, "blocked": blocked[0] - b0, "calls": calls[0] - k0}
    if more: d["more"] = more
    if MK == "US": d["filings"], d["sec_err"] = sec(s["cik"], W["start"])
    res["stocks"][s["code"]] = d
    print(MK, s["name"], q, len(arts), "보조" if more else "", more or "", "뺀 매체글", d["blocked"], err, "100건 찬 칸:" if full else "", *full, flush=True)
NEAR = json.load(open(os.path.join(os.path.dirname(__file__), "../../config/v5/impact.json"), encoding="utf-8")).get("near", {}) if MK == "KR" else {}
# 가까운 업종도 받음: 종목 업종이 아니어도 (문서/45-영향표 [4-3-2] · 12/30 사용자: 두산에너빌리티 ← 기계)
for sec_name in dict.fromkeys([s["sector"] for s in CFG[MK]] + [ns for s in CFG[MK] for ns in NEAR.get(s["code"], {}).get("sectors", [])]):
    for q in CFG["sectors"][sec_name]:
        k0 = calls[0]; arts, err, full = gnews(q, bool(re.search(r"[가-힣]", q)), parts)   # 한글 없는 검색어 = 영어 구글 뉴스(미국 소식 → 한국 종목, 12/2 사용자)
        res["sectors"].setdefault(sec_name, []).append({"query": q, "articles": arts, "err": err, "full": full, "calls": calls[0] - k0})
        print("업종", sec_name, q, len(arts), err, "100건 찬 칸:" if full else "", *full, flush=True)
res["brief"] = []
for q in CFG.get("brief_queries", []) if MK == "KR" else []:   # 시황 기사: 회차마다 한 번 모아 모든 종목에 (00-방향 4-1-3 · 12/3 사용자)
    k0 = calls[0]; arts, err, full = gnews(q, True, parts)
    res["brief"].append({"query": q, "articles": arts, "err": err, "full": full, "calls": calls[0] - k0})
    print("시황", q, len(arts), err, "100건 찬 칸:" if full else "", *full, flush=True)
if MK == "KR":   # 언론사 자체 RSS 8곳 — 큰 소식 해설용 본문 (3-30 · 12/4 사용자). 실패해도 수집은 계속(대안 A)
    try:
        import press; res["press"] = press.fetch_all()
        st = os.environ.get("PRESS_STASH")   # 장중 매시 쌓은 RSS(v5-press)를 합침: 받는 범위 안 기사만, 같은 제목은 한 번 (12/4 사용자)
        if st and os.path.isdir(st):
            have = {press.key(i["title"]) for r in res["press"].values() for i in r["items"]}; extra = 0
            for f in sorted(glob.glob(f"{st}/*/*.json")):
                for name, r in json.load(open(f, encoding="utf-8")).items():
                    for i in r.get("items", []):
                        k = press.key(i["title"])
                        if k in have or not i.get("time") or not (W["start"] <= dt.datetime.fromisoformat(i["time"]) <= now): continue
                        have.add(k); extra += 1; res["press"].setdefault(name, {"url": r.get("url"), "n": 0, "err": None, "items": []})["items"].append(i)
            res["pressStash"] = extra
        print("언론사 RSS", {k: v["n"] if not v["err"] else v["err"] for k, v in res["press"].items()}, flush=True)
    except Exception as e: res["press"] = {}; print("언론사 RSS 실패", type(e).__name__, flush=True)
t1 = time.time()
if MK == "KR" and not PREV:   # 추가 회차는 주가 안 건드림
    want = {s["code"] for s in CFG["KR"]} | {s["name"] for s in CFG["KR"]}; code = {s["name"]: s["code"] for s in CFG["KR"]}
    bas = W["close"].strftime("%Y%m%d")   # 지난 거래일 = 시장 달력 (08 3장 ② · 12/4 사용자): 그 전날 값으로 대신하지 않음. 아직 없으면 봉인 때 다시 받음(krx_refresh.py)
    rows = [r for r in krx(bas) if r.get("ISU_CD") in want or r.get("ISU_NM") in want]
    if rows: res["prices"] = {"basDd": bas, "src": "KRX", "rows": {code.get(r["ISU_NM"], r["ISU_CD"]): {k: r[k] for k in ("ISU_NM", "TDD_CLSPRC", "CMPPREVDD_PRC", "FLUC_RT")} for r in rows}}
    else: res["prices"] = {"pending": bas}
    print("KRX", res["prices"].get("basDd"), len(res["prices"].get("rows", {})), flush=True)
res["secs"] = {"rss": round(t1 - t0), "price": round(time.time() - t1)}
res["counts"] = {"blocked": blocked[0], "stocks": len(res["stocks"]), "full": sum(len(v["full"]) for v in res["stocks"].values()), "articles": sum(len(v["articles"]) for v in res["stocks"].values()) + sum(len(x["articles"]) for L in res["sectors"].values() for x in L) + sum(len(x["articles"]) for x in res["brief"]),
                 "errors": sum(bool(v["err"]) for v in res["stocks"].values()) + sum(bool(x["err"]) for L in res["sectors"].values() for x in L) + sum(bool(x["err"]) for x in res["brief"])}
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
