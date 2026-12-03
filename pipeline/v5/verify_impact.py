# 영향 크기 검증 기록 (08-정리규칙 I-1 · 12/3 기획, 2주): 지난 업데이트의 big 카드(호재·악재)가 그다음 장 등락과 맞았는지
# 이번 회 collected.json의 KRX 값(= 지난 업데이트 뒤 열린 장)으로 지난 회 out/의 big 카드를 채점 → 표준 출력에 JSON 줄들
# 사용: python3 pipeline/v5/verify_impact.py <이번 날짜 폴더> <지난 날짜 폴더>
import glob, json, os, sys
cur, prev = sys.argv[1], sys.argv[2]
p = json.load(open(f"{cur}/collected.json", encoding="utf-8")).get("prices", {}); b = p.get("basDd")
if not b: sys.exit()
nd = f"{b[:4]}-{b[4:6]}-{b[6:]}"
bs = json.load(open(f"{prev}/build-stats.json", encoding="utf-8")) if os.path.exists(f"{prev}/build-stats.json") else {}
US = {i for v in bs.values() if isinstance(v, dict) for i in v.get("usmove", [])}   # 미국 ±2% 규칙 카드 (I-1-4)
for f in sorted(glob.glob(f"{prev}/out/*.json")):
    if os.path.basename(f).startswith("index-"): continue
    d = json.load(open(f, encoding="utf-8"))
    if d.get("lastSession") and d["lastSession"]["date"] >= nd: continue   # 그다음 장 값이 아직 없음
    r = p["rows"].get(d["code"])
    if not r: continue
    fl = float(r["FLUC_RT"])
    for c in d["fresh"] + d["day"]:
        if c.get("impact") == "big" and c["tag"] in ("good", "bad"):
            hit = (fl > 0 and c["tag"] == "good") or (fl < 0 and c["tag"] == "bad")
            print(json.dumps({"code": d["code"], "date": os.path.basename(prev.rstrip("/")), "card": c["id"], "tag": c["tag"], "impact": "big",
                              "slot": "fresh" if c in d["fresh"] else "day", "next_date": nd, "next_fluc": fl, "match": hit if fl else None, "rule": "us2pct" if c["id"] in US else "kind"}, ensure_ascii=False))
