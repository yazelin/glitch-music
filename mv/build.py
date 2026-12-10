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
    bg = SB['backgrounds'][0]
    data = dict(title=SB['title'], dur=round(dur, 3), titleEnd=2.1, endT=SB['end_card']['t'], shots=shots, lines=lines, rig=rig,
                rigbg=export(dict(id=bg['id'], take=bg.get('take'))))
    os.makedirs(os.path.join(HERE, 'build'), exist_ok=True)
    open(os.path.join(HERE, 'build', 'data.js'), 'w', encoding='utf-8').write('const MV = ' + json.dumps(data, ensure_ascii=False) + ';\n')
    print(len(shots), '鏡（插圖', sum(s['kind'] == 'art' for s in shots), '）', '歌詞', len(lines), '句', '長', dur)
