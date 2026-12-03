# 장중 언론사 RSS 쌓기 (00-방향 3-30 · 08-정리규칙 '언론사 자체 RSS' · 12/4 사용자): 피드에 몇 시간치만 남아서 장중 매시 받아 둠 → 다음 날 06:30 모으기가 합쳐 큰 카드와 맞춤
# RSS만 받음(기사 페이지 안 엶) · robots.txt는 press.fetch_all이 매번 확인 · 결과는 비공개 저장소에만
# 사용: python3 pipeline/v5/press_stash.py <쌓을 폴더(예: data/press/KR)>  → {폴더}/{날짜}/{HHMM}.json
import json, os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(__file__)); import press
now = dt.datetime.now(press.KST); d = f"{sys.argv[1]}/{now:%Y-%m-%d}"; os.makedirs(d, exist_ok=True)
r = press.fetch_all()
json.dump(r, open(f"{d}/{now:%H%M}.json", "w", encoding="utf-8"), ensure_ascii=False)
print("언론사 RSS", {k: v["n"] if not v["err"] else v["err"] for k, v in r.items()})
