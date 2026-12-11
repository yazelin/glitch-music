# -*- coding: utf-8 -*-
"""唱歌鏡對嘴稽核素材：python3 mv/tools/sing_audit.py <輸出資料夾> <鍵_s種子> [...]
每段每秒抽 6 格全畫面，檔名帶時間與「唱／停」（看那一刻送進 H3 的人聲 audio.wav 有沒有聲音），
另寫 lyrics.txt 列每段實際會用到的秒數與歌詞，給 codex 照 h3_audit_prompt.txt 第 10 項判對嘴。"""
import json, subprocess, sys
from pathlib import Path
import numpy as np

MV = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
TL = json.load(open(MV / 'timeline_v3.json'))
ALT = {a['id']: a for a in TL.get('sing_alt', []) + [s for s in TL['shots'] if s.get('sing')]}
LRC = []
for ln in open(MV / 'lyrics.lrc', encoding='utf-8'):
    if ln.startswith('[') and ']' in ln:
        try:
            m, s = ln[1:ln.index(']')].split(':'); LRC.append((int(m) * 60 + float(s), ln[ln.index(']') + 1:].strip()))
        except ValueError:
            pass
FPS, SR, GATE = 6, 48000, 0.03
notes = []
for k in sys.argv[2:]:
    d = MV / 'h3' / k; sid = k.rsplit('_s', 1)[0]; a = ALT[sid]
    x = np.frombuffer(subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(d / 'audio.wav'), '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-']), np.float32)
    use = a['t1'] - a['t0'] + 0.1   # 送進去的人聲從 t0-0.1 起，成片取 0.1～0.1+鏡長
    n = int(use * FPS) + 1
    for i in range(n):
        t = i / FPS
        seg = x[int(max(0, t - 0.04) * SR):int((t + 0.04) * SR)]
        v = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
        tag = '唱' if v >= GATE else '停'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', str(d / 'clip.mp4'), '-frames:v', '1', '-q:v', '2',
                        str(OUT / f'{k}_{t:05.2f}s_{tag}.jpg')], check=True)
    lines = [f'{tt - a["t0"] + 0.1:5.2f}s {txt}' for tt, txt in LRC if a['t0'] - 1.5 < tt < a['t1']]
    notes.append(f'{k}：鏡長 {a["t1"] - a["t0"]:.2f} 秒，成片用片段 0.10～{use:.2f} 秒；附近歌詞（片段內秒數，負數表示在片段開始前就唱起）：\n  ' + '\n  '.join(lines or ['（無）']))
(OUT / 'lyrics.txt').write_text('\n\n'.join(notes) + '\n', encoding='utf-8')
print(OUT, len(list(OUT.glob('*.jpg'))), '格')
