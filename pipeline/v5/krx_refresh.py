# v5 지난 거래일 KRX 값 다시 받기 (08-정리규칙 3장 ② · 12/4 사용자): 아침 모으기 때 값이 아직 없으면 봉인 전에 기다렸다가 다시 받음
# 사용: python3 pipeline/v5/krx_refresh.py <날짜 폴더> [횟수=1] [간격초=300] [마감 HH:MM 한국]   (env: KRX_API_KEY)
# 마감을 주면 그 시각이 지나면 더 기다리지 않음 (봉인: 08:50까지 기다렸다 배포, 없으면 12:00까지 늦게 채우기 · 12/14 사용자)
# 지난 거래일 = pool.json의 마지막 장 마감 날짜(시장 달력). 그 전날 값으로 대신하지 않음
# 결과: collected.json의 prices를 그 날짜 값으로 채움 · 표준 출력 마지막 줄 = "KRX 있음 {날짜}" 또는 "KRX 없음 {날짜}" · 종료 코드 0(있음)/4(없음)
import json, os, sys, time, datetime as dt, urllib.request
D = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 1; GAP = int(sys.argv[3]) if len(sys.argv) > 3 else 300
KST = dt.timezone(dt.timedelta(hours=9)); DL = sys.argv[4] if len(sys.argv) > 4 else None
def late(): return DL and dt.datetime.now(KST).strftime("%H:%M") >= DL
CFG = json.load(open(os.path.join(os.path.dirname(__file__), "../../config/v5/stocks.json"), encoding="utf-8"))
col = json.load(open(f"{D}/collected.json", encoding="utf-8")); pool = json.load(open(f"{D}/pool.json", encoding="utf-8"))
bas = dt.datetime.fromisoformat(next(iter(pool.values()))["close"]).strftime("%Y%m%d")
if col.get("prices", {}).get("basDd") == bas and col["prices"].get("rows"): print("KRX 있음", bas, "(이미 받음)"); sys.exit(0)
key = os.environ.get("KRX_API_KEY", "").strip()
if not key: print("KRX 없음", bas, "(키 없음)"); sys.exit(4)
want = {s["code"] for s in CFG["KR"]} | {s["name"] for s in CFG["KR"]}; code = {s["name"]: s["code"] for s in CFG["KR"]}
def get(api):
    try:
        with urllib.request.urlopen(urllib.request.Request(f"https://data-dbg.krx.co.kr/svc/apis/sto/{api}?basDd={bas}", headers={"AUTH_KEY": key}), timeout=30) as r:
            return json.loads(r.read().decode("utf-8", "replace")).get("OutBlock_1") or []
    except Exception as e: print(api, type(e).__name__, flush=True); return []
def note(found, i):   # 처음 값이 잡힌 시각 기록 → 비공개 저장소 stats/krx.jsonl (12/14 사용자: KRX 공개 시각 확인)
    try:
        st = os.path.join(D, "..", "..", "stats"); os.makedirs(st, exist_ok=True)
        open(os.path.join(st, "krx.jsonl"), "a").write(json.dumps({"basDd": bas, "found": found, "at": dt.datetime.now(KST).isoformat(timespec="seconds"), "tries": i}) + "\n")
    except Exception as e: print("krx.jsonl", type(e).__name__)
for i in range(1, N + 1):
    rows = [r for api in ("stk_bydd_trd", "ksq_bydd_trd") for r in get(api) if r.get("ISU_CD") in want or r.get("ISU_NM") in want]
    if rows:
        col["prices"] = {"basDd": bas, "src": "KRX", "rows": {code.get(r["ISU_NM"], r["ISU_CD"]): {k: r[k] for k in ("ISU_NM", "TDD_CLSPRC", "CMPPREVDD_PRC", "FLUC_RT")} for r in rows},
                         "refetched": dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="seconds"), "tries": i}
        json.dump(col, open(f"{D}/collected.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        note(True, i); print("KRX 있음", bas, f"({i}번째)", dt.datetime.now(KST).strftime("%H:%M")); sys.exit(0)
    print(f"{i}/{N} KRX {bas} 아직 없음", flush=True)
    if i < N and not late() and not (DL and (dt.datetime.now(KST) + dt.timedelta(seconds=GAP)).strftime("%H:%M") > DL): time.sleep(GAP)
    else: break
note(False, i); print("KRX 없음", bas); sys.exit(4)
