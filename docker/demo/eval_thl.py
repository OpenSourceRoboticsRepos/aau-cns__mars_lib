"""Score the MaRS THL example output against the bundled ground-truth trajectory."""
import argparse
import sys
import numpy as np

p = argparse.ArgumentParser()
p.add_argument("traj")
p.add_argument("core")
p.add_argument("pose_cal")
p.add_argument("--pos-rmse-max", type=float, default=0.1)
p.add_argument("--skip", type=float, default=10.0, help="seconds of convergence excluded")
a = p.parse_args()

gt = np.loadtxt(a.traj, delimiter=",", skiprows=1)
est = np.loadtxt(a.core, delimiter=",")
# columns (both): t, w(3), a(3), p(3), v(3), q_wxyz(4), ...
ti = np.rint(gt[:, 0] * 1e4).astype(np.int64)
idx = {t: i for i, t in enumerate(ti)}
pairs = [(i, idx[t]) for i, t in enumerate(np.rint(est[:, 0] * 1e4).astype(np.int64)) if t in idx]
ei = np.array([x[0] for x in pairs]); gi = np.array([x[1] for x in pairs])
E, G = est[ei], gt[gi]
print(f"[eval] {len(est)} estimated core states, {len(gt)} GT samples, {len(pairs)} matched")
print(f"[eval] duration {G[-1,0]-G[0,0]:.1f} s, GT path length {np.sum(np.linalg.norm(np.diff(gt[:,7:10],axis=0),axis=1)):.1f} m")


def qerr_deg(qe, qg):
    d = np.abs(np.sum(qe * qg, axis=1)).clip(0, 1)
    return np.degrees(2 * np.arccos(d))


m = E[:, 0] >= E[0, 0] + a.skip
dp = np.linalg.norm(E[:, 7:10] - G[:, 7:10], axis=1)
dv = np.linalg.norm(E[:, 10:13] - G[:, 10:13], axis=1)
dq = qerr_deg(E[:, 13:17], G[:, 13:17])
print(f"[eval] initial position error {dp[0]:.3f} m (filter initialised at p=(0,0,5))")
print(f"[eval] after {a.skip:.0f} s: position RMSE {np.sqrt(np.mean(dp[m]**2)):.4f} m, max {dp[m].max():.4f} m")
print(f"[eval] after {a.skip:.0f} s: velocity RMSE {np.sqrt(np.mean(dv[m]**2)):.4f} m/s")
print(f"[eval] after {a.skip:.0f} s: attitude RMSE {np.sqrt(np.mean(dq[m]**2)):.3f} deg, max {dq[m].max():.3f} deg")
print(f"[eval] final errors: p {dp[-1]:.4f} m, v {dv[-1]:.4f} m/s, q {dq[-1]:.3f} deg")
cal = np.loadtxt(a.pose_cal, delimiter=",")
print(f"[eval] final pose-sensor calibration (true p_ip=0, q_ip=I): p_ip {np.array2string(cal[-1,1:4], precision=4)} q_ip(wxyz) {np.array2string(cal[-1,4:8], precision=4)}")
rmse = np.sqrt(np.mean(dp[m] ** 2))
ok = rmse < a.pos_rmse_max and len(pairs) > 0.9 * len(est)
print(f"[eval] THL position RMSE {rmse:.4f} m {'<' if ok else '>='} {a.pos_rmse_max} m -> {'OK' if ok else 'FAIL'}")
sys.exit(0 if ok else 1)
