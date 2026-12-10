# -*- coding: utf-8 -*-
"""讀 mv/storyboard.json＋mv/lyrics.lrc＋mv/rig_cues.json，寫 mv/build/data.js 給 mv.html，並把選定插圖轉成 mv/art/<id>.webp。
python3 mv/build.py
以 ~/larch-ember/site/build_mv.py 為底：分鏡 start 換成秒、檢查順序與音檔長度，最後一鏡演到歌結束。
- 插圖選定版：mv/art/raw/<id>.png，若 storyboard 該鏡有 take 欄就用 <id>-<take>.png
- WebP 縮到 1920 寬、品質 82，這份進 git；原圖 raw/ 不進 git
- lyrics.lrc 是 MV 專用的字幕時間軸：口白拆成短句、空白行代表收字幕"""
import json, os, re, subprocess
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SB = json.load(open(os.path.join(HERE, 'storyboard.json'), encoding='utf-8'))
CUES = json.load(open(os.path.join(HERE, 'rig_cues.json'), encoding='utf-8'))
AUDIO = os.path.normpath(os.path.join(HERE, SB['audio']))
FPS = 30


def lrc():
    out = []
    for raw in open(os.path.join(HERE, 'lyrics.lrc'), encoding='utf-8'):
        m = re.match(r'^\[(\d+):(\d+\.\d+)\](.*)$', raw.strip())
        if m: out.append(dict(t=int(m.group(1)) * 60 + float(m.group(2)), text=m.group(3).strip()))
    for a, b in zip(out, out[1:]):
        assert b['t'] > a['t'], f'歌詞時間沒有往前：{a} {b}'
        a['end'] = b['t']
    out[-1]['end'] = out[-1]['t'] + 5
    return [l for l in out if l['text']]


def duration(p):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]))


def export(s):
    src = os.path.join(HERE, 'art', 'raw', s['id'] + (f"-{s['take']}" if s.get('take') else '') + '.png')
    out = os.path.join(HERE, 'art', s['id'] + '.webp')
    if True:   # 每次重轉：換 take 時來源可能比舊 WebP 還舊，比 mtime 會漏掉（踩過：s09 換版沒換到）
        im = Image.open(src).convert('RGB')
        w, h = im.size
        if w / h < 16 / 9:   # 1536×1024 裁成 16:9，保留上方 45%、下方 55% 的比例（臉多半在上半）
            nh = round(w * 9 / 16); top = round((h - nh) * 0.45); im = im.crop((0, top, w, top + nh))
        im = im.resize((1920, 1080), Image.LANCZOS)
        im.save(out, quality=82, method=6)
    return 'art/' + s['id'] + '.webp'


if __name__ == '__main__':
    lines = lrc()
    dur = duration(AUDIO)
    shots = []
    for s in SB['shots']:
        t0 = s['start']
        if t0 is None:
            t0 = next(l['t'] for l in lines if l['text'] == s['start_lyric'] and l['t'] > s['start_after'])
        d = dict(id=s['id'], kind=s['kind'], t0=round(t0, 3), move=s['move'], lyric=s['lyric'])
        if s['kind'] == 'art':
            d['img'] = export(s)
        else:
            d['seg'] = s.get('seg', s['id'][:2])
        shots.append(d)
    for a, b in zip(shots, shots[1:]):
        assert b['t0'] > a['t0'], f'分鏡時間沒有往前：{a["id"]} {b["id"]}'
        a['t1'] = b['t0']
    shots[-1]['t1'] = round(dur, 3)
    rig = {k: dict(f0=round(v['from'] * FPS), f1=round(v['to'] * FPS)) for k, v in CUES.items() if not k.startswith('_')}
    for s in shots:
        if s['kind'] == 'rig':
            r = rig[s['seg']]
            assert r['f0'] <= round(s['t0'] * FPS) and round(s['t1'] * FPS) <= r['f1'], f"{s['id']} 超出骨架段 {s['seg']} 的範圍"
    for s, src in zip(shots, SB['shots']):
        s['tx'] = src.get('tx', 'fade'); s['theme'] = src.get('theme', '')
    BG = {b['id']: b for b in SB['backgrounds']}
    themes = {k: dict(bg=export(dict(id=v['bg'], take=BG[v['bg']].get('take'))), glow=v['glow']) for k, v in SB['themes'].items()}
    beats = json.load(open(os.path.join(HERE, 'build', 'beats.json')))
    B = beats['beats']
    snap = lambda t: min(B, key=lambda b: abs(b - t)) if min(abs(b - t) for b in B) < 0.2 else t
    # 骨架鏡的景別：每句換一次（最後副歌每兩拍再多切一次），切點吸到最近的拍子
    FR = {'wide': (0.82, 1160, 465), 'mid': (1.0, 1190, 330), 'close': (1.72, 1060, 430), 'closeL': (1.6, 740, 420), 'midL': (1.05, 720, 345)}
    PAT = {'room': ['mid', 'close', 'wide', 'closeL', 'midL', 'close', 'mid', 'closeL'],
           'street': ['wide', 'closeL', 'mid', 'close', 'midL', 'closeL', 'wide', 'close'],
           'sky': ['close', 'wide', 'closeL', 'mid', 'close', 'midL', 'closeL', 'wide']}
    cams = []
    for s in shots:
        if s['kind'] != 'rig': continue
        if s['id'] == 'c0':
            cams.append(dict(t=0.0, f='close', dir=-1)); continue
        cuts = [s['t0']] + [l['t'] for l in lines if s['t0'] + 0.3 < l['t'] < s['t1'] - 0.3]
        if s['theme'] == 'sky':   # 高潮：句子中間在拍上再切一次
            extra = [b for b in B if s['t0'] < b < s['t1'] - 0.5]
            for a, b in zip(cuts, cuts[1:] + [s['t1']]):
                mid = [x for x in extra if a + 1.2 < x < b - 0.8]
                if mid: cuts.append(mid[len(mid) // 2])
        cuts = sorted(set(round(snap(c) if c != s['t0'] else c, 3) for c in cuts))
        pat = PAT[s['theme']]
        for i, c in enumerate(cuts):
            cams.append(dict(t=c, f=pat[(i + len(cams)) % len(pat)], dir=1 if i % 2 else -1))
    # 大字動態排版：口白與「這不是 Bug，是 Feature！」；逐字出現的時間吸到人聲起音
    ON = beats['vocal_onsets']
    SPOKEN = {'雖然我的記憶體只有 4KB', '但我會把你們給我的每一個支持', '都儲存在最重要的核心硬碟裡！', '大家要記得經常來部落格看我', '不然……我可能會忘記你喔？', '這不是 Bug，是 Feature！'}
    for l in lines:
        if l['text'] in SPOKEN:
            chars = [c for c in l['text']]
            span = min(l['end'] - l['t'], len(chars) * 0.26) * 0.85
            ts = []
            for i in range(len(chars)):
                t = l['t'] + 0.12 + span * i / max(1, len(chars))
                near = [o for o in ON if abs(o - t) < 0.12]
                ts.append(round(min(near, key=lambda o: abs(o - t)) if near else t, 3))
            l['kin'] = [max(ts[i], ts[i - 1] + 0.03) if i else ts[i] for i in range(len(ts))]
    # 「逼——嗶」：句子裡每一拍一次故障爆閃（最多 4 次）
    bursts = []
    for l in lines:
        if l['text'].startswith('逼——嗶'):
            bursts += [b for b in B if l['t'] - 0.05 <= b < l['end'] - 0.02][:4]
    data = dict(title=SB['title'], dur=round(dur, 3), titleEnd=3.4, endT=SB['end_card']['t'], shots=shots, lines=lines, rig=rig,
                themes=themes, frames=FR, cams=cams, beats=B, strength=beats['strength'], bursts=[round(b, 3) for b in bursts])
    os.makedirs(os.path.join(HERE, 'build'), exist_ok=True)
    open(os.path.join(HERE, 'build', 'data.js'), 'w', encoding='utf-8').write('const MV = ' + json.dumps(data, ensure_ascii=False) + ';\n')
    print(len(shots), '鏡（插圖', sum(s['kind'] == 'art' for s in shots), '）', '歌詞', len(lines), '句', '長', dur)
