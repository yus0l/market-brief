# v5 업데이트 시간표 (08-정리규칙 1장). 모든 시각은 한국 시간
# 한국: 월~토 07:00 마감 → 08:00 업데이트. 받는 범위 = 지난 업데이트 마감(전 판 07:00) ~ 이번 마감
#       장 마감 = 마지막 장 날 15:30 (전 평일). 토요일 판 = 금요일 장 (12/20 사용자: "토요일에는 해야지 · 금요일에 등락 이유는 있어야 함")
#       일요일 = 토요일 판에 추가 회차 (토 07:00 뒤 주말 소식을 오늘 소식칸에 더함 · 12/20 사용자)
#       월요일 판 = 토 07:00 ~ 월 07:00 (12/20 사용자: "월요일은 판은 토요일부터로 해도 좋아"). 금요일 장은 토요일 판에서 다뤘으니 이유는 그 판 것을 그대로 씀(build.py)
# 미국(겨울): 화~토 21:30 마감 → 22:30 업데이트. 장 마감 = 그날 06:00 / 여름(서머타임)은 한 시간씩 이르게
# 쉬는 날(공휴일)은 아직 안 다룸 — 평일 장만 셈
import datetime as dt
from zoneinfo import ZoneInfo
KST = dt.timezone(dt.timedelta(hours=9))
def _us_summer(d): return bool(dt.datetime(d.year, d.month, d.day, 12, tzinfo=ZoneInfo("America/New_York")).dst())
def cutoff(mk, d):
    if mk == "KR": return dt.datetime(d.year, d.month, d.day, 7, 0, tzinfo=KST)
    return dt.datetime(d.year, d.month, d.day, 20 if _us_summer(d) else 21, 30, tzinfo=KST)
def run_day(mk, d): return d.weekday() <= 5 if mk == "KR" else 1 <= d.weekday() <= 5   # 한국 월~토(토 = 금요일 장 판), 미국 화~토(한국 날짜)
def add_day(mk, d): return mk == "KR" and d.weekday() == 6   # 한국 일요일 = 토요일 판 폴더에 추가 회차 (12/20 사용자)
def prev_run(mk, d):
    d = d - dt.timedelta(days=1)
    while not run_day(mk, d): d -= dt.timedelta(days=1)
    return d
def covered(mk, start, close):
    """이 범위가 열리기 전에 마지막 장을 다룬 판(마감 다음 날 07:00)이 이미 나갔나 — 그러면 그 장 등락·이유는 다시 안 다룸 (월요일 판·일요일 추가 회차·손으로 돌린 추가 회차)"""
    if mk != "KR": return False
    return start >= cutoff(mk, close.astimezone(KST).date() + dt.timedelta(days=1))
def next_open(close):
    """마지막 장 다음 장 시작 (평일 09:00, 휴장일은 셈 안 함)"""
    n = (close + dt.timedelta(days=1)).replace(hour=9, minute=0)
    while n.weekday() >= 5: n += dt.timedelta(days=1)
    return n
def of(mk, now, manual=False):
    """now 시각에 도는 업데이트의 범위: start(지난 마감) · end(이번 마감) · close(마지막 장 마감)
    manual(손으로 다시 돌림, 한국): end = min(돌린 시각, 그날 15:30) — 오늘 장 끝난 뒤 소식은 다음 정기 회차로 (00-방향 3-5-4 · 12/3 사용자). 주말엔 장이 없어 end = 돌린 시각
    일요일(add_day): date = 토요일 판 폴더, end = 일요일 07:00 → 모으기가 토요일 판에 추가 회차로 붙임 (start는 추가 회차가 지난 마감으로 바꿈)"""
    n = now.astimezone(KST); d = n.date(); add = add_day(mk, d)
    if not run_day(mk, d): d = prev_run(mk, d)   # 쉬는 날 수동 실행 = 직전 업데이트 다시 (한국 일요일은 토요일 판에 추가)
    end, start = cutoff(mk, d), cutoff(mk, prev_run(mk, d))
    if add: end = cutoff(mk, n.date())
    if mk == "KR":
        p = d - dt.timedelta(days=1)
        while p.weekday() >= 5: p -= dt.timedelta(days=1)
        close = dt.datetime(p.year, p.month, p.day, 15, 30, tzinfo=KST)
        if manual: end = n if n.weekday() >= 5 else min(n, dt.datetime(d.year, d.month, d.day, 15, 30, tzinfo=KST))
    else:
        close = dt.datetime(d.year, d.month, d.day, 5 if _us_summer(d - dt.timedelta(days=1)) else 6, 0, tzinfo=KST)
    return {"date": d, "start": start, "end": end, "close": close}
def round_today(day_dir, now):
    """이 날짜 폴더에 오늘(한국) 모은 회차가 있나 (첫 회차 또는 추가 회차) — 일요일 정기 회차를 한 번만 돌리고, 잠그기가 그걸 기다리게"""
    import glob, json, os
    t = now.astimezone(KST).date().isoformat()
    for f in [f"{day_dir}/collected.json"] + glob.glob(f"{day_dir}/add/*/collected.json"):
        try:
            if os.path.exists(f) and json.load(open(f, encoding="utf-8")).get("collected", "")[:10] == t: return True
        except Exception: pass
    return False
if __name__ == "__main__":   # 예약 작업용: python3 pipeline/v5/window.py KR [data 폴더] → "판날짜 일요일추가(0/1) 오늘회차있음(0/1)"
    import sys
    mk = sys.argv[1]; now = dt.datetime.now(KST); W = of(mk, now)
    rt = round_today(f"{sys.argv[2]}/{mk}/{W['date']}", now) if len(sys.argv) > 2 else False
    print(W["date"], int(add_day(mk, now.date())), int(rt))
