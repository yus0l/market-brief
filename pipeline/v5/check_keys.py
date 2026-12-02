# v5 키 점검: SEC·DART·KRX가 실제로 응답하는지만 확인 (키 값은 출력하지 않음)
import json, os, urllib.request, urllib.parse
def get(url, headers=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e: return e.code, e.read().decode("utf-8", "replace")
    except Exception as e: return None, type(e).__name__ + ": " + str(e)[:80]
ua = os.environ.get("SEC_USER_AGENT", "").strip()
print("SEC_USER_AGENT 길이", len(ua), "| 줄바꿈 있음" if "\n" in ua or "\r" in ua else "| 한 줄", "| @ 있음" if "@" in ua else "| @ 없음")
if ua:
    c, b = get("https://data.sec.gov/submissions/CIK0001045810.json", {"User-Agent": ua})
    print("SEC", c, "OK 공시", len(json.loads(b)["filings"]["recent"]["form"]), "건" if c == 200 else b[:150])
key = os.environ.get("DART_API_KEY", "").strip()
print("DART_API_KEY 길이", len(key))
if key:
    c, b = get("https://opendart.fss.or.kr/api/list.json?" + urllib.parse.urlencode({"crtfc_key": key, "bgn_de": "20261201", "end_de": "20261202", "corp_code": "00126380"}))
    try: d = json.loads(b); print("DART", c, "status", d.get("status"), d.get("message"), "건수", d.get("total_count"))
    except Exception: print("DART", c, b[:150])
import base64, hashlib
pk = os.environ.get("V5_PAGE_KEY", "").strip()
raw = base64.urlsafe_b64decode(pk + "=" * (-len(pk) % 4)) if pk else b""
print("V5_PAGE_KEY 길이", len(pk), "자 /", len(raw), "바이트", "| 지문", hashlib.sha256(raw).hexdigest()[:8] if raw else "-")
