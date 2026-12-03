# v5 업데이트 시간표 (08-정리규칙 1장). 모든 시각은 한국 시간
# 한국: 월~금 07:00 마감 → 08:00 업데이트. 받는 범위 = 지난 업데이트 마감(전 평일 07:00) ~ 이번 마감
#       장 마감 = 마지막 장 날 15:30 (KRX 값 날짜, 없으면 전 평일)
# 미국(겨울): 화~토 21:30 마감 → 22:30 업데이트. 장 마감 = 그날 06:00 / 여름(서머타임)은 한 시간씩 이르게
# 쉬는 날(공휴일)은 아직 안 다룸 — 평일만 셈
import datetime as dt
from zoneinfo import ZoneInfo
KST = dt.timezone(dt.timedelta(hours=9))
def _us_summer(d): return bool(dt.datetime(d.year, d.month, d.day, 12, tzinfo=ZoneInfo("America/New_York")).dst())
def cutoff(mk, d):
    if mk == "KR": return dt.datetime(d.year, d.month, d.day, 7, 0, tzinfo=KST)
    return dt.datetime(d.year, d.month, d.day, 20 if _us_summer(d) else 21, 30, tzinfo=KST)
def run_day(mk, d): return d.weekday() <= 4 if mk == "KR" else 1 <= d.weekday() <= 5   # 한국 월~금, 미국 화~토(한국 날짜)
def prev_run(mk, d):
    d = d - dt.timedelta(days=1)
    while not run_day(mk, d): d -= dt.timedelta(days=1)
    return d
def of(mk, now, manual=False):
    """now 시각에 도는 업데이트의 범위: start(지난 마감) · end(이번 마감) · close(마지막 장 마감)
    manual(손으로 다시 돌림, 한국): end = min(돌린 시각, 그날 15:30) — 오늘 장 끝난 뒤 소식은 다음 정기 회차로 (00-방향 3-5-4 · 12/3 사용자)"""
    d = now.astimezone(KST).date()
    if not run_day(mk, d): d = prev_run(mk, d)   # 쉬는 날 수동 실행 = 직전 업데이트 다시
    end, start = cutoff(mk, d), cutoff(mk, prev_run(mk, d))
    if mk == "KR":
        p = d - dt.timedelta(days=1)
        while p.weekday() >= 5: p -= dt.timedelta(days=1)
        close = dt.datetime(p.year, p.month, p.day, 15, 30, tzinfo=KST)
        if manual: end = min(now.astimezone(KST), dt.datetime(d.year, d.month, d.day, 15, 30, tzinfo=KST))
    else:
        close = dt.datetime(d.year, d.month, d.day, 5 if _us_summer(d - dt.timedelta(days=1)) else 6, 0, tzinfo=KST)
    return {"date": d, "start": start, "end": end, "close": close}
