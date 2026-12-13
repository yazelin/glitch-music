# -*- coding: utf-8 -*-
"""v3 動畫版合成資料：mv/timeline_v3.json＋lyrics.lrc＋拍點＋卡拉 OK 逐字時間 → mv/build/data3.js（v3.html 讀）。
H3 片段放在 mv/clips/<鍵>.mp4（選定的那一版，全幀關鍵格方便逐格取）；還沒有的鏡用首幀插圖推鏡代替。
  python3 mv/build_v3.py"""
import json, os, re, subprocess, sys
from pathlib import Path
from PIL import Image

MV = Path(__file__).resolve().parent
sys.path.insert(0, str(MV / 'tools'))
from karaoke import char_times  # noqa: E402

TL = json.load(open(MV / 'timeline_v3.json'))['shots']
SB = json.load(open(MV / 'storyboard.json'))
FR = {s['id']: s for s in SB.get('shots', []) + SB.get('backgrounds', []) + SB.get('v3_frames', [])}
BEATS = json.load(open(MV / 'build' / 'beats.json'))
B = BEATS['beats']
DUR = 194.96


def art(fid):
    """首幀插圖 → mv/art/<id>.webp（1920×1080），已有就沿用。"""
    t = FR.get(fid, {}).get('take')
    src = MV / 'art' / 'raw' / (f'{fid}-{t}.png' if t else f'{fid}.png')
    out = MV / 'art' / f'{fid}.webp'
    if not src.exists(): return out.exists() and f'art/{fid}.webp' or None   # 首幀還沒產出：合成頁暫用骨架背景
    if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
        im = Image.open(src).convert('RGB')
        s = max(1920 / im.width, 1080 / im.height)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        x, y = (im.width - 1920) // 2, (im.height - 1080) // 2
        im.crop((x, y, x + 1920, y + 1080)).save(out, quality=86)
    return f'art/{fid}.webp'


# 歌詞
lines = []
for ln in open(MV / 'lyrics.lrc', encoding='utf-8'):
    m = re.match(r'\[(\d+):(\d+(?:\.\d+)?)\](.*)', ln)
    if not m: continue
    lines.append([int(m[1]) * 60 + float(m[2]), m[3].strip()])
L = []
for i, (t, txt) in enumerate(lines):
    if not txt: continue
    end = lines[i + 1][0] if i + 1 < len(lines) else DUR
    end = min(end, t + 6.5)
    L.append(dict(t=round(t, 3), end=round(end, 3), text=txt, k=char_times(t, end, txt)))

SEC = [(0, 'intro'), (3.5, 'verse'), (19.5, 'pre'), (28.0, 'chorus'), (60.5, 'inter'), (73.4, 'verse'), (92.21, 'pre'),
       (103.6, 'chorus'), (134.77, 'bridge'), (153.0, 'final'), (186.31, 'outro')]
sec_at = lambda t: [s for a, s in SEC if a <= t + 1e-6][-1]
SPOKEN = ('雖然我的記憶體', '但我會把你們', '都儲存在最重要', '大家要記得', '不然……我可能', '這不是 Bug')
for l in L:
    l['sec'] = sec_at(l['t'])
    l['big'] = l['text'].startswith(SPOKEN)

# 鏡頭：骨架鏡的景別（臉的位置 fx, fy 與縮放 s；臉在 1040×1080 骨架截圖裡約 (600, 330)）
FRAMES = {'wide': (0.82, 1160, 465), 'mid': (1.0, 1190, 330), 'close': (1.75, 1080, 430), 'closeL': (1.65, 760, 420), 'midL': (1.05, 720, 345),
          'xclose': (2.3, 960, 470)}
snap = lambda t: min(B, key=lambda b: abs(b - t)) if min(abs(b - t) for b in B) < 0.2 else t
# 逐格稽核後手動指定的取段起點（秒）：避開片段裡手指出錯的那幾格
OFF = {'D09_0': 0.5, 'D10': 0.7, 'J07c_2': 0.3}   # J07c_2：d1k 片段 1.3 秒後變雙拳，改取前段
_LEN = {}


def clip_len(key):
    """mv/clips/<鍵>.mp4 的長度（秒）。"""
    if key not in _LEN:
        r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(MV / 'clips' / f'{key}.mp4')],
                           capture_output=True, text=True, check=True)
        _LEN[key] = float(r.stdout.strip())
    return _LEN[key]


# 骨架鏡換成 H3 唱歌鏡：某骨架鏡底下的唱歌分段片段全部選好（clips/<id>.mp4 都在）才整鏡換掉，缺一段就維持骨架
ALT = json.load(open(MV / 'timeline_v3.json')).get('sing_alt', [])
def with_sing_alt(tl):
    out = []
    for s in tl:
        segs = [a for a in ALT if a['rig'] == s['id']]
        if s['kind'] == 'rig' and segs and all((MV / 'clips' / f"{a['id']}.mp4").exists() for a in segs):
            for i, a in enumerate(sorted(segs, key=lambda a: a['t0'])):
                out.append(dict(a, zone=s['zone'], tx=s['tx'] if i == 0 else 'cut', sec=s['sec']))
        else:
            out.append(s)
    return out
TL = with_sing_alt(TL)

shots, cams, clips, uses = [], [], {}, {}
for s in TL:
    o = dict(id=s['id'], t0=s['t0'], t1=s['t1'], kind=s['kind'], zone=s['zone'], tx=s['tx'], sec=s['sec'])
    if s['kind'] == 'h3':
        key = s['frame'] if s['frame'].startswith('d') else s['id']
        o.update(key=key, img=art(s['frame']), speed=s.get('speed', 1.0))
        if (MV / 'clips' / f'{key}.mp4').exists(): o['clip'] = f'clips/{key}.mp4'
        # 同一段舞蹈片段被多個鏡頭用到時，每次往後取一段，避免重複同一個動作（片段約 4.4 秒）
        n = uses.get(key, 0); uses[key] = n + 1
        span = (s['t1'] - s['t0']) * s.get('speed', 1.0)
        o['off'] = round(min(1.3 * n, max(0.0, 4.3 - span)), 2) if key.startswith('d') else 0.0
        if not key.startswith('d') and not s.get('sing') and 'clip' in o:
            # 非舞蹈鏡：H3 是圖生影片，開頭幾乎等於首幀，動作在後段才發生 → 取段對齊片段尾端（唱歌鏡要對嘴，維持從頭取）
            o['off'] = round(max(0.0, clip_len(key) - span - 0.1), 2)
            if 'clip_a' in s: o['off'] = round(max(0.0, min(s['clip_a'] - 0.05, clip_len(key) - span - 0.1)), 2)   # 逐鏡指定的取段起點
        if s.get('sing'): o['off'] = 0.05   # 唱歌鏡（含分段）：送進 H3 的人聲從 t0-0.1 起，取段 +0.05 剛好對上歌
        if s['id'] in OFF: o['off'] = OFF[s['id']]
    else:
        o['theme'] = s['theme']
        # 景別：字幕在左＝臉放右；在右＝臉放左；大字口白＝中景與全景輪替；其他依句子輪替近景
        inside = [l['t'] for l in L if s['t0'] + 0.3 < l['t'] < s['t1'] - 0.3]
        cuts = [s['t0']] + [snap(t) for t in inside]
        if s['sec'] == 'final' and s['zone'] == 'big':   # 最後副歌口白：句中再切一次
            extra = [b for b in B if s['t0'] < b < s['t1'] - 0.5]
            for a, b in zip(cuts, cuts[1:] + [s['t1']]):
                mid = [x for x in extra if a + 1.2 < x < b - 0.8]
                if mid: cuts.append(mid[len(mid) // 2])
            cuts.sort()
        pat = {'big': ['mid', 'close', 'wide', 'closeL', 'midL'], 'left': ['close'], 'right': ['closeL'], 'bottom': ['mid', 'close'],
               'auto': ['close', 'closeL']}[s['zone']]
        for i, c in enumerate(cuts):
            f = pat[(i + len(cams)) % len(pat)]
            if s['t1'] - s['t0'] < 0.6: f = 'xclose'   # 快切裡的骨架一刀：大特寫
            cams.append(dict(t=round(c, 3), f=f, dir=1 if (i + len(cams)) % 2 else -1))
    shots.append(o)

# 「逼——嗶」故障爆閃：每拍一次，最多 4 次；全畫面閃之間至少隔 0.34 秒（每秒不超過 3 次）
bursts = []
for l in L:
    if l['text'].startswith('逼——嗶'):
        for b in [b for b in B if l['t'] - 0.05 <= b < l['end'] - 0.02][:4]:
            if not bursts or b - bursts[-1] >= 0.34: bursts.append(round(b, 3))

RIGSEG = {'v3a': (1.75, 20.5), 'v3f': (83.33, 85.17), 'v3c1': (28.0, 60.5), 'v3c2': (103.6, 134.77), 'v3c3': (149.81, 186.31)}
rig = {}
for k, (a, b) in RIGSEG.items():
    d = MV / 'build' / 'rig' / k
    fr = sorted(int(p.stem) for p in d.glob('*.png')) if d.exists() else []
    rig[k] = dict(f0=round(a * 30), f1=round(b * 30), have=len(fr))
THEMES = {'room': dict(bg=art('bg_rig'), glow='255,111,216'), 'street': dict(bg=art('bg_c2'), glow='111,232,255'),
          'sky': dict(bg=art('bg_c3'), glow='255,170,90'), 'dark': dict(bg=art('b1'), glow='255,190,120')}
data = dict(dur=DUR, titleEnd=3.4, endT=SB['end_card']['t'], shots=shots, lines=L, cams=cams, frames=FRAMES, beats=B,
            strength=BEATS['strength'], bursts=bursts, rig=rig, rigseg=RIGSEG, themes=THEMES, sec=SEC)
(MV / 'build').mkdir(exist_ok=True)
(MV / 'build' / 'data3.js').write_text('const MV = ' + json.dumps(data, ensure_ascii=False) + ';\n', encoding='utf-8')
print(len(shots), '鏡；換成唱歌鏡', sum(1 for s in TL if s.get('rig')), '段；有 H3 片段', sum('clip' in s for s in shots), '；歌詞', len(L), '句；骨架鏡頭', len(cams), '；爆閃', len(bursts))
