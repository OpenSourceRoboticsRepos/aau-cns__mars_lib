#!/bin/bash
# Headless MaRS demo: unit tests, end-to-end tests, THL example scored against ground truth.
set -u
B=/mars_lib/build
THL_DATA=/mars_lib/source/examples/mars_thl/sim_data/thl
OUT=${DEMO_OUT:-/out}
mkdir -p "$OUT"
ok=1

echo "[demo] ==== 1/3 mars-test (unit tests) ===="
"$B/mars-test" --gtest_brief=1 2>&1 | tail -n 40 | tee /tmp/unit.log
rc_unit=${PIPESTATUS[0]}
unit_line=$(grep -E "^\[  (PASSED|FAILED)" /tmp/unit.log | head -2 | tr '\n' ' ')
echo "[demo] mars-test exit=$rc_unit $unit_line"
[ "$rc_unit" -eq 0 ] || ok=0

echo "[demo] ==== 2/3 mars-e2e-test (end-to-end, synthetic data) ===="
"$B/mars-e2e-test" > /tmp/e2e.log 2>&1
rc_e2e=$?
grep -E "^\[ *(RUN|OK|FAILED|PASSED) *\]|p_wi error|v_wi error|q_wi error|^\[=+\]" /tmp/e2e.log
echo "[demo] mars-e2e-test exit=$rc_e2e"
[ "$rc_e2e" -eq 0 ] || ok=0

echo "[demo] ==== 3/3 mars_thl (IMU + pose sensor fusion on bundled THL simulation) ===="
rm -f /tmp/mars_core_state.csv /tmp/mars_pose_state.csv /tmp/mars_pose_meas.csv
t0=$(date +%s.%N)
"$B/mars_thl" > /tmp/thl.log 2>&1
rc_thl=$?
t1=$(date +%s.%N)
grep -vE "^Info:|^\s" /tmp/thl.log | tail -n 25
echo "[demo] note: the p/v/q_wi 'error' lines above use final GT constants hard-coded in mars_thl_example.cpp that do not belong to the bundled traj.csv (stale); the scoring below uses traj.csv"
echo "[demo] mars_thl exit=$rc_thl wall=$(python3 -c "print(f'{$t1-$t0:.1f}')") s"
[ "$rc_thl" -eq 0 ] || ok=0
cp /tmp/mars_*.csv "$OUT"/ 2>/dev/null || true
python3 -I /demo/eval_thl.py "$THL_DATA/traj.csv" /tmp/mars_core_state.csv /tmp/mars_pose_state.csv \
  --pos-rmse-max "${DEMO_POS_RMSE_MAX:-0.1}" || ok=0

echo "[demo] ---- summary ----"
echo "[demo] unit tests: $unit_line(exit $rc_unit); e2e tests exit $rc_e2e; thl exit $rc_thl"
if [ "$ok" -eq 1 ]; then echo "[demo] RESULT: PASS"; exit 0; else echo "[demo] RESULT: FAIL"; exit 1; fi
