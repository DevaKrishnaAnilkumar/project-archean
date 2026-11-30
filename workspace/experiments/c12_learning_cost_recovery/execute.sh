#!/usr/bin/env bash
set -euo pipefail
# Release is a human governance decision; the env var is an additional guard.
test "${C12_R_EVALUATION_RELEASE:-}" = APPROVED || { echo 'Evaluation withheld'; exit 2; }
cd "$(dirname "$0")"
study="$1"; output="$2"; binary="$3"
test "$study" = A || test "$study" = B
test ! -e "$output"
test -x "$binary"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -c 'import shutil,sys; assert shutil.disk_usage(sys.argv[1]).free >= 12*1024**3' "$(dirname "$output")"
ulimit -v 2097152
timeout 900 bash -e -c 'python run.py "$1" evaluation "$2" "$3" --release; python analysis.py "$2/audit" "$2/analysis" "$1"' _ "$study" "$output" "$binary"
