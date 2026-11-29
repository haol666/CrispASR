#!/usr/bin/env bash
# Phase A 实验：多组 × 多句 转写，产出 results/<group>/<id>.txt + timings.csv
set -u
BIN=""; MODEL=""; CODEC=""; TESTSET=""; SCOPE="pilot"; GRP_LIST="base,ask50"; PARALLEL=1
while [[ $# -gt 0 ]]; do
  case $1 in
    --bin) BIN=$2;; --model) MODEL=$2;; --codec) CODEC=$2;; --testset) TESTSET=$2;;
    --scope) SCOPE=$2;; --groups) GRP_LIST=$2;; --parallel) PARALLEL=$2;;
  esac; shift 2
done
[ -x "$BIN" ] || { echo "bin not found: $BIN"; exit 1; }
[ -f "$MODEL" ] || { echo "model not found"; exit 1; }
ASKDIR="$TESTSET/../ask"
mkdir -p results

# 试点句单：地名/燃气/政务/电信/特产/港口 各取样 + 干扰 + 陷阱
PILOT="hot-001 hot-002 hot-003 hot-010 hot-016 hot-024 hot-026 hot-030 clean-031 clean-032 clean-033 trap-051 trap-052 trap-053"
if [ "$SCOPE" = "full" ]; then
  IDS=$(ls "$TESTSET"/*.wav | xargs -n1 basename | sed 's/\.wav$//')
else
  IDS=$PILOT
fi

run_one() {
  local grp=$1 id=$2
  local wav="$TESTSET/$id.wav"
  local out="results/$grp/$id.txt"
  mkdir -p "results/$grp"
  local t0=$(date +%s.%N)
  if [ "$grp" = "base" ]; then
    "$BIN" --backend mimo-asr -m "$MODEL" --codec-model "$CODEC" -f "$wav" > "$out" 2> "results/$grp/$id.err"
  else
    local ask
    ask=$(cat "$ASKDIR/$grp.txt")
    "$BIN" --backend mimo-asr -m "$MODEL" --codec-model "$CODEC" -f "$wav" --ask "$ask" > "$out" 2> "results/$grp/$id.err"
  fi
  local rc=$?
  local t1=$(date +%s.%N)
  local dur=$(echo "$t1 $t0" | awk '{printf "%.1f", $1-$2}')
  echo "$grp,$id,$rc,$dur" >> results/timings.csv
  echo "  [$grp] $id rc=$rc ${dur}s -> $(head -c 80 "$out" | tr '\n' ' ')"
}

IFS=',' read -ra GLIST <<< "$GRP_LIST"
echo "scope=$SCOPE groups=${GLIST[*]} parallel=$PARALLEL"
echo "group,id,rc,seconds" > results/timings.csv

for grp in "${GLIST[@]}"; do
  if [ "$grp" != "base" ] && [ ! -f "$ASKDIR/$grp.txt" ]; then
    echo "skip $grp: no ask file"; continue
  fi
  echo "=== group: $grp ==="
  if [ "$PARALLEL" -ge 2 ]; then
    for id in $IDS; do run_one "$grp" "$id" & done; wait
  else
    for id in $IDS; do run_one "$grp" "$id"; done
  fi
done
echo "DONE"; cat results/timings.csv | tail -5
