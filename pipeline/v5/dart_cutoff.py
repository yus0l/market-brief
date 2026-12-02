# v5 DART 장 마감 경계: 최근 공시 RSS(키 없음)를 15:20~15:45 KST에 2.5분 간격으로 받아
# 접수번호 계열(9번째 자리)마다 15:30 경계 번호를 남긴다. 공시 목록 API엔 시각이 없어서 (12/2 사용자 승인)
# 쓰는 법: 같은 날 같은 계열에서 rcept_no <= last_before 이면 장 중, >= first_after 이면 장 끝난 뒤, 그 사이면 애매(=장 중)
import json, os, re, sys, time, urllib.request, datetime as dt
KST = dt.timezone(dt.timedelta(hours=9))
RSS = "https://dart.fss.or.kr/api/todayRSS.xml"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
now = dt.datetime.now(KST); day = now.date()
at = lambda h, m: dt.datetime(day.year, day.month, day.day, h, m, tzinfo=KST)
START, CLOSE, END, GAP = at(15, 20), at(15, 30), at(15, 45), 150
seen, polls = {}, []
def poll():
    try:
        x = urllib.request.urlopen(urllib.request.Request(RSS, headers={"User-Agent": UA}), timeout=30).read().decode("utf-8", "replace")
    except Exception as e:
        polls.append({"at": dt.datetime.now(KST).isoformat(timespec="seconds"), "err": type(e).__name__}); return
    items = re.findall(r"rcpNo=(\d{14})</link>.*?<dc:date>([^<]+)</dc:date>", x, re.S)
    for n, d in items:
        seen[n] = dt.datetime.fromisoformat(d.replace("Z", "+00:00")).astimezone(KST)
    polls.append({"at": dt.datetime.now(KST).isoformat(timespec="seconds"), "items": len(items)})
if now < START: time.sleep((START - now).total_seconds())
late = dt.datetime.now(KST) > END
while True:
    poll()
    if late or dt.datetime.now(KST) + dt.timedelta(seconds=GAP) > END: break
    time.sleep(GAP)
series = {}
for n, t in seen.items():
    if n[:8] != day.strftime("%Y%m%d"): continue
    s = series.setdefault(n[8], {"last_before": None, "first_after": None})
    if t <= CLOSE: s["last_before"] = max(s["last_before"] or n, n)
    else: s["first_after"] = min(s["first_after"] or n, n)
gap = any(p.get("err") for p in polls) or late
out = {"date": day.isoformat(), "close": CLOSE.isoformat(), "series": series, "polls": polls, "items_seen": len(seen),
       "ok": not gap and all(v["last_before"] and v["first_after"] for v in series.values()) and bool(series)}
os.makedirs(os.path.dirname(sys.argv[1]), exist_ok=True)
json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: out[k] for k in ("date", "series", "items_seen", "ok")}, ensure_ascii=False))
