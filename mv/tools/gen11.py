# -*- coding: utf-8 -*-
"""MV 插圖產圖入口：一律走 .11 codex-image（亞澤 2026-12-05：產圖固定走 .11，不用本機或 codex 內建產圖）。
用法：python3 mv/tools/gen11.py <分鏡 id> [<分鏡 id> …]
  提示詞＝mv/style-lock.txt（畫風＋角色規格）＋分鏡表該鏡的 prompt；參考圖一律帶角色三視圖。
  輸出 mv/art/raw/<id>.png（原圖，不進 git）與 mv/art/raw/<id>.json（job、提示詞、參考圖）。
  重產：加 --take b，輸出 <id>-b.png；一律從提示詞重產，不拿上一版疊改。
排隊跟 octaink/art/imgq.py 同一套（共用 ~/.cache/cg_jobs 鎖與間隔），不會跟其他產圖程式搶。
金鑰讀 ~/.bashrc 的 CODEX_IMAGE_KEY，不印出來。"""
import argparse, base64, fcntl, io, json, os, sys, time, urllib.request, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://ching-tech.ddns.net/codex-image"
QUEUE = os.path.expanduser("~/.cache/cg_jobs")
REFS = [os.path.expanduser("~/glitch-2d/character/glitch/turnaround-reference.png"), str(Path(__file__).resolve().parents[1] / "refs" / "rig-front.png")]


def key():
    return next(l.split("=", 1)[1].strip().strip('"') for l in open(os.path.expanduser("~/.bashrc")) if "CODEX_IMAGE_KEY=" in l)


def call(method, path, body=None):
    r = urllib.request.Request(BASE + path, method=method, data=json.dumps(body).encode() if body else None,
                               headers={"Authorization": "Bearer " + key(), "Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=120) as x:
        return json.loads(x.read())


def _inflight():
    try: live = json.load(open(os.path.join(QUEUE, "inflight.json")))
    except (OSError, ValueError): live = {}
    return {k: t for k, t in live.items() if os.path.exists(f"/proc/{k.split('-')[0]}") and time.time() - t < 1200}


def _queue():
    os.makedirs(QUEUE, exist_ok=True)
    tag = f"{os.getpid()}-{uuid.uuid4().hex}"
    while True:
        with open(os.path.join(QUEUE, "lock"), "w") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            live = _inflight()
            try: cap = int(open(os.path.join(QUEUE, "max_inflight")).read())
            except (OSError, ValueError): cap = 999
            if len(live) < cap:
                try: gap = float(open(os.path.join(QUEUE, "interval")).read())
                except (OSError, ValueError): gap = 30
                try: last = float(open(os.path.join(QUEUE, "last")).read())
                except (OSError, ValueError): last = 0
                if last + gap > time.time(): time.sleep(last + gap - time.time())
                open(os.path.join(QUEUE, "last"), "w").write(str(time.time()))
                live[tag] = time.time(); json.dump(live, open(os.path.join(QUEUE, "inflight.json"), "w"))
                return tag
        time.sleep(10)


def _done(tag):
    with open(os.path.join(QUEUE, "lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        live = _inflight(); live.pop(tag, None); json.dump(live, open(os.path.join(QUEUE, "inflight.json"), "w"))


def b64(path):
    from PIL import Image
    im = Image.open(path).convert("RGB"); im.thumbnail((1024, 1024))
    b = io.BytesIO(); im.save(b, "JPEG", quality=90); return base64.b64encode(b.getvalue()).decode()


def shots():
    sb = json.load(open(ROOT / "storyboard.json", encoding="utf-8"))
    return {s["id"]: s for s in sb["shots"] + sb.get("backgrounds", []) + sb.get("v3_frames", []) if s.get("prompt")}


def gen(sid, take):
    s = shots()[sid]
    style = (ROOT / "style-lock.txt").read_text("utf-8").strip()
    prompt = style + "\n\nSCENE: " + s["prompt"].strip()
    if not s.get("character", True):
        prompt = (ROOT / "style-lock-bg.txt").read_text("utf-8").strip() + "\n\nSCENE: " + s["prompt"].strip()
    refs = REFS if s.get("character", True) else []
    if s.get("pose_ref"):   # 姿勢線稿（reference-gallery，只存本機不進 git）：第三張參考圖只拿姿勢
        refs = refs + [str(ROOT / "art" / "raw" / "poses" / s["pose_ref"])]
        prompt += ("\nPOSE: image 3 is a faceless grey mannequin pose reference. Copy only its body pose and arm/hand positions onto Glitch; "
                   "do not draw the mannequin, its joint lines or its grey color. Glitch's proportions follow image 1, not the mannequin.")
    name = sid + (f"-{take}" if take else "")
    out = ROOT / "art" / "raw" / f"{name}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    body = {"prompt": prompt, "size": "1536x1024", "quality": "high", "count": 1,
            "reference_images_base64": [b64(p) for p in refs]}
    tag = _queue()
    try:
        job = call("POST", "/v1/images/jobs", body)["id"]; t0 = time.time()
        while True:
            time.sleep(15)
            st = call("GET", f"/v1/images/jobs/{job}")
            if st.get("status") == "succeeded":
                out.write_bytes(urllib.request.urlopen(st["images"][0]["url"], timeout=120).read())
                json.dump({"service": ".11 codex-image", "job": job, "prompt": prompt, "refs": refs, "size": body["size"]},
                          open(out.with_suffix(".json"), "w"), ensure_ascii=False, indent=1)
                print(out, f"({int(time.time() - t0)}s)", flush=True); return 0
            if st.get("status") in ("failed", "error"):
                print("FAILED", sid, st.get("error"), file=sys.stderr, flush=True); return 2
    finally:
        _done(tag)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("ids", nargs="+"); ap.add_argument("--take", default="")
    ap.add_argument("--parallel", type=int, default=1)
    a = ap.parse_args()
    if a.parallel > 1:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(a.parallel) as ex: rc = list(ex.map(lambda i: gen(i, a.take), a.ids))
    else:
        rc = [gen(i, a.take) for i in a.ids]
    sys.exit(max(rc))
