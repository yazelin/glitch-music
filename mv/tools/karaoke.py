# -*- coding: utf-8 -*-
"""卡拉 OK 逐字填色時間：mv/lyrics.lrc 每句 × mv/asr_words.json（whisper 逐字時間，MV 時間軸要減 0.15 秒，跟 lyrics.lrc 一致）。
被 build.py 匯入：char_times(line_t, line_end, text) → 每個字開始填色的秒數。
做法：取句子時間窗內 whisper 辨識出的字，依字序比例對到歌詞的每個字（辨識錯字不影響時間），再保證遞增、不超出句尾。"""
import json
from pathlib import Path
W = [(a - 0.15, b - 0.15, w) for a, b, w in json.load(open(Path(__file__).resolve().parents[1] / 'asr_words.json'))['words']]
SKIP = set(' ，、。！？…—「」『』,.!?~～')


def char_times(t0, t1, text):
    chars = [c for c in text]
    real = [i for i, c in enumerate(chars) if c not in SKIP]
    ws = []
    for a, b, w in W:
        if t0 - 0.25 <= a < t1 - 0.05:
            n = max(1, len([c for c in w.strip() if c not in SKIP]))
            for k in range(n): ws.append(a + (b - a) * k / n)
    out = [None] * len(chars)
    if len(ws) >= max(2, len(real) // 2):
        for j, i in enumerate(real):
            out[i] = ws[min(len(ws) - 1, round(j * (len(ws) - 1) / max(1, len(real) - 1)))]
    else:
        span = min(t1 - t0, len(real) * 0.3)
        for j, i in enumerate(real): out[i] = t0 + span * j / max(1, len(real))
    last = t0
    for i in range(len(chars)):
        if out[i] is None: out[i] = last
        out[i] = round(min(max(out[i], last), t1 - 0.05), 3); last = out[i]
    return out


if __name__ == '__main__':
    print(char_times(44.9, 45.81, '記憶體，記憶體'))
    print(char_times(28.37, 32.11, '雖然我的記憶體只有 4KB'))
