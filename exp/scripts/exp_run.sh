#!/usr/bin/env bash
# Phase A 实验 v3：从 groups.tsv 读组配置（组名|ask名或-|额外参数），支持空输出重试
set -u
BIN=""; MODEL=""; CODEC=""; TESTSET=""; SCOPE="pilot"; GRPFILE="exp/groups.tsv"; PARALLEL=1; RETRY=1
while [[ $# -gt 0 ]]; do
  case $1 in
    --bin) BIN=$2;; --model) MODEL=$2;; --codec) CODEC=$2;; --testset) TESTSET=$2;;
    --scope) SCOPE=$2;; --groups-file) GRPFILE=$2;; --parallel) PARALLEL=$2;; --retry) RETRY=$2;;
  esac; shift 2
done
[ -x "$BIN" ] || { echo "bin not found: $BIN"; exit 1; }
[ -f "$MODEL" ] || { echo "model not found"; exit 1; }
[ -f "$GRPFILE" ] || { echo "groups file not found: $GRPFILE"; exit 1; }
ASKDIR="$(dirname "$TESTSET")/ask"
mkdir -p results

PILOT="hot-001 hot-002 hot-003 hot-010 hot-016 hot-024 hot-026 hot-030 clean-031 clean-032 clean-033 trap-051 trap-052 trap-053"
if [ "$SCOPE" = "full" ]; then
  IDS=$(ls "$TESTSET"/*.wav | xargs -n1 basename | sed 's/\.wav$//')
else
  IDS=$PILOT
fi

run_one() {
  local grp=$1 ask=$2 extra=$3 id=$4 retried=0
  local wav="$TESTSET/$id.wav" out="results/$grp/$id.txt"
  mkdir -p "results/$grp"
  local args=(--backend mimo-asr -m "$MODEL" --codec-model "$CODEC" -f "$wav")
  if [ "$ask" != "-" ] && [ -f "$ASKDIR/$ask.txt" ]; then
    args+=(--ask "$(cat "$ASKDIR/$ask.txt")")
  fi
  [ -n "$extra" ] && args+=($extra)
  local t0=$(date +%s.%N)
  "$BIN" "${args[@]}" > "$out" 2> "results/$grp/$id.err"
  local rc=$?
  if [ "$RETRY" = "1" ] && [ "$rc" = "0" ] && [ ! -s "$out" ]; then
    retried=1
    local rargs=(--backend mimo-asr -m "$MODEL" --codec-model "$CODEC" -f "$wav" -tp 0)
    if [ "$ask" != "-" ] && [ -f "$ASKDIR/$ask.txt" ]; then
      rargs+=(--ask "$(cat "$ASKDIR/$ask.txt")")
    fi
    "$BIN" "${rargs[@]}" > "$out" 2> "results/$grp/$id.retry.err"
    rc=$?
  fi
  local t1=$(date +%s.%N)
  local dur=$(echo "$t1 $t0" | awk '{printf "%.1f", $1-$2}')
  echo "$grp,$id,$rc,$dur,$retried" >> results/timings.csv
  echo "  [$grp] $id rc=$rc ${dur}s retry=$retried -> $(head -c 60 "$out" | tr '\n' ' ')"
}

echo "scope=$SCOPE parallel=$PARALLEL retry=$RETRY"
echo "group,id,rc,seconds,retried" > results/timings.csv

while IFS='|' read -r grp ask extra; do
  [ -z "${grp:-}" ] && continue
  case $grp in \#*) continue;; esac
  echo "=== group: $grp (ask=$ask extra=$extra) ==="
  if [ "$PARALLEL" -ge 2 ]; then
    for id in $IDS; do run_one "$grp" "$ask" "$extra" "$id" & done; wait
  else
    for id in $IDS; do run_one "$grp" "$ask" "$extra" "$id"; done
  fi
done < "$GRPFILE"
echo "DONE"
