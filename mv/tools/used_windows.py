# -*- coding: utf-8 -*-
"""列出每個 H3 鍵在成片裡實際用到的片段時段，並替指定種子抽格給逐格稽核。
  python3 mv/tools/used_windows.py                       → 印出 鍵: [(起, 訖), ...]
  python3 mv/tools/used_windows.py <輸出資料夾> <鍵> ...  → 每個鍵的每個種子，在用到的時段每秒 8 格抽到資料夾
時段來自 build/data3.js（先跑 build_v3.py）；片段取格位置＝(t - t0) * speed + 0.05 + off。"""
import json, os, re, subprocess, sys
from pathlib import Path
MV = Path(__file__).resolve().parents[1]
d = (MV / 'build' / 'data3.js').read_text()
shots = json.loads(re.search(r'"shots":\s*(\[.*?\])\s*,\s*"', d, re.S).group(1)) if '"shots"' in d else []
W = {}
for s in shots:
    if s.get('kind') != 'h3': continue
    a = 0.05 + s.get('off', 0.0); b = a + (s['t1'] - s['t0']) * s.get('speed', 1.0)
    W.setdefault(s['key'], []).append((round(a, 2), round(b, 2)))
if len(sys.argv) < 3:
    for k, v in W.items(): print(k, v)
    sys.exit()
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
for k in sys.argv[2:]:
    for clip in sorted((MV / 'h3').glob(f'{k}_s*/clip.mp4')):
        tag = clip.parent.name
        for i, (a, b) in enumerate(W.get(k, [])):
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(max(0, a - 0.05)), '-i', str(clip), '-t', str(b - a + 0.1),
                            '-vf', f"fps={os.environ.get('FPS', '8')}", '-q:v', '2', str(out / f'{tag}_w{i}_%02d.jpg')], check=True)
print(len(list(out.glob('*.jpg'))), 'frames')
