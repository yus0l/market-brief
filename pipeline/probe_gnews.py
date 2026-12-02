# 일회성 시험(12/02): GitHub 서버에서 구글 뉴스 RSS 요청 제한 측정. 결과 받으면 이 파일과 probe-gnews.yml 삭제
import json, sys, time, socket, urllib.request, urllib.parse, urllib.error
KO = ["KB금융","삼성전자","SK하이닉스","현대차","한화오션","NAVER","셀트리온","LG에너지솔루션","기아","POSCO홀딩스","신한지주","금융지주","반도체","자동차","조선"]
EN = ["NVIDIA","Apple","Microsoft","Tesla","semiconductor stocks"]
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
def url(q, ko):
    loc = "hl=ko&gl=KR&ceid=KR:ko" if ko else "hl=en-US&gl=US&ceid=US:en"
    return f"https://news.google.com/rss/search?q={urllib.parse.quote_plus(q)}+when:1d&{loc}"
def once(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=30) as r:
            body, final = r.read().decode("utf-8", "replace"), r.geturl()
        if "/sorry/" in final or "<rss" not in body[:500]: return None, "차단 페이지"
        return body.count("<item>"), None
    except urllib.error.HTTPError as e:
        return None, "429" if e.code == 429 else ("차단 페이지" if "/sorry/" in (e.geturl() or "") else f"HTTP {e.code}")
    except (socket.timeout, TimeoutError): return None, "시간 초과"
    except (ConnectionError, urllib.error.URLError) as e:
        return None, "시간 초과" if "timed out" in str(e) else "끊김"
out = {}
for gap in (30, 15, 5):   # 약한 간격부터: 앞 바퀴의 차단이 뒤 바퀴 결과를 오염시키지 않게
    t0, rows, first_fail = time.time(), [], None
    for i, (q, ko) in enumerate([(q, True) for q in KO] + [(q, False) for q in EN], 1):
        if i > 1: time.sleep(gap)
        n, err = once(url(q, ko)); fails = []
        if err:
            fails.append(err); first_fail = first_fail or i
            for w in (30, 60, 120):
                time.sleep(w); n, err = once(url(q, ko))
                if not err: break
                fails.append(err)
        rows.append({"q": q, "n": n, "fails": fails, "ok": n is not None, "revived": bool(fails) and n is not None})
        print(gap, i, q, n, fails, flush=True)
    out[gap] = {"ok": sum(r["ok"] for r in rows), "total": len(rows), "first_fail": first_fail,
                "revived": sum(r["revived"] for r in rows), "secs": round(time.time() - t0), "rows": rows}
    json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
    if gap != 5: time.sleep(300)  # 바퀴 사이 5분 쉼
