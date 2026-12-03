# 언론사 자체 RSS 받기·맞추기 (00-방향 3-30 · 12/4 사용자): 큰 소식 해설용 본문(RSS 안 요약/본문)만. 기사 페이지는 열지 않음
# 받을 때마다 robots.txt를 다시 보고 막혀 있으면 그 피드는 건너뜀. 실패해도 수집은 계속(대안 A로)
import json, os, re, html, time, urllib.request, urllib.robotparser, urllib.parse, datetime as dt
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
CFG = json.load(open(os.path.join(os.path.dirname(__file__), "../../config/v5/press.json"), encoding="utf-8"))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
KST = dt.timezone(dt.timedelta(hours=9))
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r: return r.read()
def allowed(url):
    u = urllib.parse.urlsplit(url); rp = urllib.robotparser.RobotFileParser()
    try: rp.parse(get(f"{u.scheme}://{u.netloc}/robots.txt").decode("utf-8", "replace").splitlines())
    except Exception as e:
        if getattr(e, "code", None) in (401, 403): return False   # robots.txt 자체가 막히면 받지 않음
        return True   # robots.txt 없음(404 등) = 제한 없음
    return rp.can_fetch("*", url) and rp.can_fetch(UA, url)
def text(s): return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(s or "")))).strip()
def fetch_all():
    out = {}
    for name, url in CFG["feeds"].items():
        r = {"url": url, "n": 0, "err": None, "items": []}
        try:
            if not allowed(url): r["err"] = "robots.txt 막힘"; out[name] = r; continue
            root = ET.fromstring(get(url))
            for it in root.iter("item"):
                d = it.findtext("{http://purl.org/rss/1.0/modules/content/}encoded") or it.findtext("description") or ""
                try: t = parsedate_to_datetime(it.findtext("pubDate")).astimezone(KST).isoformat()
                except Exception: t = None
                r["items"].append({"title": text(it.findtext("title")), "link": (it.findtext("link") or "").strip(), "time": t, "body": text(d)[:1500]})
            r["n"] = len(r["items"])
        except Exception as e: r["err"] = str(getattr(e, "code", None) or type(e).__name__)
        out[name] = r; time.sleep(1)
    return out
def key(t): return re.sub(r"[^0-9A-Za-z가-힣]", "", text(t)).lower()
def index(press):
    """제목 → (매체, 본문). 본문이 제목만큼도 안 되면 뺌"""
    ix = {}
    for name, r in (press or {}).items():
        for it in r.get("items", []):
            if len(it["body"]) >= 40: ix.setdefault(key(it["title"]), (name, it["body"]))
    return ix
