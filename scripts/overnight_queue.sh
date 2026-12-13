#!/usr/bin/env bash
# Re-create the E23 hybrid result after the 13 Dec 2026 data loss: retrain every model its evaluation reads, into *_rerun folders
# (the saved run records and tables are never overwritten), then evaluate. One model at a time on the Mac GPU. From the project root:
#   caffeinate -i bash scripts/overnight_queue.sh > reports/overnight_queue.log 2>&1
# Every runner is resumable: finished runs are skipped, so the queue can simply be restarted.
set -u
cd "$(dirname "$0")/.."
export PYTHONPATH=src
PY=.venv/bin/python
stamp() { date "+%H:%M:%S"; }
mkdir -p reports/phase1d_rerun reports/phase1e_rerun reports/hybrid_h1_rerun

echo "$(stamp) 0/5 waiting for the Phase 1D rerun (GRU, LSTM, classical) to finish"
while pgrep -f "scripts/run_phase1d_cv.py --stage" >/dev/null; do sleep 30; done
if [ ! -f reports/phase1d_rerun/runs/fold6_classical/predictions.npz ]; then
  echo "$(stamp) Phase 1D rerun incomplete: resuming it"
  $PY scripts/run_phase1d_cv.py --stage dl --out reports/phase1d_rerun >> reports/phase1d_rerun/train_dl.log 2>&1
  $PY scripts/run_phase1d_cv.py --stage classical --out reports/phase1d_rerun >> reports/phase1d_rerun/train_classical.log 2>&1
fi
echo "$(stamp) 1/5 Phase 1D evaluation on the rerun (CPU, in the background)"
$PY scripts/eval_phase1d.py --root reports/phase1d_rerun > reports/phase1d_rerun/eval.log 2>&1 &

echo "$(stamp) 2/5 Phase 1E GRU 24 h, seeds 0-2 (matched comparator of the hybrid)"
$PY scripts/run_phase1e_window.py --windows 24 --out reports/phase1e_rerun > reports/phase1e_rerun/train.log 2>&1

echo "$(stamp) 3/5 hybrid S0 main runs, seeds 0-2"
$PY scripts/run_hybrid_h1.py --stage main --seeds 0,1,2 --out reports/hybrid_h1_rerun > reports/hybrid_h1_rerun/train_main.log 2>&1

echo "$(stamp) 4/5 hybrid ablations (Transformer-only, LSTM-only), seed 0"
$PY scripts/run_hybrid_h1.py --stage ablate --out reports/hybrid_h1_rerun > reports/hybrid_h1_rerun/train_ablate.log 2>&1

echo "$(stamp) 5/5 hybrid evaluation on the reruns"
wait
H1_OUT=reports/hybrid_h1_rerun FLASHFLOOD_P1D_RUNS=reports/phase1d_rerun/runs FLASHFLOOD_P1E_RUNS=reports/phase1e_rerun/runs \
  $PY scripts/eval_hybrid_h1.py > reports/hybrid_h1_rerun/eval.log 2>&1
echo "$(stamp) queue done (exit $?)"
