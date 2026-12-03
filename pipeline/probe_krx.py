# 일회성 시험(12/02~03): KRX OPEN API 일별매매정보가 아침 몇 시에 전날 값으로 차는지. 끝나면 이 파일과 probe-krx.yml 삭제
import json, os, sys, urllib.request, urllib.error, datetime as dt
bas = sys.argv[1]
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M:%S KST")
key = os.environ.get("KRX_API_KEY", "")
print("호출 시각", now, "| basDd", bas, "| 키 있음" if key else "| 키 없음")
WANT = ["삼성전자", "SK하이닉스", "현대차", "삼성전기", "두산에너빌리티", "NAVER"]
for api in ("stk_bydd_trd", "ksq_bydd_trd"):
    u = f"https://data-dbg.krx.co.kr/svc/apis/sto/{api}?basDd={bas}"
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"AUTH_KEY": key}), timeout=30) as r:
            code, body = r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        code, body = e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        print(api, "오류", type(e).__name__); continue
    try: d = json.loads(body)
    except ValueError: print(api, "HTTP", code, "JSON 아님:", body[:200]); continue
    rows = d.get("OutBlock_1")
    if rows is None: print(api, "HTTP", code, "응답:", json.dumps(d, ensure_ascii=False)[:300]); continue
    print(api, "HTTP", code, "행 수", len(rows), "| 칸:", list(rows[0].keys()) if rows else [])
    for x in rows:
        if x.get("ISU_NM") in WANT:
            print("ROW", json.dumps({k: x.get(k) for k in ("BAS_DD", "ISU_CD", "ISU_NM", "TDD_CLSPRC", "CMPPREVDD_PRC", "FLUC_RT")}, ensure_ascii=False))
