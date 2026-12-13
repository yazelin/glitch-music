# -*- coding: utf-8 -*-
"""whisper.cpp 逐字輸出 → mv/asr_words.json（卡拉 OK 逐字填色的時間來源，karaoke.py 讀）。
  whisper-cli -m ggml-large-v3-turbo.bin -f <歌曲 wav> -l zh --max-len 1 -oj -of mv/build/words
  python3 mv/tools/asr_words.py mv/build/words.json
輸出格式：{"_說明": …, "words": [[起秒, 迄秒, 字], …]}。辨識錯字沒關係，karaoke.py 只取時間、字依歌詞。"""
import json, sys
from pathlib import Path

MV = Path(__file__).resolve().parents[1]
src = json.loads(Path(sys.argv[1]).read_text('utf-8'))
words = []
for s in src.get('transcription') or src.get('segments') or []:
    off = s.get('offsets') or {}
    a, b = off.get('from', 0) / 1000, off.get('to', 0) / 1000
    t = s.get('text', '').strip()
    if t:
        words.append([round(a, 2), round(b, 2), t])
out = {'_說明': 'whisper large-v3-turbo 對原曲的逐字時間（秒），給卡拉 OK 逐字填色用。', 'words': words}
(MV / 'asr_words.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), 'utf-8')
print(len(words), '字 →', MV / 'asr_words.json')
