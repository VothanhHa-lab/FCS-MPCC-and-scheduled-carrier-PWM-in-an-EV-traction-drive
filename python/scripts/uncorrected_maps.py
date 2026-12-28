"""Effect of the delivered torque: the ripple-constrained comparison with equal torque COMMAND (no correction).

    python3 scripts/uncorrected_maps.py     (after reproduce.py; writes results/tables/check_equal_command.csv)
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import additional_checks as ac  # noqa: E402
from aifcs import vsf  # noqa: E402
from vsf_baselines import LIMITS  # noqa: E402

FAM = {"PI-DPWM-I": ac.METHODS["PI-DPWM-I"], "FCS (Ts, lam_sw)": ac.METHODS["FCS (Ts, lam_sw)"]}


def torque_weighted_deficit(ev, k, tm):
    """Cycle sum of delivered minus demanded torque magnitude, relative to the demand [%]."""
    m, n = ev.moving, np.arange(k.size)
    return 100 * float((tm[k, n][m] - ev.tq[m]).sum() / ev.tq[m].sum())


def main():
    settings = [s for s in vsf.settings_list() if s["family"] in sum(FAM.values(), [])]
    ids = [(s["family"], s["label"]) for s in settings]
    ev = vsf.WltcEval(ac.CFG, ac.RPM, ac.TRQ)
    rows = []
    for tag, corr in (("equal command", False), ("equal torque", True)):
        maps = vsf.average_maps(vsf.build_maps(ac.CFG, ac.RPM, ac.TRQ, [0, 1, 2], settings, correct=corr))
        tm = np.array([ev.series(vsf.to_grid(maps[(maps.family == f) & (maps.label == l)], "T_mean", ev.rg, ev.tg)) for f, l in ids])
        for kfe in (1.0, 0.0):
            ser = vsf.setting_series(ev, maps, ids, k_fe=kfe)
            for lk in ("abs3", "abs1", "rel5"):
                out = {n: vsf.eval_pointwise(ev, ser, [i for i, (f, _) in enumerate(ids) if f in fams], LIMITS[lk][1]) for n, fams in FAM.items()}
                ref = out["PI-DPWM-I"][0]["loss_Wh_per_km"]
                for n, (o, k) in out.items():
                    rows.append(dict(case=tag, iron=bool(kfe), limit=lk, method=n, loss_Wh_per_km=o["loss_Wh_per_km"],
                                     vs_DPWMI_pct=100 * (o["loss_Wh_per_km"] / ref - 1), torque_error_pct=torque_weighted_deficit(ev, k, tm)))
    pd.DataFrame(rows).round(3).to_csv(os.path.join(ac.TAB, "check_equal_command.csv"), index=False)


if __name__ == "__main__":
    main()
