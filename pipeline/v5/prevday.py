# 전날 판 '오늘 소식'(fresh) 카드 — 등락 이유 근거가 0개일 때만 근거로 씀 (문서/40-소식규칙 [3-32] · 12/4 사용자)
# 전날 판 = 같은 시장 폴더에서 이 날짜보다 앞선 가장 최근 날짜 중 out/{코드}.json이 있는 곳 (봉인·배포된 판)
import glob, json, os
def cards(day_dir, code):
    """[(p번호, 카드)] — p번호 = 'p' + 전날 카드 id에서 종목코드- 뺀 것 (예: 035420-4 → p4)"""
    base = os.path.basename(os.path.normpath(day_dir)); parent = os.path.dirname(os.path.normpath(day_dir))
    for d in sorted((p for p in glob.glob(f"{parent}/*") if os.path.basename(p) < base), reverse=True):
        f = f"{d}/out/{code}.json"
        if os.path.exists(f):
            return [("p" + c["id"].split("-", 1)[1], c) for c in json.load(open(f, encoding="utf-8")).get("fresh", [])]
    return []
def titles(day_dir, code, n=2):
    """지난 판 n개의 카드 제목 (judge/{코드}.json news, 추가 회차 포함) — 이미 나온 일을 새 카드로 다시 만들지 않게 ([3-9] · 12/8 검수)"""
    base = os.path.basename(os.path.normpath(day_dir)); parent = os.path.dirname(os.path.normpath(day_dir)); out = []
    for d in sorted((p for p in glob.glob(f"{parent}/*") if os.path.basename(p) < base), reverse=True):
        fs = [f"{d}/judge/{code}.json"] + sorted(glob.glob(f"{d}/add/*/judge/{code}.json"))
        ts = [x.get("title", "") for f in fs if os.path.exists(f) for x in json.load(open(f, encoding="utf-8")).get("news", []) if not x.get("mixed")]
        if ts: out += [(os.path.basename(d)[5:], t) for t in ts]; n -= 1
        if n == 0: break
    return out
