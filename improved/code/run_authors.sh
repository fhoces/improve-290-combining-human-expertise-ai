#!/bin/sh
# Runs the authors' treatment-effect step (master.py) and their Figure 2 notebook on the OSF data, with
# load_clean.py in place of Stata. See README.md. Usage: sh code/run_authors.sh <package copy> <data directory>
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
PKG=$(cd "$1" && pwd)
export DIAGNOSTIC_AI_DIR=$(cd "$2" && pwd)
export LOAD_CLEAN_PY="$HERE/load_clean.py"
export PYTHONPATH="$PKG" MPLBACKEND=Agg PYTHONWARNINGS=ignore
PY=${PYTHON:-python}
cd "$DIAGNOSTIC_AI_DIR"
"$PY" "$PKG/analysis/treatment_effects/master.py"
"$PY" -m papermill --progress-bar --no-log-output -k python3 "$PKG/analysis/treatment_effects/ate_graph.ipynb" ate_graph_executed.ipynb
