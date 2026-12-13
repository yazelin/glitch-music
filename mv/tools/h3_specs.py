# -*- coding: utf-8 -*-
"""v3 動畫版：把 mv/anime_shots.json 的鏡頭轉成 H3 spec。
  python3 mv/tools/h3_specs.py <批次名> <鏡id> [<鏡id> ...]  → mv/h3/<鏡id>_s<種子>/{spec.json, first.png, audio.wav}，清單寫 mv/h3/<批次名>.txt
每鏡：frame（插圖 id，讀 mv/art/raw/<id>[-take].png）、dur（秒，H3 至少 4 秒，剪的時候再裁）、seeds、camera、action；
sing=[歌曲起點秒] 時把人聲軌那一段當固定音軌送進去，讓嘴型跟著唱（vocals.wav 路徑用環境變數 VOCALS）。"""
import json, os, subprocess, sys
from pathlib import Path
from PIL import Image

MV = Path(__file__).resolve().parents[1]
W, H = 1344, 768
_SB = json.load(open(MV / 'storyboard.json'))
SB = {s['id']: s for s in _SB.get('shots', []) + _SB.get('backgrounds', [])}
SHOTS = {s['id']: s for s in json.load(open(MV / 'anime_shots.json'))['shots']}
SB.update({f['id']: f for f in json.load(open(MV / 'storyboard.json')).get('v3_frames', [])})
# v3 時間軸的 H3 鏡：同一張舞蹈首幀（d*）只生一組，剪接時不同鏡取同一段的不同位置
_TL = json.load(open(MV / 'timeline_v3.json'))
for t in _TL['shots'] + _TL.get('sing_alt', []):
    if t['kind'] != 'h3': continue
    key = t['frame'] if t['frame'].startswith('d') else t['id']
    # 合成頁從片段的 clip_a 秒起、以 speed 倍速取 (t1-t0)*speed 秒（build_v3.py、v3.js），片段至少要這麼長，再留 0.6 秒轉場餘裕
    dur = max(t.get('clip_a', 0.0) + (t['t1'] - t['t0']) * t.get('speed', 1.0) + 0.6, 4.0)
    if key in SHOTS: SHOTS[key]['dur'] = max(SHOTS[key]['dur'], dur); continue
    SHOTS[key] = {'id': key, 'frame': t['frame'], 'dur': round(dur, 2), 'seeds': [11, 12, 13] if key.startswith('d') else [11, 12],
                  'sing': (t['t0'] - 0.1) if t.get('sing') else None, 'camera': t['cam'],
                  'action': 'Starting from <Picture 1>, ' + t['move'][0].lower() + t['move'][1:] +
                            (' She sings with a bright smile, her mouth moving naturally with the soundtrack, eyes looking into the camera.' if t.get('sing') else
                             ' Her hair and the tips of her cat-ear antennas move naturally with her motion.')}
VOCALS = os.environ.get('VOCALS', str(MV / 'build' / 'sep' / 'htdemucs' / 'glitch-4kb' / 'vocals.wav'))
STYLE = ("a modern Japanese TV-anime music video: clean cel shading with soft airbrushed gradients, thin dark-violet line art, soft bloom, "
         "pastel colors with neon purple, cyber pink, mint and cyan accents, smooth high-quality key animation that keeps the exact drawing style, "
         "line art and colors of <Picture 1>")
GLITCH = ("Glitch, a petite cheerful anime AI girl exactly as drawn in <Picture 1>: short fluffy pastel-cyan-to-lavender bob with one curly ahoge, "
          "two small mechanical cat-ear antennas with glowing cyan square tips, big cyan-blue eyes, one tiny cyan pixel-cross mark on the cheek on the left side of the image, "
          "oversized pale lavender hoodie with a small black badge reading ERROR in the middle of the chest, black crossbody strap from the left-side shoulder to a clear pouch at the right-side hip")
COMMON = ["Glitch keeps the same face, hair, antennas, outfit and proportions as in <Picture 1> for the whole clip; the pixel-cross mark stays on the cheek on the left side of the image.",
          "The word ERROR appears only on the small badge in the middle of her chest; no other text, letters or signs appear anywhere.",
          "Her hands always have five fingers.", "No extra characters appear.",
          "The colors, light and drawing style stay exactly as in <Picture 1>; the camera never cuts to another shot."]


def frame_path(fid, take=None):
    t = take if take is not None else SB.get(fid, {}).get('take')
    return MV / 'art' / 'raw' / (f'{fid}-{t}.png' if t else f'{fid}.png')


def first_frame(src, dst):
    im = Image.open(src).convert('RGB')
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    im.crop((x, y, x + W, y + H)).save(dst)


batch, ids = sys.argv[1], sys.argv[2:]
if ids == ['all']: ids = [k for k in SHOTS if not k.startswith('t_')]
out = []
for sid in ids:
    s = SHOTS[sid]
    s.setdefault('has_glitch', SB.get(s['frame'], {}).get('character', True) is not False)   # 首幀標 character: false＝空景，不帶角色
    dur = max(4.0, s['dur'])
    for seed in ([int(x) for x in os.environ['SEEDS'].split(',')] if os.environ.get('SEEDS') else s['seeds']):
        d = MV / 'h3' / f'{sid}_s{seed}'; d.mkdir(parents=True, exist_ok=True)
        first_frame(frame_path(s['frame'], s.get('take')), d / 'first.png')
        if s.get('sing') is not None:
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', str(s['sing']), '-t', str(dur + 1), '-i', VOCALS, '-ac', '1', '-ar', '48000', str(d / 'audio.wav')], check=True)
        else:
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=mono', '-t', str(dur + 1), str(d / 'audio.wav')], check=True)
        shot = {'camera': s['camera'], 'action': s['action'], 'dialogue': [], 'at': None}
        if s.get('lyric') and s.get('sing') is not None:
            shot['dialogue'] = [{'subject': 'glitch', 'line': s['lyric'], 'lang': 'Chinese', 'offscreen': False,
                                 'after': 'She keeps smiling with her lips gently closed.'}]
        spec = {'duration': dur, 'size': [W, H], 'seed': seed, 'steps': 14, 'draft': False, 'style': STYLE,
                'setting': s.get('setting', 'the scene shown in <Picture 1>'), 'first_frame': 'first.png',
                'subjects': [{'key': 'glitch', 'desc': GLITCH, 'voice': 'a bright cute young girl singing voice'}] if s.get('has_glitch', True) else [],
                'audio': {'fixed': {'file': 'audio.wav'}}, 'shots': [shot],
                'constraints': COMMON if s.get('has_glitch', True) else COMMON[1:2] + COMMON[3:],
                'soundscape': 'Only the given soundtrack.', 'music': 'N/A'}
        (d / 'spec.json').write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding='utf-8')
        out.append(str(d / 'spec.json'))
(MV / 'h3' / f'{batch}.txt').write_text('\n'.join(out))
print(batch, len(out), '段')
