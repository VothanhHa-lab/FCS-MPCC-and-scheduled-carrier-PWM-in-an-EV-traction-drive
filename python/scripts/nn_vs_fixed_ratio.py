"""Is the NN-weighted controller different from a fixed weight ratio? Monte Carlo samples of reproduce.py, paired.

    python3 scripts/nn_vs_fixed_ratio.py     (after reproduce.py; writes results/tables/check_nn_vs_fixed_ratio*.csv)
"""
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from aifcs import core, metrics as M, params, runner, scenarios as S, training  # noqa: E402

CFG = params.load_config()
TAB = os.path.join(params.ROOT, "results", "tables")
NN = training.load_nn(os.path.join(params.ROOT, "results", "training_Ts50us", "paper_nn.npz"))
SC = S.grade_step(CFG, CFG["control"]["Ts"], T=0.3)
RHOS = (0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.1, 0.2)


def samples():
    rng = np.random.default_rng(12345)      # same draws as reproduce.py section 3
    return [dict(Rs=rng.uniform(1.0, 1.5), Ld=rng.uniform(0.8, 1.2), Lq=rng.uniform(0.8, 1.2), psi=rng.uniform(0.9, 1.0),
                 J=rng.uniform(1.0, 1.3), Vdc=rng.uniform(0.85, 1.0)) for _ in range(40)]


def job(a):
    i, mm, name, rho = a
    ov = {} if rho is None else {"lam_d": rho ** 0.5, "lam_q": rho ** -0.5}
    r = runner.run(core.FCS_NN if rho is None else core.FCS, CFG, SC, nn=NN if rho is None else None, mismatch=mm,
                   seed=100 + i, ctrl_overrides=ov)
    lg = r["log"][int(0.05 / r["Ts"]):]
    ratio = lg[:, core.LLD] / lg[:, core.LLQ]
    return dict(sample=i, controller=name, **M.tracking(r, 0.05, 0.3), T_rms=M.torque_ripple(r, 0.2, 0.3)["T_rms"], f_sw_Hz=M.fsw(r, 0.05),
                rho_gmean=float(np.exp(np.log(ratio).mean())), rho_p5=float(np.percentile(ratio, 5)), rho_p95=float(np.percentile(ratio, 95)))


def main():
    mm = samples()
    with Pool() as pool:
        nn = pd.DataFrame(pool.map(job, [(i, m, "NN", None) for i, m in enumerate(mm)]))
        rbar = float(np.exp(np.log(nn.rho_gmean).mean()))
        jobs = [(i, m, f"rho={x:.4g}", x) for x in RHOS + (rbar,) for i, m in enumerate(mm)]
        fx = pd.DataFrame(pool.map(job, jobs))
    fx.loc[fx.controller == f"rho={rbar:.4g}", "controller"] = "rho = NN mean"
    d = pd.concat([nn, fx])
    d.to_csv(os.path.join(TAB, "check_nn_vs_fixed_ratio_all.csv"), index=False)
    rows = []
    a = nn.set_index("sample")
    for name, g in d.groupby("controller", sort=False):
        g = g.set_index("sample")
        row = dict(controller=name, rho=g.rho_gmean.mean(), rho_p5=g.rho_p5.mean(), rho_p95=g.rho_p95.mean(), f_sw_Hz=g.f_sw_Hz.mean())
        for c in ("RMSE_iq", "RMSE_id", "T_rms"):
            row[c], row[c + "_std"] = g[c].mean(), g[c].std(ddof=1)
            if name != "NN":
                diff = a[c] - g[c]
                row[c + "_NN_minus_fixed"], row[c + "_NN_better_of_40"] = diff.mean(), int((diff < 0).sum())
                row[c + "_wilcoxon_p"] = wilcoxon(diff, method="exact").pvalue
        rows.append(row)
    pd.DataFrame(rows).to_csv(os.path.join(TAB, "check_nn_vs_fixed_ratio.csv"), index=False)


if __name__ == "__main__":
    main()
