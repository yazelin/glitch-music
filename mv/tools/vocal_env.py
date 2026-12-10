# -*- coding: utf-8 -*-
"""從分離出的人聲軌算每一格（30fps）的嘴型輸入，寫 mv/build/env.json。
用法：python3 mv/tools/vocal_env.py <vocals.wav>
  人聲軌用 demucs 分（README 有指令）；原曲是混音，直接拿原曲算嘴巴會跟著伴奏開合。
骨架的嘴型公式是 mouthOpen = (rms - .012) * 4.2（glitch-2d/engine/motion.js 的 mouthFromRms），
這裡先把人聲 RMS 換成想要的張嘴量，再反推成骨架要吃的 rms 值：
  - 低於 GATE（0.03）一律 0：間奏、尾奏、換氣嘴巴閉上（量過：間奏殘響最大 0.011，人聲 0.11～0.2）
  - GATE 到 PEAK 之間拉成 0～0.9，指數 0.8 讓小聲的字也看得到開口
視窗 768 樣本（16ms），比 AnalyserNode 的 1024 短一點，字跟字之間的起伏比較明顯。"""
import json, subprocess, sys
from pathlib import Path
import numpy as np

FPS, SR, WIN, GATE, PEAK = 30, 48000, 768, 0.03, 0.2
x = np.frombuffer(subprocess.check_output(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-']), np.float32)
n = int(len(x) / SR * FPS) + 1
out = []
for f in range(n):
    end = int(f / FPS * SR)
    seg = x[max(0, end - WIN):end]
    v = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
    m = 0.0 if v < GATE else min(1.0, (v - GATE) / (PEAK - GATE)) ** 0.8 * 0.9
    out.append(round(m / 4.2 + 0.012, 4) if m > 0 else 0)
p = Path(__file__).resolve().parents[1] / 'build' / 'env.json'
p.write_text(json.dumps({'fps': FPS, 'env': out}))
print(p, len(out), 'frames, open', sum(1 for v in out if v), 'frames')
