# v5 정리 준비 (코드만): collected.json → 종목마다 AI가 읽을 목록(in/{code}.txt) + pool.json
# 08-정리규칙 3장 ②: 첫 보도가 지난 마감(window start) 이전이면 이번 업데이트 아님 → 여기서 뺌. 같은 제목은 한 번만
# 사용: python3 pipeline/v5/prep.py collected.json <출력 폴더>
import json, os, re, sys, datetime as dt
sys.path.insert(0, os.path.dirname(__file__)); import window, alias, press, prevday
CFG = json.load(open(os.path.join(os.path.dirname(__file__), "../../config/v5/stocks.json"), encoding="utf-8"))
col = json.load(open(sys.argv[1], encoding="utf-8")); out = sys.argv[2]; os.makedirs(f"{out}/in", exist_ok=True)
mk = col["market"]; W = {k: dt.datetime.fromisoformat(v) for k, v in col["window"].items() if k != "date"}
end = min(dt.datetime.fromisoformat(col["collected"]), W["end"])   # 늦게 돌아도 받기 마감은 그날 마감(한국 07:00) 고정 (08-정리규칙 1장 · 12/3 검수)
close = W["close"]   # 마지막 장 = 시장 달력(전 평일) 15:30 — KRX 값 날짜로 정하지 않음 (08 3장 ② · 12/4 사용자: 값이 늦게 와도 칸 나누기는 맞게)
pool = {}
PIX = press.index(col.get("press"))   # 언론사 RSS 본문: 제목으로 맞춤 (3-30 · 12/4)
def mv(code):   # 마지막 장 등락 (3-32 이유 문장 방향용)
    r = col.get("prices", {}).get("rows", {}).get(code)
    if mk == "KR" and col.get("prices", {}).get("basDd") != f"{close:%Y%m%d}": return " · 마지막 장 등락 아직 없음"   # KRX 값이 아직 안 옴 (12/4)
    if not r: return ""
    f = float(r["FLUC_RT"]); return f" · 마지막 장 등락 {f:+.2f}% ({'올랐음' if f > 0 else '내렸음' if f < 0 else '그대로'})"
for s in CFG[mk]:
    st = col["stocks"][s["code"]]; arts, seen = [], set()
    lists = [("종목", st["articles"])] + [("업종" if re.search(r"[가-힣]", x["query"]) else "미국", x["articles"]) for x in col["sectors"].get(s["sector"], [])]
    lists.insert(1, ("종목", alias.hits(s, col)))   # 제목에 이름·줄임말이 있는 다른 검색분 기사 (4-1-6), 같은 제목은 아래에서 한 번만
    lists += [("시황", x["articles"]) for x in col.get("brief", [])]   # 시장 전체 시황 기사 (4-1-3 · 12/3)
    lists.append(("공시", [{"title": f'{f["form"]} {f["desc"] or ""}'.strip(), "outlet": "SEC EDGAR", "url": f["url"], "time": f["time"]} for f in st.get("filings") or []]))
    for src, lst in lists:
        for a in lst:
            t = dt.datetime.fromisoformat(a["time"]); key = a["title"].strip()
            if not (W["start"] < t <= end) or key in seen: continue
            seen.add(key); arts.append(dict(a, src=src))
    arts.sort(key=lambda a: a["time"])
    for i, a in enumerate(arts, 1): a["id"] = i
    pool[s["code"]] = {"stock": s, "market": mk, "close": close.isoformat(), "articles": arts}
    with open(f"{out}/in/{s['code']}.txt", "w", encoding="utf-8") as f:
        f.write(f"# {s['name']} ({s['sector']}) {mk} · 받은 범위 {W['start']:%m/%d %H:%M}~{end:%m/%d %H:%M} · 마지막 장 마감 {close:%m/%d %H:%M} (한국 시간){mv(s['code'])}\n")
        f.write("# 번호|시각(한국)|종류(종목·업종·미국·시황·공시)|매체|제목\n")
        for a in arts: f.write(f"{a['id']}|{a['time'][5:16].replace('T', ' ')}|{a['src']}|{a['outlet']}|{a['title']}\n")
        pc = prevday.cards(out, s["code"])
        if pc:   # 전날 판 '오늘 소식' — 카드로 만들지 않음. 등락 이유 근거가 0개일 때만 ⑦에서 씀 ([3-32] · 12/4 사용자)
            f.write("# 전날 판 '오늘 소식' (카드 만들지 말 것 · ⑦ 이유 근거가 0개일 때만): p번호|tag|제목\n")
            for pid, c in pc: f.write(f"{pid}|{c.get('tag')}|{c.get('title')}\n")
        pt = prevday.titles(out, s["code"])
        if pt:   # 지난 판에 이미 나온 일 — 같은 일이면 새 카드 만들지 않음 ([3-9] · 12/8 검수)
            f.write("# 지난 판 카드 (이미 나온 일 · 같은 일의 되풀이 기사면 새 카드 만들지 말 것): 날짜|제목\n")
            for d, t in pt: f.write(f"{d}|{t}\n")
    body = [(a, PIX[press.key(a["title"])]) for a in arts if press.key(a["title"]) in PIX]
    for a, (n, _) in body: a["press"] = n   # 본문 맞춘 기사 표시 (회차 기록용, 본문은 pool에 안 넣음)
    os.makedirs(f"{out}/body", exist_ok=True)
    with open(f"{out}/body/{s['code']}.txt", "w", encoding="utf-8") as f:   # in/ 밖에 둠: 정리가 in/*.txt를 종목 목록으로 읽음   # 큰 소식 해설용 본문 — 언론사 RSS 안 글자만, 비공개 저장소에만
        f.write("# 기사 번호|언론사 RSS|본문(RSS 안 요약·본문, 기사 페이지 아님)\n")
        for a, (n, b) in body: f.write(f"{a['id']}|{n}|{b}\n")
    print(s["code"], s["name"], {k: sum(a["src"] == k for a in arts) for k in ("종목", "업종", "미국", "공시")}, "본문", len(body))
json.dump(pool, open(f"{out}/pool.json", "w", encoding="utf-8"), ensure_ascii=False)
