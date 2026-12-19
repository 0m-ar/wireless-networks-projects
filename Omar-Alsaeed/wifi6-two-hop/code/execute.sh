#!/usr/bin/env bash
# V13: verify, build, validate (ID 62901), evaluate (IDs 62001-62010, 62101-62105), score, analyse. Resume-safe in a fresh OUT.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
sha256sum --quiet -c SHA256SUMS
python3 checks.py
B="${NS3_BUILD:-$HOME/v9/pgo/ns-3.46.1/build}"
OUT="${V13_OUT:-$HOME/v13/study01}"
WORKERS="${V13_WORKERS:-12}"
V12CODE="${V12_CODE:-/mnt/c/Users/omary/Downloads/V8_1_execution/V12/pkg/code}"
V12RAW="${V12_RAW:-$HOME/v12/study01/full/raw}"
mkdir -p "$OUT";OUT="$(realpath "$OUT")"
exec 9>"$OUT/job.lock"
flock -n 9 || { echo "A run holds the output lock"; exit 1; }
export LD_LIBRARY_PATH="$B/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
python3 - "$B" <<'PY'
import json,sys,hashlib,pathlib
d=pathlib.Path(sys.argv[1]);j=json.load(open('expected.json'))
for k,h in j['libraries'].items():
    p=d/'lib'/k
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise SystemExit('Wrong or missing library: '+str(p))
print('13 optimized ns-3 libraries verified')
PY
g++ -std=c++20 -O2 test.cc -o "$OUT/test13"
"$OUT/test13"
libs=();for m in wifi internet traffic-control propagation mobility network core stats spectrum antenna energy bridge buildings;do libs+=("-lns3.46.1-$m-optimized");done
g++ -std=c++23 -O3 -DNDEBUG -I"$B/include" v12-backhaul.cc -L"$B/lib" "-Wl,-rpath,$B/lib" "${libs[@]}" -o "$OUT/v13.tmp"
if [[ -e "$OUT/v13sim" ]];then cmp "$OUT/v13sim" "$OUT/v13.tmp"||{ echo 'Build changed';exit 1;};else mv "$OUT/v13.tmp" "$OUT/v13sim";fi
python3 - "$OUT/v13sim" <<'PY'
import sys,json,hashlib
h=hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest();w=json.load(open('expected.json'))['v12_binary_sha256']
print('V13 binary',h,'V12 binary',w,'IDENTICAL' if h==w else 'DIFFERENT (sources are hash-identical; compiler or libraries differ)')
PY
if [[ -d "$V12RAW" && -f "$V12CODE/plan.py" ]];then mkdir -p "$OUT/equiv";python3 v12_equiv.py "$OUT/v13sim" "$V12CODE" "$V12RAW" "$OUT/equiv" | tee "$OUT/v12_equivalence.log";else echo 'V12 archive not available: equivalence reproduction skipped'|tee "$OUT/v12_equivalence.log";fi
for mode in check full;do
  python3 run.py "$OUT/v13sim" "$OUT/$mode" "$mode" "$WORKERS"
  python3 score.py "$OUT/$mode" | tee "$OUT/$mode/results.log"
  python3 analysis.py "$OUT/$mode"
  if [[ "$mode" == check ]];then python3 gate.py "$OUT/check";fi
done
sha256sum --quiet -c SHA256SUMS
python3 checks.py > "$OUT/final_checks.log"
echo PIPELINE_COMPLETE
