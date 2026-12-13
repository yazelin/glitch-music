# -*- coding: utf-8 -*-
"""MV 專用骨架 rig（v1～v4 用，v5 沒有骨架鏡）：以 yazelin/glitch-2d 的 character/glitch/rig.json 為底（環境變數 GLITCH_2D，預設 ~/glitch-2d），
只在 MV 渲染時由 rig_render.cjs 攔截請求換上，glitch-2d 不改。
改的地方：
  1. 張嘴換成「笑著張口」：同一張 face-features.png 右下角原本就有的 D 字形笑口（跟原本的 O 型張嘴同一套線條與上色）。
     兩個都放進 mouth 欄位：default＝笑口，o＝原本的 O 型（慌張、委屈時用）。
  2. 腮紅：mv/rig/blush.webp（程式畫的淡粉橢圓＋三條斜線），type=blush，透明度跟 smile 走；位置避開畫面左側臉頰的像素十字。
  python3 mv/tools/make_mv_rig.py → mv/rig/glitch-mv.rig.json、mv/rig/blush.webp"""
import json, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

MV = Path(__file__).resolve().parents[1]
SRC = Path(os.environ.get('GLITCH_2D', os.path.expanduser('~/glitch-2d'))) / 'character/glitch/rig.json'
rig = json.load(open(SRC))

# 腮紅貼圖：240×120，柔邊粉色橢圓＋三條短斜線（日系動畫常見畫法）
W, H = 240, 120
im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
d.ellipse((20, 22, W - 20, H - 22), fill=(255, 120, 160, 150))
im = im.filter(ImageFilter.GaussianBlur(14))
d = ImageDraw.Draw(im)
for k in range(3):
    x = 78 + k * 34
    d.line((x + 12, 44, x - 4, 76), fill=(240, 90, 130, 170), width=5)
(MV / 'rig').mkdir(exist_ok=True)
im.save(MV / 'rig' / 'blush.webp', lossless=True)

rig['textures']['blush'] = {'src': '/mv-rig/blush.webp'}
parts = rig['parts']
i = next(k for k, p in enumerate(parts) if p['id'] == 'mouth')
o = parts[i]
o.update(slot='mouth', variant='o', label='張嘴・O 型（慌張、委屈）')
smile = {**o, 'id': 'mouth-smile', 'label': '張嘴・笑口（MV 唱歌預設）', 'variant': 'default',
         'uv': [1009, 933, 150, 116], 'rect': [480, 466, 40, 31]}
parts.insert(i + 1, smile)
face = next(p for p in parts if p['id'] == 'face')
for side, x in (('left', 392), ('right', 556)):
    parts.insert(parts.index(face) + 1, {'id': f'blush-{side}', 'label': f'腮紅・{side}', 'texture': 'blush', 'uv': [0, 0, W, H],
                                          'rect': [x, 448, 56, 28], 'node': 'head', 'type': 'blush', 'face': True, 'explode': [0, 0],
                                          })
json.dump(rig, open(MV / 'rig' / 'glitch-mv.rig.json', 'w'), ensure_ascii=False)
print('ok', len(parts), 'parts')
