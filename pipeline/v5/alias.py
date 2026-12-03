# 줄임말 기사 함께 넘기기 (00-방향 4-1-6 · 12/3 사용자): 모든 종목·업종·시황 검색분 중 제목에 그 종목 이름이나 줄임말이 있는 기사
# 검색어는 그대로 — 호출 추가 없음. 줄임말은 config/v5/stocks.json의 title_aliases (화면 검색용 aliases와 따로)
def hits(s, col):
    keys = [s["name"]] + s.get("title_aliases", [])
    pool = [a for v in col["stocks"].values() for a in v["articles"]] + [a for L in col.get("sectors", {}).values() for x in L for a in x["articles"]] + [a for x in col.get("brief", []) for a in x["articles"]]
    out, seen = [], set()
    for a in pool:
        if a["url"] not in seen and any(k in a["title"] for k in keys): seen.add(a["url"]); out.append(a)
    return out
