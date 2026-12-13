# -*- coding: utf-8 -*-
"""YouTube 縮圖 1280×720：底圖取 MV 插圖（預設 s26 臉部特寫），字用 Noto Sans CJK 合成，不是模型畫的。
python3 mv/tools/thumbnail.py [插圖 id] → mv/thumbnail.jpg
兩行大字用環境變數 THUMB_L1、THUMB_L2 換（預設「格莉奇」「4KB」）；字型 FONT_BLACK。"""
import os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sid = sys.argv[1] if len(sys.argv) > 1 else 's26'
im = Image.open(os.path.join(HERE, 'art', sid + '.webp')).convert('RGB').resize((1280, 720), Image.LANCZOS)
# 左半壓暗，字放左邊；臉在畫面中間偏右不被擋
shade = Image.new('L', (1280, 720))
d = ImageDraw.Draw(shade)
for x in range(1280):
    d.line([(x, 0), (x, 720)], fill=int(max(0, 200 - x * 0.42)))
im = Image.composite(Image.new('RGB', im.size, (18, 10, 36)), im, shade)
F = os.environ.get('FONT_BLACK', '/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc')


def text(xy, s, size, fill, glow, shift=0):
    f = ImageFont.truetype(F, size)
    layer = Image.new('RGBA', im.size)
    g = ImageDraw.Draw(layer)
    g.text(xy, s, font=f, fill=glow)
    layer = layer.filter(ImageFilter.GaussianBlur(10))
    im.paste(layer, (0, 0), layer)
    dr = ImageDraw.Draw(im)
    if shift:   # 故障分色：粉、青各偏一點
        dr.text((xy[0] - shift, xy[1]), s, font=f, fill=(255, 111, 216))
        dr.text((xy[0] + shift, xy[1]), s, font=f, fill=(111, 232, 255))
    dr.text(xy, s, font=f, fill=fill, stroke_width=3, stroke_fill=(18, 10, 36))


text((60, 150), os.environ.get('THUMB_L1', '格莉奇'), 150, (255, 255, 255), (167, 119, 255, 255), shift=6)
text((60, 330), os.environ.get('THUMB_L2', '4KB'), 190, (255, 255, 255), (255, 111, 216, 255), shift=7)
text((66, 575), 'Official MV', 56, (111, 255, 200), (18, 10, 36, 255))
out = os.path.join(HERE, 'thumbnail.jpg')
im.save(out, quality=90)
print(out, im.size, os.path.getsize(out) // 1024, 'KB')
