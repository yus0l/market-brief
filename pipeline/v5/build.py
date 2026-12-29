# v5 결과 만들기 (코드만): AI 판단(judge/{code}.json) + pool.json + collected.json → 종목 JSON + index-{시장}.json (08-정리규칙 4·6장)
# 판단 파일이 없거나 틀리면 그 종목은 ready:false, 종목 파일 안 만듦 (지난 정리 안 보여 줌)
# 사용: python3 pipeline/v5/build.py <날짜 폴더(collected.json·pool.json·judge/)> <출력 폴더>
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(__file__)); import prevday, window
from datetime import datetime, timedelta
import re
ICONS = set(json.load(open(os.path.join(os.path.dirname(__file__), "../../config/v5/icons.json"), encoding="utf-8"))["icons"])
HANJA = {"美": "미국", "中": "중국", "韓": "한국", "日": "일본", "北": "북한", "英": "영국", "獨": "독일", "佛": "프랑스", "印": "인도",
         "車": "자동차", "對": "대", "株": "주식", "銀": "은행", "社": "회사", "野": "야당", "與": "여당", "證": "증권"}   # 제목 한자 풀기 (00-방향 3-34 · 12/3 사용자) — 표에 없는 한자는 hanjaLeft로 보고
HJ = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")
def hj(t): return re.sub("|".join(HANJA), lambda m: HANJA[m.group()], t)
OUT_OK = re.compile(r"^[가-힣ㄱ-ㅎㅏ-ㅣA-Za-z0-9\u00C0-\u024F\s.,·&'’\-_()/:!?+@#%|\"“”]*$")   # 한글·영문·숫자·기본 기호 (3-37)
SLD2 = {"co", "com", "or", "ne", "go", "ac", "net", "org", "gov", "edu", "re", "pe"}
def outlet(a):
    """매체 이름이 한글·영문 밖 글자면 사이트 주소의 등록 도메인 이름으로 (00-방향 3-37 · 12/3 사용자). 예: twaslnews1.twaslnews.com → twaslnews"""
    o = a.get("outlet", "")
    if OUT_OK.match(o): return o
    h = re.sub(r"^https?://", "", a.get("site", "")).split("/")[0].split(":")[0].lower().split(".")
    if len(h) < 2: outletNo.append(o); return o   # 주소 없음(12/3 이전 수집분) → 그대로, build-stats에 남김
    name = h[-3] if len(h) >= 3 and len(h[-1]) == 2 and h[-2] in SLD2 else h[-2]
    outletFix.append(f"{o}→{name}"); return name
IMPACT_SRC = set(re.findall(r"https?://[^\s\"]+", open(os.path.join(os.path.dirname(__file__), "../../config/v5/impact.json"), encoding="utf-8").read()))   # [5-3-2]
def src_of(a): return {"outlet": outlet(a), "title": a["title"], "url": a["url"], "time": a["time"], "_ok": OUT_OK.match(a.get("outlet", "")) is not None}
def lead_first(L):   # 대표 매체(sources[0], 화면 "{매체} 외 N곳") = 원래 이름이 한글·영문인 첫 출처를 앞으로, 나머지 순서 그대로
    k = next((i for i, s in enumerate(L) if s.pop("_ok", True)), 0)
    for s in L: s.pop("_ok", None)
    return [L[k]] + L[:k] + L[k + 1:] if L else L
outletFix, outletNo = [], []
CAUSAL = re.compile(r"때문|덕분|영향으로|영향에|영향을 받|[해어아워]서 (\S+ ){0,2}(올랐|내렸)")
from collections import Counter
TOPICS = ("earnings", "contract", "mna", "policy", "lawsuit", "analyst", "product", "industry", "overseas", "other")   # 소식 종류 아이콘 (3-28 · 09-컴포넌트 14 · 12/3)
D, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
col = json.load(open(f"{D}/collected.json", encoding="utf-8")); pools = json.load(open(f"{D}/pool.json", encoding="utf-8"))
mk = col["market"]; asof = col["window"]["end"]; idx = []; stats = {}; addstats = {}   # 기준 시각 = 받기 마감 (정기 07:00 · 수동은 돌린 시각, 최대 15:30 · 3-5-4)
import datetime as _dt; updated = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=9))).isoformat(timespec="seconds")   # 이 판을 만든(잠근) 시각 = 화면 업데이트 시각. 주가가 늦게 나와 다시 잠그면 그 시각 (12/14 사용자)
new = lambda L: sorted(L, key=lambda i: i["first"], reverse=True)
def _sid(code, cid): return f"{code}-s{cid.split('-', 1)[1]}"   # 지난 판에서 가져온 카드 id: {코드}-s{원래 번호} (이 판 카드 id와 안 겹치게)
def carry_day(code, prev_out):
    """지난 판(같은 마지막 장)의 장 중 칸 카드 — id만 바꿈, prev(전날 판 근거) 표시는 그대로"""
    return [dict(c, id=_sid(code, c["id"]), carried=True) for c in prev_out.get("day", [])]
_MOVEW = re.compile(r"\d[\d,.]*\s*(%|만\s*\d*\s*원|원|천원|포인트|p)|주가|주가는|주가가|장중|장 초반|장 막판|종가|시초가|거래를 마쳤|마감했|마감|거래됐|거래되|하락했|상승했|하락한|상승한|하락|상승|올랐|내렸|떨어졌|뛰었|급등|급락|약세|강세|보합|반등|밀렸|넘었다가|넘어섰|회복했|회복|대에서|대로|까지|에서|\d*\s*거래일\s*만에|만에|기록했|기록|어요|었어요|였어요|했어요|요")
_PART = re.compile(r"[은는이가을를의에도로과와만]|으로|에서|부터")
def price_only(t, name):
    """주가 움직임만 말하는 문장인지 (문서/40-소식규칙 [3-32-8] · 12/24 사용자). 외국인·기관 매매처럼 다른 낱말이 남으면 아님"""
    if re.search(r"외국인|기관|개인|순매수|순매도|사들|팔아", t): return False   # [4-1-8] 매매 사실은 이유로 씀
    x = t.replace(name, " ")
    for _ in range(2): x = _MOVEW.sub(" ", x)
    words = [w for w in re.split(r"[\s.,·…'\"‘’“”()]+", x) if w and not _PART.fullmatch(w)]
    return len("".join(words)) <= 2
def echo_title(why, title):
    """큰 소식 해설이 제목 낱말을 되풀이만 하는지 ([3-30] · 12/29 QA): 해설 낱말(2자 이상)의 80% 이상이 제목에 있으면 되풀이"""
    norm = lambda z: [w for w in re.findall(r"[가-힣A-Za-z0-9]{2,}", z) if not re.fullmatch(r"이에요|어요|했어요|였어요|소식|이번|올랐어요|내렸어요|올라|내려|하락|상승|하락했어요|상승했어요|떨어졌어요", w)]
    ws = norm(re.sub(r"(이|가|은|는|을|를|에|의|도|로|와|과)(?=\s|$)", "", why))
    tw = "".join(norm(title))
    return len(ws) >= 2 and sum(w[:2] in tw for w in ws) >= 0.8 * len(ws)
def carry_reasons(code, carry, ls, day):
    """지난 판 이유 문장. 그 판에 주가가 늦어 이유가 비었으면 그 판 judge의 reasonsUp·reasonsDown에서 지금 방향 쪽을 골라 씀 (12/15 규칙과 같음)"""
    pout, pj, _ = carry; dayids = {c["id"]: c for c in day}
    if pout.get("reasons"):
        return [{k: v for k, v in dict(x, cards=[_sid(code, c) for c in x.get("cards", [])]).items() if k != "n"} for x in pout["reasons"]]
    d0 = ls["dir"] if ls else None; want = {"up": "good", "down": "bad"}.get(d0); word = {"up": "올랐", "down": "내렸"}.get(d0)
    cand = (pj.get("reasonsUp") or []) if d0 == "up" else (pj.get("reasonsDown") or []) if d0 == "down" else []
    rs = []
    for x in cand:
        ids = [f"{code}-s{k}" for k in x.get("news", []) if f"{code}-s{k}" in dayids and dayids[f"{code}-s{k}"]["tag"] == want and not dayids[f"{code}-s{k}"].get("prev")]
        t = hj((x.get("text") or "").strip()); cause = bool(x.get("cause"))
        if not ids or not t or (cause and word not in t) or (not cause and CAUSAL.search(t)) or price_only(t, pout.get('name', '')): continue
        rs.append({"text": t, "cause": cause, "cards": ids})
    return rs
def one(code, pool):
    j = json.load(open(f"{D}/judge/{code}.json", encoding="utf-8")); s = pool["stock"]; A = {a["id"]: a for a in pool["articles"]}
    used, items, skip, mixed, moved, span, wraps, usmove, rskip, wrapNo = set(), {"fresh": [], "day": []}, [], 0, 0, [], [], [], [], []
    close = datetime.fromisoformat(pool["close"]); T = lambda a: datetime.fromisoformat(a["time"])
    press_t = {a["title"]: a["press"] for a in A.values() if "press" in a}
    nopen = window.next_open(close)   # 다음 장 시작(장날 09:00, 휴장일 뺌 · 12/21)
    # 추가 회차 (00-방향 3-5-5 · 12/3): add/{r}/judge의 새 카드는 id {code}-a{r}-{순번}, attach는 기존 카드 sources 뒤에만 붙임
    # 마지막 장을 다룬 판이 이미 나간 뒤 범위(월요일 판·일요일 추가 회차 · 12/20 사용자)면 그 범위 카드는 wrap(장 중 칸으로 옮기기)을 안 받음
    cov = window.covered(mk, datetime.fromisoformat(col["window"]["start"]), close)
    entries = [(str(n), x, cov) for n, x in enumerate(j["news"], 1)]; attach = []
    for r in sorted(int(os.path.basename(p)) for p in glob.glob(f"{D}/add/*") if os.path.basename(p).isdigit() and os.path.exists(f"{p}/done.json")):
        aj = json.load(open(f"{D}/add/{r}/judge/{code}.json", encoding="utf-8")) if os.path.exists(f"{D}/add/{r}/judge/{code}.json") else {}
        try: acov = window.covered(mk, datetime.fromisoformat(json.load(open(f"{D}/add/{r}/collected.json", encoding="utf-8"))["window"]["start"]), close)
        except Exception: acov = False
        entries += [(f"a{r}-{n}", x, acov) for n, x in enumerate(aj.get("news", []), 1)]
        attach += [(r, cid, ids) for cid, ids in (aj.get("attach") or {}).items()]
        addstats.setdefault(r, {})[code] = {"news": len(aj.get("news", [])), "attach": sum(len(v) for v in (aj.get("attach") or {}).values()),
                                            "cutWhy": aj.get("cutWhy", {}), "cutWhyOther": sum(v not in ("다른 업종", "의견·추천·모음", "주가와 상관없음") for v in (aj.get("cutWhy") or {}).values())}
    allnews = [x for _, x, _ in entries]; byid = {}
    for n, x, xcov in entries:
        if x.get("kind") in ("null", "None", "", "none"): x["kind"] = None   # AI가 글자 "null"로 쓰는 실수
        bad = ("태그" if not (x.get("tag") in ("good", "bad", "unk") and x.get("kind") in (None, "plan", "forecast")) else
               "기사 번호" if not (x.get("ids") and all(i in A for i in x["ids"])) else
               "제목·해설" if not ((x.get("title") or "").strip() and ((x.get("why") or "").strip() or (x.get("impact") == "big" and x.get("tag") in ("good", "bad")))) else None)   # 큰 소식은 쓸 사실이 없으면 해설 비움 (3-30)
        if x.get("mixed"): mixed += 1; continue   # 증권사 전망이 엇갈리면 카드 안 만듦, 뺀 수만 셈 (I-5 수정 · 12/3)
        if bad: skip.append(f"{n}:{bad}"); continue   # 틀린 소식 하나만 뺌 (종목 전체 실패 X)
        arts = sorted((A[i] for i in x["ids"]), key=lambda a: a["time"]); used |= set(x["ids"])
        # 칸은 코드가 정함 (00-방향 3-9-1 · 12/3 사용자): 첫 기사 ≤ 마지막 장 마감 = day, 뒤 = fresh. AI는 장 마감 정리 기사(wrap)일 때만 fresh → day
        wrap = bool(x.get("wrap")) and T(arts[0]) < nopen and not xcov   # 마감 정리는 다음 장 열리기 전 기사만 (12/3 오판: 다음 날 장중 [특징주]를 wrap으로 day에 넣음)
        if x.get("wrap") and not wrap: wrapNo.append(f"{code}-{n}")
        slot = "day" if T(arts[0]) <= close or wrap else "fresh"
        if x.get("slot") in items and x["slot"] != slot: moved += 1
        if wrap and T(arts[0]) > close: wraps.append(f"{code}-{n}")   # AI가 장 마감 정리로 day에 옮긴 카드 (검수용)
        if T(arts[0]) <= close < T(arts[-1]) and not wrap: span.append(f"{code}-{n}")   # 마감 앞뒤 기사를 한 카드로 묶음 — 같은 사건인지 검수용
        imp = "big" if x.get("impact") == "big" and x["tag"] != "unk" else "small"   # 영향 크기 (I-1 · 12/3 기획): 빠지면 small, 중립은 언제나 small
        it = {"id": f"{code}-{n}", "tag": x["tag"], "kind": x.get("kind"), "impact": imp, "sectorNews": all(a["src"] in ("업종", "가까운업종", "미국", "시황") for a in arts),
              "first": arts[0]["time"], "title": hj(x["title"].strip()), "why": "" if imp == "big" and x["tag"] in ("good", "bad") and echo_title(x["why"], x["title"]) else x["why"].strip(),   # 큰 소식 해설이 제목 되풀이면 비움 ([3-30] · 12/29 QA)
              "sources": [src_of(a) for a in arts] + [r for r in x.get("rule_sources", []) if r.get("url") not in IMPACT_SRC]}   # 영향표 근거는 검수용 — 화면 출처에 안 넣음 (문서/45-영향표 [5-3-2] · 12/22 사용자)
        if any(a["src"] == "미국" for a in arts): it["origin"] = "us"   # 미국 배지 (I-2 · 12/3): 영어 기사가 하나라도 근거면
        if x.get("icon") in ICONS: it["icon"] = x["icon"]   # 목록 밖·빈 값은 버림 → 화면은 topic 아이콘 (3-28-1)
        it["topic"] = "overseas" if it.get("origin") == "us" else x.get("topic") if x.get("topic") in TOPICS else "other"   # 빠지거나 틀리면 other, 미국 근거면 overseas
        if x.get("usmove") and imp == "big": usmove.append(it["id"])   # 미국 ±2% 규칙(I-1-4)으로 big — 2주 검증에 따로 표시
        if slot == "day": it["top"] = bool(x.get("top"))
        items[slot].append(it); byid[n] = it
    for r, cid, ids in attach:   # 같은 일의 후속 기사: 기존 카드 출처에만 더함 (칸·tag·impact·why 그대로)
        it = byid.get(cid[1:] if cid.startswith("c") else cid); ids = [i for i in ids if i in A and i not in used]
        if not it or not ids: skip.append(f"attach {r}:{cid}"); continue
        used |= set(ids); it["sources"] += [src_of(A[i]) for i in sorted(ids, key=lambda i: A[i]["time"])]
    for it in items["fresh"] + items["day"]: it["sources"] = lead_first(it["sources"])
    ls = None
    r = col.get("prices", {}).get("rows", {}).get(code)
    if mk == "KR" and col.get("prices", {}).get("basDd") != f"{close:%Y%m%d}": r = None   # 지난 거래일 값이 아직 없음 → lastSession 비움 = 화면은 '오늘은 어떻게 될까?'만 (08 3장 ② · 12/4 사용자)
    if r:
        b = col["prices"]["basDd"]; f = float(r["FLUC_RT"])
        ls = {"date": f"{b[:4]}-{b[4:6]}-{b[6:]}", "label": f"{int(b[4:6])}/{int(b[6:])}", "dir": "up" if f > 0 else "down" if f < 0 else "flat",
              "flucRt": f, "close": int(r["TDD_CLSPRC"].replace(",", "")), "src": col["prices"].get("src", "KRX")}
    fresh = new([i for i in items["fresh"] if i["tag"] != "unk"]) + new([i for i in items["fresh"] if i["tag"] == "unk"])
    day, order = items["day"], {"up": ["good", "bad"], "down": ["bad", "good"]}.get(ls["dir"] if ls else "flat")
    mid = [i for i in day if not i["top"] and i["tag"] != "unk"]
    mid = sum((new([i for i in mid if i["tag"] == t]) for t in order), []) if order else new(mid)
    day = new([i for i in day if i["top"]]) + mid + new([i for i in day if not i["top"] and i["tag"] == "unk"])
    carry = prevday.carried(D, code, close) if cov else None   # 월요일 판: 금요일 장 칸·이유는 토요일 판 것 그대로 (12/20 사용자: "금요일에 등락 이유는 있어야 함")
    if cov:
        day = carry_day(code, carry[0]) if carry else []
    out = {"code": code, "name": s["name"], "market": mk, "sector": s["sector"], "asof": asof, "updated": updated, "lastSession": ls,
           "fresh": fresh, "day": day, "cut": len(A) - len(used & set(A))}
    if j.get("cutWhat"): out["cutWhat"] = j["cutWhat"]
    # "어제 왜…?" 이유 문장 (00-방향 3-32·3-32-1 · 12/3): AI가 judge news 번호로 근거를 댐 → 코드가 day 카드 id로 바꾸고 3-21 방향 거르기, 원인(cause) 문장 먼저, 최대 5개
    want = {"up": "good", "down": "bad"}.get(ls["dir"] if ls else "flat"); dayids = {i["id"]: i for i in day}; rs = []
    prev = dict(prevday.cards(D, code)); pr = []
    word = {"up": "올랐", "down": "내렸"}.get(ls["dir"] if ls else "flat")
    # 정리 때 KRX 값이 아직 없었으면 AI가 올랐다면/내렸다면 이유를 둘 다 써 둠(reasonsUp·reasonsDown) → 봉인 때 KRX 방향 쪽만 (12/15 사용자: 삼성전기 마감 기사 없어 빈 칸)
    if "reasonsUp" in j or "reasonsDown" in j:
        d0 = ls["dir"] if ls else None
        cand = j.get("reasonsUp") or [] if d0 == "up" else j.get("reasonsDown") or [] if d0 == "down" else (j.get("reasonsUp") or []) + (j.get("reasonsDown") or []) if d0 else []
    else: cand = j.get("reasons") or []
    if cov: cand = []   # 아래 지난 판 이유로 바꿈
    for x in cand:
        ids = [f"{code}-{k}" for k in x.get("news", []) if f"{code}-{k}" in dayids and (want is None or dayids[f"{code}-{k}"]["tag"] == want)]
        pids = [k for k in x.get("news", []) if str(k) in prev and (want is None or prev[str(k)]["tag"] == want)]   # 전날 판 fresh 카드 ([3-32] · 12/4)
        t = hj((x.get("text") or "").strip()); cause = bool(x.get("cause"))
        if not ids and pids and not t: rskip.append(f"근거:{t[:15]}"); continue
        if not ids and pids: pr.append({"text": t, "cause": cause, "pids": pids}); continue
        if not ids or not t: rskip.append(f"근거:{t[:15]}"); continue
        if cause and word and word not in t: rskip.append(f"방향:{t[:15]}"); continue   # 원인 문장 방향이 그날 등락과 다르면 뺌
        if not cause and CAUSAL.search(t): rskip.append(f"인과:{t[:15]}"); continue   # 원인이 아닌 문장에 원인 말 (3-32-3)
        if price_only(t, s["name"]): rskip.append(f"주가만:{t[:15]}"); continue   # 주가 움직임만 되풀이 ([3-32-8] · 12/24 사용자)
        rs.append({"text": t, "cause": cause, "cards": ids})
    if not rs and not any(i["tag"] == want for i in day if not i.get("prev")):   # 같은 방향 장 중 카드가 하나도 없을 때만 ([3-32] · 12/8 검수: 현대차 day 악재 4개인데 p카드로 씀) 전날 판 '오늘 소식' 근거 문장을 씀 — 그 카드를 day 끝에 prev 표시로 붙여 출처가 보이게
        for x in pr:
            if x["cause"] and word and word not in x["text"]: rskip.append(f"방향:{x['text'][:15]}"); continue
            if not x["cause"] and CAUSAL.search(x["text"]): rskip.append(f"인과:{x['text'][:15]}"); continue
            if price_only(x["text"], s["name"]): rskip.append(f"주가만:{x['text'][:15]}"); continue
            cid = []
            for k in x["pids"]:
                c = dict(prev[str(k)], id=f"{code}-{k}", prev=True); cid.append(c["id"])
                if c["id"] not in dayids: day.append(c); dayids[c["id"]] = c
            rs.append({"text": x["text"], "cause": x["cause"], "cards": cid, "prev": True})
    else: rskip += [f"전날:{x['text'][:15]}" for x in pr]
    if cov:   # 이 판의 AI 이유·전날 판 근거는 안 씀 — 마지막 장 뒤 소식은 그 장의 이유가 될 수 없음. 지난 판(같은 장) 이유를 카드 id만 바꿔 씀
        rs = carry_reasons(code, carry, ls, day) if carry else []; rskip = [f"지난 판 이유 씀:{os.path.basename(carry[2])}"] if carry else ["지난 판 없음: 이유 비움"]
    rs = ([x for x in rs if x["cause"]] + [x for x in rs if not x["cause"]])[:5]
    out["reasons"] = [dict(n=k, **x) for k, x in enumerate(rs, 1)]
    json.dump(out, open(f"{OUT}/{code}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    us = {i for i, a in A.items() if a["src"] == "미국"}
    r = {"articles": len(A), "cut": out["cut"], "fresh": len(fresh), "day": len(day), "mixed": mixed,
         "topic": dict(Counter(i["topic"] for i in fresh + day)),
         "icon": dict(Counter(i.get("icon", "") for i in fresh + day)),   # "" = 빈 icon 수
         "brief": sum(any(A[x]["src"] == "시황" for x in n.get("ids", []) if x in A) for n in allnews if not n.get("mixed")),   # 시황 기사로 만든·묶인 카드 (4-1-3)
         "us": {"got": len(us), "cut": len(us - used), "cards": sum(any(a["src"] == "미국" for a in [A[x] for x in n.get("ids", []) if x in A]) for n in allnews if not n.get("mixed"))}}
    cw = {k: v for k, v in (j.get("cutWhy") or {}).items() if v not in ("다른 업종", "의견·추천·모음", "주가와 상관없음")}
    r["cutWhyOther"] = len(cw)   # 정한 세 이유 밖의 값 (검수용 · 12/3 기획) — 0이어도 적음
    r["slotMoved"] = moved   # AI 칸과 코드 칸이 다른 카드 수
    r["span"] = span   # 마감 앞뒤 기사를 묶은 카드 id (검사 목록) — 비어도 적음 (12/4 검수)
    r["wrap"] = wraps
    r["wrapRejected"] = wrapNo   # AI가 wrap을 붙였지만 다음 장 시작 뒤 기사라 fresh에 둔 카드
    if usmove: r["usmove"] = usmove
    r["pressArts"] = sum("press" in a for a in A.values())   # 언론사 RSS 본문을 맞춘 기사 수 (3-30 · 12/4)
    r["pressBig"] = [i["id"] for i in fresh + day if i["impact"] == "big" and any(press_t.get(s["title"]) for s in i["sources"])]   # 본문이 있던 큰 카드
    if outletFix: r["outletFix"] = sorted(set(outletFix)); outletFix.clear()
    if outletNo: r["outletNoSite"] = sorted(set(outletNo)); outletNo.clear()
    left = [i["id"] for i in fresh + day if HJ.search(i["title"])] + [f"{code}-r{x['n']}" for x in out["reasons"] if HJ.search(x["text"])]
    if left: r["hanjaLeft"] = left   # 표에 없는 한자가 남은 카드 id (reasons는 {code}-r{n})
    r["reasons"] = len(out["reasons"])
    r["reasonsPrev"] = sum(bool(x.get("prev")) for x in out["reasons"])   # 전날 판 '오늘 소식'을 근거로 쓴 문장 수 ([3-32] · 12/4)
    if rskip: r["reasonsSkipped"] = rskip
    if skip: r["skipped"] = skip; print("  뺀 소식", code, skip)
    return r
for code, pool in pools.items():
    s = pool["stock"]; ok = True
    try: stats[code] = one(code, pool)
    except Exception as e: ok = False; stats[code] = {"error": f"{type(e).__name__}: {e}"[:200]}
    print(code, s["name"], "OK" if ok else "실패", stats[code])
    idx.append({"code": code, "name": s["name"], "sector": s["sector"], "aliases": s.get("aliases", []), "ready": ok})
idx.sort(key=lambda x: x["name"])
_t = _dt.datetime.fromisoformat(updated).date()
cal = {"holidays": sorted(d.isoformat() for d in window.HOL_KR if d.weekday() < 5 and _t <= d <= _t + _dt.timedelta(days=60))} if mk == "KR" else {}   # 쉬는 날 띠: 주말 아닌 휴장일, 잠근 날부터 60일 — 화면이 보는 날 기준으로 '오늘 휴장·다음 장' 계산 (config/holidays.json · 12/21 프론트)
json.dump({"market": mk, "asof": asof, "updated": updated, **cal, "stocks": idx}, open(f"{OUT}/index-{mk}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(stats, open(f"{D}/build-stats.json", "w"), ensure_ascii=False)
for r, v in addstats.items(): json.dump(v, open(f"{D}/add/{r}/build-stats.json", "w"), ensure_ascii=False)   # 추가 회차 검수용 (cutWhy·새 카드·attach 수)
