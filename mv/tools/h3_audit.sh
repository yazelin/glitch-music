#!/usr/bin/env bash
# H3 片段逐格稽核：bash mv/tools/h3_audit.sh <輸出資料夾> <鍵_s種子> [...]
# 每段每秒抽 3 格全解析度 jpg 到輸出資料夾，再派 codex 用 mv/tools/h3_audit_prompt.txt 逐格數手指、查正典。
set -eu
MV=$(cd "$(dirname "$0")/.." && pwd); OUT=$1; shift; mkdir -p "$OUT"
for k in "$@"; do ffmpeg -v error -y -i "$MV/h3/$k/clip.mp4" -vf fps=3 -q:v 2 "$OUT/${k}_%02d.jpg"; done
ls "$OUT" | wc -l
