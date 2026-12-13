# -*- coding: utf-8 -*-
"""v3 骨架對嘴段的 cue：笑著唱（MV 專用 rig）、表情依句子情緒、^^ 笑眼只在部分句尾、只渲時間軸用得到的格。
寫進 mv/rig_cues.json 的 v3a、v3f、v3c1、v3c2、v3c3。  python3 mv/tools/v3_rig_cues.py"""
import json
from pathlib import Path

MV = Path(__file__).resolve().parents[1]
TL = json.load(open(MV / 'timeline_v3.json'))['shots']
SEG = {'v3a': (1.75, 20.5), 'v3f': (83.33, 85.17), 'v3c1': (28.0, 60.5), 'v3c2': (103.6, 134.77), 'v3c3': (149.81, 186.31)}
lines = []
for ln in open(MV / 'lyrics.lrc', encoding='utf-8'):
    if ln.startswith('[0'):
        m, s = ln[1:9].split(':'); lines.append((round(int(m) * 60 + float(s), 2), ln[10:].strip()))
SEC = [(0, 'playful'), (19.5, 'anxious'), (28.0, 'bright'), (60.5, 'playful'), (92.21, 'anxious'), (103.6, 'bright'),
       (134.77, 'gentle'), (153.0, 'bright')]
mood_at = lambda t: [m for a, m in SEC if a <= t + 1e-6][-1]
rc = json.load(open(MV / 'rig_cues.json'))
for k, (a, b) in SEG.items():
    used = [(s['t0'], s['t1']) for s in TL if s['kind'] == 'rig' and a - 0.01 <= s['t0'] < b]
    keep = sorted((max(a, x - 0.45), min(b, y + 0.45)) for x, y in used)
    skip, cur = [], a
    for x, y in keep:
        if x > cur + 0.05: skip.append([round(cur, 2), round(x, 2)])
        cur = max(cur, y)
    if cur < b - 0.05: skip.append([round(cur, 2), round(b, 2)])
    moods, eyes, cues = [], [], []
    for i, (t, txt) in enumerate(lines):
        if not (a - 0.5 <= t < b): continue
        m = mood_at(t)
        if txt.startswith('我最怕你離去'): moods += [dict(t=t, mood='hurt'), dict(t=round(t + 1.25, 2), mood=m)]
        elif txt.startswith('不然……'): moods += [dict(t=t, mood='gentle')]
        else: moods.append(dict(t=t, mood=m))
        nxt = lines[i + 1][0] if i + 1 < len(lines) else t + 3
        if i % 2 == 1 and nxt - t > 1.4 and not txt.startswith('我最怕'):    # 隔句才在句尾笑眼，只留約半秒
            eyes.append([round(nxt - 0.55, 2), round(nxt - 0.08, 2)])
        if txt.startswith(('雖然我的記憶體', '大家要記得')): cues.append(dict(t=round(t + 0.1, 2), wave=True))
    for t in range(int(a) + 2, int(b), 4): cues.append(dict(t=t + 0.3, blink=True))
    rc[k] = dict(**{'from': a, 'to': b}, skip=skip, sing=True, mvrig=True, moods=sorted(moods, key=lambda m: m['t']), smileEyes=eyes,
                 cues=sorted(cues, key=lambda c: c['t']))
    print(k, '渲染', round((b - a) - sum(y - x for x, y in skip), 1), '秒；笑眼', len(eyes), '次')
json.dump(rc, open(MV / 'rig_cues.json', 'w'), ensure_ascii=False, indent=1)
