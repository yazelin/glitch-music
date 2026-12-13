# -*- coding: utf-8 -*-
"""MV 插圖（首幀）產圖入口。
用法：python3 mv/tools/gen11.py <分鏡 id> [<分鏡 id> …] [--take b] [--parallel 3] [--dry-run]
  提示詞＝mv/style-lock.txt（畫風＋角色規格）＋分鏡表該鏡的 prompt；參考圖一律帶角色三視圖 mv/refs/turnaround.webp
  與正面半身 mv/refs/rig-front.png。
  輸出 mv/art/raw/<id>.png（原圖，不進 git）與 mv/art/raw/<id>.json（job、提示詞、參考圖）。
  重產：加 --take b，輸出 <id>-b.png；一律從提示詞重產，不拿上一版疊改。
產圖服務：環境變數 CODEX_IMAGE_URL（服務根網址）與 CODEX_IMAGE_KEY（Bearer 金鑰）。服務要提供：
  POST {URL}/v1/images/jobs  body {prompt, size:"1536x1024", quality:"high", count:1, reference_images_base64:[…]} → {id}
  GET  {URL}/v1/images/jobs/{id} → {status: queued|running|succeeded|failed, images:[{url}]}
沒有這種服務：加 --dry-run，只寫 mv/art/raw/<id>.prompt.json（完整提示詞與參考圖路徑），拿去任何能帶參考圖的產圖工具畫，
  成品存成 mv/art/raw/<id>.png（1536×1024）即可，後面的步驟只讀這個檔。
多支程式同時產圖時共用 ~/.cache/cg_jobs 的鎖與間隔（預設 30 秒一張），不會互相搶服務。金鑰不印出來。"""
import argparse, base64, fcntl, io, json, os, sys, time, urllib.request, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = os.environ.get("CODEX_IMAGE_URL", "").rstrip("/")
QUEUE = os.path.expanduser("~/.cache/cg_jobs")
REFS = [str(ROOT / "refs" / "turnaround.webp"), str(ROOT / "refs" / "rig-front.png")]


def key():
    k = os.environ.get("CODEX_IMAGE_KEY", "")
    if not k:
        sys.exit("沒有設定 CODEX_IMAGE_KEY（產圖服務金鑰）；沒有產圖服務就加 --dry-run")
    return k


def call(method, path, body=None):
    if not BASE:
        sys.exit("沒有設定 CODEX_IMAGE_URL（產圖服務網址）；沒有產圖服務就加 --dry-run")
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
    return {s["id"]: s for s in sb.get("shots", []) + sb.get("backgrounds", []) + sb.get("v3_frames", []) if s.get("prompt")}


def gen(sid, take, dry=False):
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
    if dry:
        p = out.with_name(name + ".prompt.json")
        json.dump({"prompt": prompt, "refs": refs, "size": "1536x1024", "save_as": str(out)}, open(p, "w"), ensure_ascii=False, indent=1)
        print(p, flush=True); return 0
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
                json.dump({"service": "codex-image", "job": job, "prompt": prompt, "refs": refs, "size": body["size"]},
                          open(out.with_suffix(".json"), "w"), ensure_ascii=False, indent=1)
                print(out, f"({int(time.time() - t0)}s)", flush=True); return 0
            if st.get("status") in ("failed", "error"):
                print("FAILED", sid, st.get("error"), file=sys.stderr, flush=True); return 2
    finally:
        _done(tag)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("ids", nargs="+"); ap.add_argument("--take", default="")
    ap.add_argument("--parallel", type=int, default=1)
    ap.add_argument("--dry-run", action="store_true", help="不產圖，只寫 <id>.prompt.json")
    a = ap.parse_args()
    if a.parallel > 1:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(a.parallel) as ex: rc = list(ex.map(lambda i: gen(i, a.take, a.dry_run), a.ids))
    else:
        rc = [gen(i, a.take, a.dry_run) for i in a.ids]
    sys.exit(max(rc))
