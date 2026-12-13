#!/usr/bin/env bash
# MV 用的 H3 批次：依序試 G4 → H100 → A100 → L4，開到哪台就整批在那台跑；全部 503 就隔 10 分鐘再輪一次，最多輪 ROUNDS 次。
# 結束（含失敗、中斷）一定關機。只開一台機器。
#   bash mv/tools/run_h3_mv.sh mv/h3/test1.txt
set -u
LIST=$(realpath "$1"); WF=$(cd "$(dirname "$0")/colab" && pwd); LOG=$(dirname "$LIST")/$(basename "$LIST" .txt).log
ROUNDS=${ROUNDS:-6}; GPUS=${GPUS:-"G4 H100 A100 L4"}
cd "$WF"
cleanup() {
  python3 cloud/colab_h3.py --name ${SESSION:-h3mv} stop >/dev/null 2>&1
  echo "[關機] 完成；帳號狀態：$(colab usage 2>&1 | grep -E 'balance|rate|Active' | tr '\n' ' ')" | tee -a "$LOG"
}
trap cleanup EXIT INT TERM
mapfile -t SPECS < "$LIST"
echo "[開始] $(date) 共 ${#SPECS[@]} 段；餘額 $(colab usage 2>&1 | grep balance)" | tee "$LOG"
got=""
for r in $(seq 1 "$ROUNDS"); do
  for g in $GPUS; do
    inst=1; [ "$g" = G4 ] && inst=2
    if python3 cloud/colab_h3.py --name ${SESSION:-h3mv} start --gpu "$g" --instances "$inst" --h3-only >>"$LOG" 2>&1; then got=$g; break 2; fi
    echo "[第 $r 輪] $g 分不到" | tee -a "$LOG"
    python3 cloud/colab_h3.py --name ${SESSION:-h3mv} stop >/dev/null 2>&1
  done
  [ "$r" -lt "$ROUNDS" ] && { echo "[等待] 10 分鐘後再試" | tee -a "$LOG"; sleep 600; }
done
if [ -z "$got" ]; then echo "[失敗] 所有 GPU 都分不到" | tee -a "$LOG"; exit 2; fi
echo "[$got] 開到了，整批在這台跑" | tee -a "$LOG"
inst=1; [ "$got" = G4 ] && inst=2
python3 cloud/colab_h3.py --name ${SESSION:-h3mv} batch --gpu "$got" --instances "$inst" --h3-only "${SPECS[@]}" >>"$LOG" 2>&1
ok=$(for s in "${SPECS[@]}"; do [ -s "$(dirname "$s")/clip.mp4" ] && echo y; done | wc -l)
echo "[結束] $(date) 成品 $ok / ${#SPECS[@]}" | tee -a "$LOG"
