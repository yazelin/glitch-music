# -*- coding: utf-8 -*-
"""列出每個非舞蹈 H3 鏡的取段：片段長、鏡長、speed、off、用到的時段與占片段比例；並替每鏡在用到的時段抽首、中、尾三格拼成一張。
  python3 mv/tools/cut_table.py                 → 印表
  python3 mv/tools/cut_table.py <輸出資料夾>     → 另外輸出 <鏡id>.jpg（三格橫排）與 table.md（給 codex 照 move 欄判斷關鍵動作有沒有入鏡）
先跑 build_v3.py；取格位置＝(t - t0) * speed + 0.05 + off，跟 v3.js 一樣。"""
import json, re, subprocess, sys
from pathlib import Path
MV = Path(__file__).resolve().parents[1]
d = (MV / 'build' / 'data3.js').read_text()
shots = json.loads(re.search(r'"shots":\s*(\[.*?\])\s*,\s*"', d, re.S).group(1))
_J = json.load(open(MV / 'timeline_v3.json')); TL = {s['id']: s for s in _J['shots'] + _J.get('sing_alt', [])}


def clip_len(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)],
                                capture_output=True, text=True, check=True).stdout)


rows = []
for s in shots:
    if s.get('kind') != 'h3' or s['key'].startswith('d') or 'clip' not in s: continue
    L = clip_len(MV / s['clip']); dur = s['t1'] - s['t0']; sp = s.get('speed', 1.0)
    a = 0.05 + s.get('off', 0.0); b = a + dur * sp
    rows.append(dict(id=s['id'], L=L, dur=dur, sp=sp, off=s.get('off', 0.0), a=a, b=b, pct=(b - a) / L, sing=TL[s['id']].get('sing'),
                     move=TL[s['id']]['move'], cam=TL[s['id']]['cam'], clip=s['clip']))
hdr = '| 鏡 | 片段長 | 鏡長 | speed | off | 用到時段 | 占比 | 唱歌 |\n|---|---|---|---|---|---|---|---|'
lines = [hdr] + [f"| {r['id']} | {r['L']:.2f} | {r['dur']:.2f} | {r['sp']:.2f} | {r['off']:.2f} | {r['a']:.2f}–{r['b']:.2f} | {r['pct']:.0%} | {'是' if r['sing'] else ''} |" for r in rows]
print('\n'.join(lines))
if len(sys.argv) > 1:
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    md = []
    for r in rows:
        ts = [r['a'], (r['a'] + r['b']) / 2, max(r['a'], r['b'] - 0.04)]
        ins = []
        for t in ts: ins += ['-ss', f'{t:.3f}', '-i', str(MV / r['clip'])]
        fc = ''.join(f'[{i}]trim=end_frame=1,scale=560:-1[v{i}];' for i in range(3)) + '[v0][v1][v2]hstack=3'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', fc, '-frames:v', '1', str(out / f"{r['id']}.jpg")], check=True)
        md.append(f"## {r['id']}（用到片段 {r['a']:.2f}–{r['b']:.2f} 秒，片段長 {r['L']:.2f}，speed {r['sp']}）\n- 動作（move）：{r['move']}\n- 運鏡：{r['cam']}\n- 拼圖：{out / (r['id'] + '.jpg')}（左＝首、中、右＝尾）\n")
    (out / 'table.md').write_text('\n'.join(lines) + '\n\n' + '\n'.join(md))
    print(len(rows), '鏡 →', out)
