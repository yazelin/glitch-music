#!/usr/bin/env bash
# 選定 H3 片段：bash mv/tools/take_clip.sh <鍵> <種子>  → mv/clips/<鍵>.mp4（全關鍵格、無聲，方便合成頁逐格取）
set -eu
MV=$(cd "$(dirname "$0")/.." && pwd); mkdir -p "$MV/clips"
ffmpeg -v error -y -i "$MV/h3/$1_s$2/clip.mp4" -an -c:v libx264 -crf 14 -preset slow -g 1 -pix_fmt yuv420p "$MV/clips/$1.mp4"
echo "$1 ← s$2" >> "$MV/clips/picks.txt"
