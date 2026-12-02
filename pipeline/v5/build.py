# v5 결과 만들기 (코드만): AI 판단(judge/{code}.json) + pool.json + collected.json → 종목 JSON + index-{시장}.json (08-정리규칙 4·6장)
# 판단 파일이 없거나 틀리면 그 종목은 ready:false, 종목 파일 안 만듦 (지난 정리 안 보여 줌)
# 사용: python3 pipeline/v5/build.py <날짜 폴더(collected.json·pool.json·judge/)> <출력 폴더>
import json, os, sys
D, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
col = json.load(open(f"{D}/collected.json", encoding="utf-8")); pools = json.load(open(f"{D}/pool.json", encoding="utf-8"))
mk = col["market"]; asof = col["collected"][:19] + "+09:00"; idx = []; stats = {}
new = lambda L: sorted(L, key=lambda i: i["first"], reverse=True)
def one(code, pool):
    j = json.load(open(f"{D}/judge/{code}.json", encoding="utf-8")); s = pool["stock"]; A = {a["id"]: a for a in pool["articles"]}
    used, items = set(), {"fresh": [], "day": []}
    for n, x in enumerate(j["news"], 1):
        assert x["slot"] in items and x["tag"] in ("good", "bad", "unk") and x.get("kind") in (None, "plan", "forecast"), f"칸·태그 틀림 {n}"
        assert x["ids"] and all(i in A for i in x["ids"]), f"없는 기사 번호 {n}"
        assert x["title"].strip() and x["why"].strip(), f"제목·해설 빔 {n}"
        arts = sorted((A[i] for i in x["ids"]), key=lambda a: a["time"]); used |= set(x["ids"])
        it = {"id": f"{code}-{n}", "tag": x["tag"], "kind": x.get("kind"), "sectorNews": all(a["src"] == "업종" for a in arts),
              "first": arts[0]["time"], "title": x["title"].strip(), "why": x["why"].strip(),
              "sources": [{"outlet": a["outlet"], "title": a["title"], "url": a["url"], "time": a["time"]} for a in arts] + x.get("rule_sources", [])}
        if x["slot"] == "day": it["top"] = bool(x.get("top"))
        items[x["slot"]].append(it)
    ls = None
    r = col.get("prices", {}).get("rows", {}).get(code)
    if r:
        b = col["prices"]["basDd"]; f = float(r["FLUC_RT"])
        ls = {"date": f"{b[:4]}-{b[4:6]}-{b[6:]}", "label": f"{int(b[4:6])}/{int(b[6:])}", "dir": "up" if f > 0 else "down" if f < 0 else "flat",
              "flucRt": f, "close": int(r["TDD_CLSPRC"].replace(",", "")), "src": col["prices"].get("src", "KRX")}
    fresh = new([i for i in items["fresh"] if i["tag"] != "unk"]) + new([i for i in items["fresh"] if i["tag"] == "unk"])
    day, order = items["day"], {"up": ["good", "bad"], "down": ["bad", "good"]}.get(ls["dir"] if ls else "flat")
    mid = [i for i in day if not i["top"] and i["tag"] != "unk"]
    mid = sum((new([i for i in mid if i["tag"] == t]) for t in order), []) if order else new(mid)
    day = new([i for i in day if i["top"]]) + mid + new([i for i in day if not i["top"] and i["tag"] == "unk"])
    out = {"code": code, "name": s["name"], "market": mk, "sector": s["sector"], "asof": asof, "lastSession": ls,
           "fresh": fresh, "day": day, "cut": len(A) - len(used & set(A))}
    if j.get("cutWhat"): out["cutWhat"] = j["cutWhat"]
    json.dump(out, open(f"{OUT}/{code}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return {"articles": len(A), "cut": out["cut"], "fresh": len(fresh), "day": len(day)}
for code, pool in pools.items():
    s = pool["stock"]; ok = True
    try: stats[code] = one(code, pool)
    except Exception as e: ok = False; stats[code] = {"error": f"{type(e).__name__}: {e}"[:200]}
    print(code, s["name"], "OK" if ok else "실패", stats[code])
    idx.append({"code": code, "name": s["name"], "sector": s["sector"], "aliases": s.get("aliases", []), "ready": ok})
idx.sort(key=lambda x: x["name"])
json.dump({"market": mk, "asof": asof, "stocks": idx}, open(f"{OUT}/index-{mk}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(stats, open(f"{D}/build-stats.json", "w"), ensure_ascii=False)
