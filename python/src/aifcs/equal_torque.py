"""Steady-state runs at equal DELIVERED torque.

The current references follow from the torque command, but the mean torque of a run can differ from it (the switching
penalty of FCS-MPCC leaves a steady current offset). Losses are therefore compared after the command has been corrected
until the mean torque of the steady window equals the demand.
"""
import numpy as np

from . import core, scenarios as S, runner, metrics as M

T0_MAP = 0.02            # start of the steady window of all bench maps [s]
MAX_ITER = 5
TOL_REL, TOL_ABS = 0.003, 0.05


def map_time(cfg, rpm):
    """Record length: steady window of at least 20 ms and one electrical period after T0_MAP."""
    fe = cfg["motor"]["p"] * rpm / 60.0
    return max(T0_MAP + 0.02, T0_MAP + 1.0 / fe)


def bench_run(cfg, ctrl, Ts, ov, rpm, command, seed, T, nn=None, lut=None, h=0.25e-6):
    sc = S.steady(cfg, Ts, rpm, command, T=T)
    if sc is None:
        return None
    return runner.run(ctrl, cfg, sc, nn=nn, lut=lut, seed=seed, Ts=Ts, ctrl_overrides=dict(ov, nsub=int(round(Ts / h))))


def solve_command(cfg, ctrl, Ts, ov, rpm, torque, seed, T, t0=T0_MAP, nn=None, lut=None, h=0.25e-6):
    """Torque command for which the mean torque over [t0, T] is closest to `torque` (secant-free correction, one seed)."""
    cmd, best_err, best_cmd = torque, np.inf, torque
    for _ in range(MAX_ITER):
        r = bench_run(cfg, ctrl, Ts, ov, rpm, cmd, seed, T, nn, lut, h)
        if r is None or not r["ok"]:                      # outside the envelope, or diverged
            break
        err = M.torque_ripple(r, t0, T)["T_mean"] - torque
        if abs(err) < best_err:
            best_err, best_cmd = abs(err), cmd
        if abs(err) < max(TOL_ABS, TOL_REL * torque):
            break
        cmd = max(0.1, cmd - err)
    return best_cmd
