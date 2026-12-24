# v5 정리 준비 (코드만): collected.json → 종목마다 AI가 읽을 목록(in/{code}.txt) + pool.json
# 08-정리규칙 3장 ②: 첫 보도가 지난 마감(window start) 이전이면 이번 업데이트 아님 → 여기서 뺌. 같은 제목은 한 번만
# 사용: python3 pipeline/v5/prep.py collected.json <출력 폴더>
import json, os, re, sys, datetime as dt
sys.path.insert(0, os.path.dirname(__file__)); import window, alias, press, prevday
CFG = json.load(open(os.path.join(os.path.dirname(__file__), "../../config/v5/stocks.json"), encoding="utf-8"))
NEAR = json.load(open(os.path.join(os.path.dirname(__file__), "../../config/v5/impact.json"), encoding="utf-8")).get("near", {})   # 가까운 업종 (문서/45-영향표 [4-3-2] · 12/22 사용자)
col = json.load(open(sys.argv[1], encoding="utf-8")); out = sys.argv[2]; os.makedirs(f"{out}/in", exist_ok=True)
mk = col["market"]; W = {k: dt.datetime.fromisoformat(v) for k, v in col["window"].items() if k != "date"}
end = min(dt.datetime.fromisoformat(col["collected"]), W["end"])   # 받기 마감 = collect가 정한 끝(정기 = 모은 시각 · 12/21 사용자, 손으로 = min(돌린 시각, 15:30))
close = W["close"]   # 마지막 장 = 시장 달력(전 평일) 15:30 — KRX 값 날짜로 정하지 않음 (08 3장 ② · 12/4 사용자: 값이 늦게 와도 칸 나누기는 맞게)
pool = {}
PIX = press.index(col.get("press"))   # 언론사 RSS 본문: 제목으로 맞춤 (3-30 · 12/4)
def mv(code):   # 마지막 장 등락 (3-32 이유 문장 방향용)
    r = col.get("prices", {}).get("rows", {}).get(code)
    if mk == "KR" and col.get("prices", {}).get("basDd") != f"{close:%Y%m%d}": return " · 마지막 장 등락 아직 없음"   # KRX 값이 아직 안 옴 (12/4)
    if not r: return ""
    f = float(r["FLUC_RT"]); return f" · 마지막 장 등락 {f:+.2f}% ({'올랐음' if f > 0 else '내렸음' if f < 0 else '그대로'})"
# 옛 기사 다시 올림 거르기 (12/8 검수: 이투데이 12/06 75건 — 잘린 제목·옛 일): 한 매체가 하루에 고유 제목 20개 이상이고 그중 30% 이상이 20자 이하로 잘렸으면 그 매체·날짜를 뺌
from collections import defaultdict
_od = defaultdict(set)
for _l in [x["articles"] for x in col["stocks"].values()] + [x["articles"] for v in col["sectors"].values() for x in v] + [x["articles"] for x in col.get("brief", [])]:
    for a in _l: _od[(a.get("outlet"), a["time"][:10])].add(a["title"].strip())
REIDX = {k for k, v in _od.items() if len(v) >= 20 and sum(len(t) <= 20 for t in v) >= 0.3 * len(v)}
if REIDX: print("옛 기사 다시 올림으로 뺌:", sorted(REIDX))
# 지난 장보다 앞선 장의 등락 기사 거르기 ([3-9] · 12/8 검수): 마지막 장이 열리기(그날 09:00) 전 시각의 종목·업종 기사 중 마감·등락률 제목은 그 앞 장 이야기 → 이번 업데이트 아님
OPEN = close.replace(hour=9, minute=0)
# 마지막 장을 다룬 판이 이미 나갔으면(월요일 판 = 토 07:00부터 · 12/20 사용자) 다음 장 시작 전 한국 장 등락 기사는 모두 그 장(이미 다룸) 이야기 → 뺌. 이유 문장도 안 씀(build.py가 지난 판 것을 씀)
COVERED = window.covered(mk, W["start"], close); NOPEN = window.next_open(close)
OLDMOVE = re.compile(r"마감|추락|후퇴|사이드카|폭락|급락|급등|와르르|검은 금요일|하락 전환|상승 전환|휘청|출렁|요동|[↓↑]|\d+(\.\d+)?\s*%\s*(대\s*)?(하락|상승|급락|급등|폭락|폭등|약세|강세|내려|내린|올라|오른|떨어|뛰)")
USW = re.compile(r"뉴욕|미국|나스닥|다우|S&P|필라델피아|월가|Nasdaq|Dow|Wall")
dropped = defaultdict(int)
for s in CFG[mk]:
    st = col["stocks"][s["code"]]; arts, seen = [], set()
    lists = [("종목", st["articles"])] + [("업종" if re.search(r"[가-힣]", x["query"]) else "미국", x["articles"]) for x in col["sectors"].get(s["sector"], [])]
    lists.insert(1, ("종목", alias.hits(s, col)))   # 제목에 이름·줄임말이 있는 다른 검색분 기사 (4-1-6), 같은 제목은 아래에서 한 번만
    lists += [("가까운업종", x["articles"]) for ns in NEAR.get(s["code"], {}).get("sectors", []) for x in col["sectors"].get(ns, []) if re.search(r"[가-힣]", x["query"])]   # 가까운 업종의 한국 업종 기사 — 업종 전체 소식만 AI가 남김 (문서/45-영향표 [4-3-2] · 12/22 사용자: 반도체 수출통제법 가결 때 삼성전기 −6.8%)
    lists += [("시황", x["articles"]) for x in col.get("brief", [])]   # 시장 전체 시황 기사 (4-1-3 · 12/3)
    lists.append(("공시", [{"title": f'{f["form"]} {f["desc"] or ""}'.strip(), "outlet": "SEC EDGAR", "url": f["url"], "time": f["time"]} for f in st.get("filings") or []]))
    for src, lst in lists:
        for a in lst:
            t = dt.datetime.fromisoformat(a["time"]); key = a["title"].strip()
            if not (W["start"] < t <= end) or key in seen: continue
            if (a.get("outlet"), a["time"][:10]) in REIDX: dropped["옛 기사 다시 올림"] += 1; continue
            if src in ("종목", "업종", "가까운업종", "시황") and (t < OPEN or COVERED and t < NOPEN) and OLDMOVE.search(key) and not USW.search(key): dropped["앞 장 등락"] += 1; continue   # 미국 장 마감은 다음 한국 장에 영향 → 남김
            seen.add(key); arts.append(dict(a, src=src))
    arts.sort(key=lambda a: a["time"])
    for i, a in enumerate(arts, 1): a["id"] = i
    pool[s["code"]] = {"stock": s, "market": mk, "close": close.isoformat(), "articles": arts}
    with open(f"{out}/in/{s['code']}.txt", "w", encoding="utf-8") as f:
        f.write(f"# {s['name']} ({s['sector']}) {mk} · 받은 범위 {W['start']:%m/%d %H:%M}~{end:%m/%d %H:%M} · 마지막 장 마감 {close:%m/%d %H:%M} (한국 시간){mv(s['code'])}{' · 마지막 장은 지난 판에서 다룸(wrap·이유 안 씀)' if COVERED else ''}\n")
        f.write("# 번호|시각(한국)|종류(종목·업종·가까운업종·미국·시황·공시)|매체|제목\n")
        for a in arts: f.write(f"{a['id']}|{a['time'][5:16].replace('T', ' ')}|{a['src']}|{a['outlet']}|{a['title']}\n")
        pc = [] if COVERED else prevday.cards(out, s["code"])   # 이유를 안 쓰는 판이면 전날 판 근거도 안 줌
        if pc:   # 전날 판 '오늘 소식' — 카드로 만들지 않음. 등락 이유 근거가 0개일 때만 ⑦에서 씀 ([3-32] · 12/4 사용자)
            f.write("# 전날 판 '오늘 소식' (카드 만들지 말 것 · ⑦ 이유 근거가 0개일 때만): p번호|tag|제목\n")
            for pid, c in pc: f.write(f"{pid}|{c.get('tag')}|{c.get('title')}\n")
        pt = prevday.titles(out, s["code"], start=W["start"])   # 이번 범위 안에서 붙인 추가 회차(일요일 주말 소식)는 빼고 — 월요일 판에 다시 나옴
        if pt:   # 지난 판에 이미 나온 일 — 같은 일이면 새 카드 만들지 않음 ([3-9] · 12/8 검수)
            f.write("# 지난 판 카드 (이미 나온 일 · 같은 일의 되풀이 기사면 새 카드 만들지 말 것): 날짜|제목\n")
            for d, t in pt: f.write(f"{d}|{t}\n")
    body = [(a, PIX[press.key(a["title"])]) for a in arts if press.key(a["title"]) in PIX]
    for a, (n, _) in body: a["press"] = n   # 본문 맞춘 기사 표시 (회차 기록용, 본문은 pool에 안 넣음)
    os.makedirs(f"{out}/body", exist_ok=True)
    with open(f"{out}/body/{s['code']}.txt", "w", encoding="utf-8") as f:   # in/ 밖에 둠: 정리가 in/*.txt를 종목 목록으로 읽음   # 큰 소식 해설용 본문 — 언론사 RSS 안 글자만, 비공개 저장소에만
        f.write("# 기사 번호|언론사 RSS|본문(RSS 안 요약·본문, 기사 페이지 아님)\n")
        for a, (n, b) in body: f.write(f"{a['id']}|{n}|{b}\n")
    print(s["code"], s["name"], {k: sum(a["src"] == k for a in arts) for k in ("종목", "업종", "가까운업종", "미국", "공시")}, "본문", len(body))
json.dump(pool, open(f"{out}/pool.json", "w", encoding="utf-8"), ensure_ascii=False)
if dropped: print("prep에서 뺌", dict(dropped))
