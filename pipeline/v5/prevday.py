# 전날 판 '오늘 소식'(fresh) 카드 — 등락 이유 근거가 0개일 때만 근거로 씀 (문서/40-소식규칙 [3-32] · 12/4 사용자)
# 전날 판 = 같은 시장 폴더에서 이 날짜보다 앞선 가장 최근 날짜 중 out/{코드}.json이 있는 곳 (봉인·배포된 판)
import glob, json, os
from datetime import datetime
def cards(day_dir, code):
    """[(p번호, 카드)] — p번호 = 'p' + 전날 카드 id에서 종목코드- 뺀 것 (예: 035420-4 → p4)"""
    base = os.path.basename(os.path.normpath(day_dir)); parent = os.path.dirname(os.path.normpath(day_dir))
    for d in sorted((p for p in glob.glob(f"{parent}/*") if os.path.basename(p) < base), reverse=True):
        f = f"{d}/out/{code}.json"
        if os.path.exists(f):
            return [("p" + c["id"].split("-", 1)[1], c) for c in json.load(open(f, encoding="utf-8")).get("fresh", [])]
    return []
def _start(d):   # 추가 회차가 받은 범위 시작 (add/{n}/collected.json window.start)
    try: return datetime.fromisoformat(json.load(open(f"{d}/collected.json", encoding="utf-8"))["window"]["start"])
    except Exception: return None
def titles(day_dir, code, n=2, start=None):
    """지난 판 n개의 카드 제목 (judge/{코드}.json news, 추가 회차 포함) — 이미 나온 일을 새 카드로 다시 만들지 않게 ([3-9] · 12/8 검수)
    start(이번 받는 범위 시작)를 주면 그 뒤를 받은 추가 회차는 뺌: 일요일 주말 소식(토 07:00~)은 월요일 판(토 07:00~)에 다시 나와야 함 (12/20 사용자)"""
    base = os.path.basename(os.path.normpath(day_dir)); parent = os.path.dirname(os.path.normpath(day_dir)); out = []
    for d in sorted((p for p in glob.glob(f"{parent}/*") if os.path.basename(p) < base), reverse=True):
        adds = [a for a in sorted(glob.glob(f"{d}/add/*")) if os.path.basename(a).isdigit() and not (start and _start(a) and _start(a) >= start)]
        fs = [f"{d}/judge/{code}.json"] + [f"{a}/judge/{code}.json" for a in adds]
        ts = [x.get("title", "") for f in fs if os.path.exists(f) for x in json.load(open(f, encoding="utf-8")).get("news", []) if not x.get("mixed")]
        if ts: out += [(os.path.basename(d)[5:], t) for t in ts]; n -= 1
        if n == 0: break
    return out
def carried(day_dir, code, close):
    """지난 판이 같은 마지막 장(close)을 다뤘으면 그 판의 장 중 칸·이유 문장 (월요일 판 = 금요일 장은 토요일 판 것 그대로 · 12/20 사용자)
    → (out/{코드}.json, judge/{코드}.json, 그 판 폴더) 또는 None. 바로 앞 판 하나만 봄"""
    base = os.path.basename(os.path.normpath(day_dir)); parent = os.path.dirname(os.path.normpath(day_dir))
    for d in sorted((p for p in glob.glob(f"{parent}/*") if os.path.basename(p) < base), reverse=True):
        f = f"{d}/out/{code}.json"
        if not os.path.exists(f): continue
        try: pc = json.load(open(f"{d}/pool.json", encoding="utf-8"))[code]["close"]
        except Exception: return None
        if datetime.fromisoformat(pc) != close: return None
        j = f"{d}/judge/{code}.json"
        return json.load(open(f, encoding="utf-8")), (json.load(open(j, encoding="utf-8")) if os.path.exists(j) else {}), d
    return None
