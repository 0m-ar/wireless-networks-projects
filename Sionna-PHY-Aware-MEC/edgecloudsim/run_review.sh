#!/bin/sh
# Review ablations (Nov 2026). Run from the EdgeCloudSim root after compiling into ./bin
# and copying sionna/*.csv (including *_nopathfix.csv) to scripts/tutorial3/sionna/.
#   cvr : -Dsionna.cloudViaRadio=true      cloud path also needs the small-cell link
#   fix : -Dsionna.tableSuffix=_nopathfix  3GPP UMi fallback for "no ray-traced path" samples
# Logs: runs/log_<tag>_<scenario>_<policy>_<iteration>.txt, parsed by sionna/parse_results.py
mkdir -p runs
cat jobs_review.txt | xargs -P 2 -L 1 sh -c '
  case "$7" in
    cvr) EXTRA="-Dsionna.cloudViaRadio=true" ;;
    fix) EXTRA="-Dsionna.tableSuffix=_nopathfix" ;;
    *)   EXTRA="" ;;
  esac
  export EXTRA; sh ./run_job.sh "$1" "$2" "$3" "$4" "$5" "$6" "$7"' sh
