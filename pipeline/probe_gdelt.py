# 일회성 시험(12/01): GDELT가 한국 기사를 얼마나 잡는지. 결과 받으면 이 파일과 probe-gdelt.yml 삭제
import json, time, urllib.request, urllib.parse, datetime as dt, collections, sys
T = [("삼성전자","Samsung Electronics",["삼성","samsung"]),("SK하이닉스","SK Hynix",["하이닉스","hynix"]),
     ("현대차","Hyundai Motor",["현대","hyundai"]),("한화오션","Hanwha Ocean",["한화","hanwha"]),("엔비디아","Nvidia",["엔비디아","nvidia"]),
     ("반도체","semiconductor",["반도체","chip","semicon"]),("조선","shipbuilding",["조선","ship"]),("자동차","automobile",["자동차","차 ","auto","car"]),("금값","gold price",["금","gold"])]
days = [dt.date(2026,11,24)+dt.timedelta(d) for d in range(7)]
out = {}
def get(q, d):
    p = {"query": q, "mode": "artlist", "format": "json", "maxrecords": "250", "sort": "datedesc",
         "startdatetime": d.strftime("%Y%m%d000000"), "enddatetime": d.strftime("%Y%m%d235959")}
    u = "https://api.gdeltproject.org/api/v2/doc/doc?" + urllib.parse.urlencode(p)
    for w in (0, 60, 120):
        time.sleep(max(10, w))
        try:
            r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research-probe"}), timeout=60).read().decode("utf-8", "replace")
            if r.strip().startswith("{"): return json.loads(r).get("articles", []), None
            if "limit" in r.lower() or "please" in r.lower(): continue
            return [], r[:120]
        except urllib.error.HTTPError as e:
            if e.code == 429: continue
            return [], f"HTTP {e.code}"
        except Exception as e: err = str(e)[:80]
    return None, "429/실패"
for ko, en, keys in T:
    for lang, q in (("ko", f'"{ko}" sourcelang:kor' if len(ko) > 2 else f'{ko} sourcelang:kor'), ("ko_noquote", f'{ko} sourcelang:kor'), ("en", f'"{en}" sourcelang:kor')):
        if lang == "ko_noquote" and len(ko) <= 2: continue
        arts, per, errs = [], [], []
        for d in days:
            a, e = get(q, d)
            if a is None: errs.append(f"{d:%m/%d} {e}"); continue
            if e: errs.append(f"{d:%m/%d} {e}")
            per.append(len(a)); arts += a
        dom = collections.Counter(x.get("domain") for x in arts)
        rel = sum(1 for x in arts if any(k.lower() in (x.get("title") or "").lower() for k in keys))
        out[f"{ko}|{lang}"] = {"q": q, "days_ok": len(per), "avg": round(sum(per)/len(per), 1) if per else None, "max": max(per) if per else None,
            "domains": len(dom), "top": dom.most_common(10), "rel": f"{rel}/{len(arts)}", "titles": [x.get("title") for x in arts[:4]], "errors": errs}
        print(ko, lang, out[f"{ko}|{lang}"]["avg"], len(dom), out[f"{ko}|{lang}"]["rel"], errs[:2], flush=True)
        json.dump(out, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
