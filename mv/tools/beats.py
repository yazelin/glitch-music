# -*- coding: utf-8 -*-
"""拍點與起音：librosa 從原曲算 beat、從人聲軌算 onset，寫 mv/build/beats.json 給 mv.js 對拍用。
用法：python mv/tools/beats.py <原曲 mp3> <vocals.wav>（librosa 不在系統 Python，README 有裝法）"""
import json, sys
from pathlib import Path
import librosa, numpy as np

y, sr = librosa.load(sys.argv[1], sr=22050, mono=True)
tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units='time')
env = librosa.onset.onset_strength(y=y, sr=sr)
bt = librosa.frames_to_time(librosa.time_to_frames(beats, sr=sr), sr=sr)
# 拍的強度：該拍的 onset 強度，正規化 0～1，給特效調輕重
fr = librosa.time_to_frames(bt, sr=sr)
st = env[np.clip(fr, 0, len(env) - 1)]; st = (st / (np.percentile(st, 95) + 1e-9)).clip(0, 1)
v, _ = librosa.load(sys.argv[2], sr=22050, mono=True)
ons = librosa.onset.onset_detect(y=v, sr=sr, units='time', backtrack=False)
out = dict(tempo=float(np.atleast_1d(tempo)[0]), beats=[round(float(t), 3) for t in bt], strength=[round(float(s), 2) for s in st],
           vocal_onsets=[round(float(t), 3) for t in ons])
p = Path(__file__).resolve().parents[1] / 'build' / 'beats.json'
p.write_text(json.dumps(out))
print(p, 'tempo', round(out['tempo'], 1), 'beats', len(bt), 'vocal onsets', len(ons))
