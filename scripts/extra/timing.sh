#!/bin/bash
# Timing runs for one dataset: Tables 3 and 4, the accuracy-time curves, and the window sweep.
# One benchmark thread at a time. Reserve all cores that share its L3 cache.
set -euo pipefail
cd "$(dirname "${SLURM_SUBMIT_DIR:-$PWD}/x")"
ds=$1
lscpu | grep -E "Model name"; echo "cpus: $(taskset -cp $$)"; date
python3 scripts/run.py "$ds"; date
python3 scripts/accuracy_time/experiment.py --case out --datasets "$ds" --tag "$ds"; date
if [ "$ds" != text ]; then python3 scripts/extra/window_sweep.py run "$ds"; date; fi
