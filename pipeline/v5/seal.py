# v5 결과 잠그기 (사용자 결정 D 12/2): 평문 JSON 폴더 → 같은 파일 이름으로 잠근 JSON 폴더
# 모양: {"v":1,"alg":"A256GCM","iv":b64url(12B),"ct":b64url(암호문+태그16B)}, AAD 없음 — 화면(web/v5) WebCrypto로 풂
# 열쇠: env V5_PAGE_KEY = 32바이트 base64url(= 없음, 43자). GitHub Secret에만 둠. 값은 출력하지 않음
# 사용: python3 pipeline/v5/seal.py <평문 폴더> <출력 폴더>   |   열쇠 새로 만들기: python3 pipeline/v5/seal.py --newkey
import base64, glob, json, os, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
b64u = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
unb64u = lambda s: base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
if sys.argv[1:] == ["--newkey"]:
    print(b64u(os.urandom(32))); sys.exit()
key = unb64u(os.environ.get("V5_PAGE_KEY", "").strip())
if len(key) != 32: sys.exit("V5_PAGE_KEY가 없거나 32바이트가 아님")
src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True); n = 0
for f in sorted(glob.glob(os.path.join(src, "*.json"))):
    d = json.load(open(f, encoding="utf-8"))                  # 깨진 JSON은 잠그기 전에 멈춤
    for c in d.get("fresh", []) + d.get("day", []):           # 해설(why): 앞 기호 없이, 마침표로 끝 (08-정리규칙 ⑦ · 12/2)
        w = (c.get("why") or "").strip().lstrip("→->·• ").strip()
        if w and not w.endswith("."): w += "."
        if w != c.get("why"): print("해설 고침", os.path.basename(f), c.get("id")); c["why"] = w
    plain = json.dumps(d, ensure_ascii=False).encode()
    iv = os.urandom(12)
    out = {"v": 1, "alg": "A256GCM", "iv": b64u(iv), "ct": b64u(AESGCM(key).encrypt(iv, plain, None))}
    json.dump(out, open(os.path.join(dst, os.path.basename(f)), "w")); n += 1
if not any(os.path.basename(f).startswith("index-") for f in glob.glob(os.path.join(src, "*.json"))): sys.exit("index-*.json 없음")
print("잠근 파일", n)
