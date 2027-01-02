# v5 추가 회차 준비 (00-방향 3-5-5 · 12/3 사용자): 같은 날 손으로 다시 돌릴 때 저장한 기사·카드는 그대로 두고 새 기사만 붙임
# 사용: python3 pipeline/v5/prep_add.py <날짜 폴더(collected.json·pool.json·judge/)> <새로 받은 collected.json>
# 결과: pool.json에 새 기사를 이어 번호로 붙임 · add/{n}/in/{코드}.txt(기존 카드 목록 + 새 기사) · add/{n}/collected.json · 날짜 폴더 collected.json의 마감(window.end) 갱신
# 새 기사가 하나도 없으면 아무것도 안 바꾸고 종료 코드 3
import json, os, re, sys, glob, datetime as dt
sys.path.insert(0, os.path.dirname(__file__)); import alias, window, press
D, NEW = sys.argv[1], sys.argv[2]
CFG = json.load(open(os.path.join(os.path.dirname(__file__), "../../config/v5/stocks.json"), encoding="utf-8"))
NEAR = json.load(open(os.path.join(os.path.dirname(__file__), "../../config/v5/impact.json"), encoding="utf-8")).get("near", {})   # 가까운 업종 [4-3-2]
ld = lambda p: json.load(open(p, encoding="utf-8"))
col, new, pool = ld(f"{D}/collected.json"), ld(NEW), ld(f"{D}/pool.json")
mk = col["market"]; start, end = (dt.datetime.fromisoformat(new["window"][k]) for k in ("start", "end"))
rounds = sorted(int(os.path.basename(p)) for p in glob.glob(f"{D}/add/*") if os.path.basename(p).isdigit())
n = (rounds[-1] if rounds else 0) + 1; A = f"{D}/add/{n}"

def cards(code):
    """지금까지 만든 카드 (번호, 제목). 번호: 첫 회차 c{순번}, 추가 회차 a{회차}-{순번} — build.py 카드 id와 같은 규칙"""
    out = []
    j = f"{D}/judge/{code}.json"
    if os.path.exists(j):
        out += [(f"c{i}", x.get("title", "")) for i, x in enumerate(ld(j).get("news", []), 1) if not x.get("mixed")]
    for r in rounds:
        j = f"{D}/add/{r}/judge/{code}.json"
        if os.path.exists(j):
            out += [(f"a{r}-{i}", x.get("title", "")) for i, x in enumerate(ld(j).get("news", []), 1) if not x.get("mixed")]
    return out

# 마지막 장을 다룬 판이 이미 나간 뒤 범위면(일요일 주말 소식 · 손으로 돌린 추가 회차) 다음 장 시작 전 한국 장 등락 기사는 그 장 되풀이 → 뺌 (prep.py와 같은 거르기 · [3-9] · 12/20)
OLDMOVE = re.compile(r"마감|추락|후퇴|사이드카|폭락|급락|급등|와르르|검은 금요일|하락 전환|상승 전환|휘청|출렁|요동|[↓↑]|\d+(\.\d+)?\s*%\s*(대\s*)?(하락|상승|급락|급등|폭락|폭등|약세|강세|내려|내린|올라|오른|떨어|뛰)")
USW = re.compile(r"뉴욕|미국|나스닥|다우|S&P|필라델피아|월가|Nasdaq|Dow|Wall")
added, total, dropped = {}, 0, 0
for s in CFG[mk]:
    code = s["code"]; p = pool[code]; st = new["stocks"].get(code, {"articles": []})
    close = dt.datetime.fromisoformat(p["close"]); cov = window.covered(mk, start, close); nopen = window.next_open(close)
    seen = {a["title"].strip() for a in p["articles"]}; nid = max([a["id"] for a in p["articles"]] or [0])
    lists = [("종목", st["articles"])] + [("업종" if re.search(r"[가-힣]", x["query"]) else "미국", x["articles"]) for x in new["sectors"].get(s["sector"], [])]
    lists.insert(1, ("종목", alias.hits(s, new)))   # 줄임말 기사 (4-1-6)
    lists += [("가까운업종", x["articles"]) for ns in NEAR.get(s["code"], {}).get("sectors", []) for x in new["sectors"].get(ns, []) if re.search(r"[가-힣]", x["query"])]   # 가까운 업종의 한국 업종 기사 — 업종 전체 소식만 AI가 남김 (문서/45-영향표 [4-3-2] · 12/22 사용자: 반도체 수출통제법 가결 때 삼성전기 −6.8%)
    lists += [("시황", x["articles"]) for x in new.get("brief", [])]
    arts = []
    for src, lst in lists:
        for a in lst:
            t = dt.datetime.fromisoformat(a["time"]); key = a["title"].strip()
            if not (start < t <= end) or key in seen: continue
            if cov and src in ("종목", "업종", "가까운업종", "시황") and t < nopen and OLDMOVE.search(key) and not USW.search(key): dropped += 1; continue
            seen.add(key); arts.append(dict(a, src=src, round=n))
    arts.sort(key=lambda a: a["time"])
    for a in arts: nid += 1; a["id"] = nid
    added[code] = arts; total += len(arts)
if dropped: print("지난 판에서 다룬 장 등락 기사 뺌", dropped)
if not total: print("새 기사 없음 — 추가 회차 안 만듦"); sys.exit(3)

PIX = press.index(new.get("press"))   # 이번 회차에 받은 언론사 RSS 본문: 제목으로 맞춤
os.makedirs(f"{A}/in", exist_ok=True)
for s in CFG[mk]:
    code = s["code"]; pool[code]["articles"] += added[code]
    with open(f"{A}/in/{code}.txt", "w", encoding="utf-8") as f:
        f.write(f"# {s['name']} ({s['sector']}) {mk} · 추가 회차 {n} · 새로 받은 범위 {start:%m/%d %H:%M}~{end:%m/%d %H:%M} · 마지막 장 마감 {dt.datetime.fromisoformat(pool[code]['close']):%m/%d %H:%M} (한국 시간){' · 마지막 장은 지난 판에서 다룸(wrap 안 씀)' if window.covered(mk, start, dt.datetime.fromisoformat(pool[code]['close'])) else ''}\n")
        f.write("# 기존 카드 (번호|제목) — 바꾸지 않음. 같은 일의 후속 기사면 attach로 이 번호에 붙임\n")
        for cid, title in cards(code): f.write(f"{cid}|{title}\n")
        f.write("# 새 기사: 번호|시각(한국)|종류(종목·업종·미국·시황·공시)|매체|제목\n")
        for a in added[code]: f.write(f"{a['id']}|{a['time'][5:16].replace('T', ' ')}|{a['src']}|{a['outlet']}|{a['title']}\n")
    body = [(a, PIX[press.key(a["title"])]) for a in added[code] if press.key(a["title"]) in PIX]   # 큰 소식 해설용 본문 — 첫 회차(prep.py)와 같게 (00-방향 3-30 · 12/4 사용자, 추가 회차는 빠져 있었음 · 2027-01-02 QA)
    for a, (pn, _) in body: a["press"] = pn
    os.makedirs(f"{A}/body", exist_ok=True)
    with open(f"{A}/body/{code}.txt", "w", encoding="utf-8") as f:
        f.write("# 기사 번호|언론사 RSS|본문(RSS 안 요약·본문, 기사 페이지 아님)\n")
        for a, (pn, b) in body: f.write(f"{a['id']}|{pn}|{b}\n")
    print(code, s["name"], "새 기사", len(added[code]), "본문", len(body))
json.dump(new, open(f"{A}/collected.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(pool, open(f"{D}/pool.json", "w", encoding="utf-8"), ensure_ascii=False)
col["window"]["end"] = new["window"]["end"]; col.setdefault("rounds", []).append({"n": n, "start": new["window"]["start"], "end": new["window"]["end"], "collected": new["collected"], "articles": total})
json.dump(col, open(f"{D}/collected.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("추가 회차", n, "새 기사", total)
