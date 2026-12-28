"""Checks that go beyond the main study: comparison of the iron-loss model with the MotorXP FEA value, weight-ratio sweep,
and the sensitivity of the ripple-constrained WLTC result to the motor parameters, the time step and the map grid.

    python3 scripts/additional_checks.py      (after reproduce.py; writes results/tables/check_*.csv)
"""
import copy
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
sys.path.insert(0, HERE)
from aifcs import core, ironloss as IL, metrics as M, params, runner, scenarios as S, vsf  # noqa: E402
from vsf_baselines import LIMITS  # noqa: E402

CFG = params.load_config()
TAB = os.path.join(params.ROOT, "results", "tables")
RPM = [200.0, 500.0, 1000.0, 2000.0, 3000.0, 4500.0, 6000.0, 7500.0, 9500.0]
TRQ = [5.0, 15.0, 30.0, 60.0, 100.0, 150.0, 200.0, 300.0, 430.0]
METHODS = {"PI-DPWM-I": ["PI-DPWM-I"], "FCS (Ts, lam_sw)": vsf.METHODS["FCS (Ts, lam_sw) sched"],
           "FCS (Ts, lam_sw, rho)": vsf.METHODS["FCS (Ts, lam_sw, rho) sched"]}
FAMS = {f for v in METHODS.values() for f in v}


def iron_vs_motorxp():
    """Fundamental iron loss of the Bertotti model at the MotorXP Fig. 10 point (sinusoidal current, FEA: 455.444 W)."""
    ip, m = IL.IronParams.from_cfg(CFG), CFG["motor"]
    fe = 213.75
    rows = []
    for name, psi in [("dq model", np.hypot(m["Ld"] * -1083.39 + m["psi_f"], m["Lq"] * 801.67)),
                      ("from MotorXP voltages", np.hypot(-4.3513 - m["Rs"] * 801.67, -133.674 + m["Rs"] * 1083.39) / (2 * np.pi * fe))]:
        P = {"hysteresis": 0.0, "eddy+excess": 0.0}
        for K, mass in ((ip.K_t, ip.m_t), (ip.K_y, ip.m_y)):
            B = K * psi
            P["hysteresis"] += ip.build_factor * mass * ip.k_h * fe * B ** 2
            P["eddy+excess"] += ip.build_factor * mass * (ip.k_c * (fe * B) ** 2 + ip.k_e * (fe * B) ** 1.5)
        rows.append(dict(flux=name, psi_mWb=1e3 * psi, **P, total=sum(P.values()), FEA_hysteresis=317.995, FEA_eddy=137.449,
                         FEA_total=455.444, ratio=sum(P.values()) / 455.444))
    pd.DataFrame(rows).round(3).to_csv(os.path.join(TAB, "check_iron_vs_motorxp.csv"), index=False)


def rho_sweep():
    """S4 point: per-axis ripple, torque ripple, THD and tracking against the weight ratio (Ts = 50 us, 5 seeds)."""
    rows = []
    for rpm, tq in [(1500.0, 200.0), (1500.0, 100.0), (3000.0, 50.0)]:
        sc = S.steady(CFG, 50e-6, rpm, tq, T=0.06)
        for rho in (0.01, 0.02, 0.04, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0):
            for sd in range(5):
                r = runner.run(core.FCS, CFG, sc, seed=sd, ctrl_overrides={"lam_d": rho ** 0.5, "lam_q": rho ** -0.5})
                f = r["fine"][r["fine"][:, core.FT] >= 0.02]
                rows.append(dict(rpm=rpm, torque=tq, rho=rho, seed=sd, **M.torque_ripple(r, 0.02, 0.06), THD_i=M.thd(r, 0.02, 0.06),
                                 f_sw_Hz=M.fsw(r, 0.02), id_std=f[:, core.FID].std(), iq_std=f[:, core.FIQ].std()))
    pd.DataFrame(rows).groupby(["rpm", "torque", "rho"], sort=False).mean().drop(columns="seed").round(4).to_csv(
        os.path.join(TAB, "check_rho_sweep.csv"))


def wltc_rows(tag, cfg, rpm, trq, h=vsf.H_BASE):
    settings = [s for s in vsf.settings_list() if s["family"] in FAMS]
    maps = vsf.average_maps(vsf.build_maps(cfg, rpm, trq, [0, 1, 2], settings, h=h))
    ids = [(s["family"], s["label"]) for s in settings]
    ev = vsf.WltcEval(cfg, rpm, trq)
    rows = []
    for kfe in (1.0, 0.0):
        ser = vsf.setting_series(ev, maps, ids, k_fe=kfe)
        for lk in ("abs3", "abs1", "rel5"):
            out = {n: vsf.eval_pointwise(ev, ser, [k for k, (f, _) in enumerate(ids) if f in fams], LIMITS[lk][1])[0]
                   for n, fams in METHODS.items()}
            ref = out["PI-DPWM-I"]["loss_Wh_per_km"]
            for n, o in out.items():
                rows.append(dict(case=tag, iron=bool(kfe), limit=lk, method=n, loss_Wh_per_km=o["loss_Wh_per_km"],
                                 vs_DPWMI_pct=100 * (o["loss_Wh_per_km"] / ref - 1), infeasible_time_frac=o["infeasible_time_frac"]))
    print(tag, [round(r["vs_DPWMI_pct"], 2) for r in rows if r["method"] != "PI-DPWM-I"], flush=True)
    return rows


def scaled(k_L):
    c = copy.deepcopy(CFG)
    c["motor"]["Ld"] *= k_L
    c["motor"]["Lq"] *= k_L
    return c


def light_load():
    """No-load magnet flux with the load inductances: a crude bound for the unsaturated machine."""
    c = copy.deepcopy(CFG)
    c["motor"]["psi_f"] = c["motor"]["psi_noload"]
    return c


def main():
    iron_vs_motorxp()
    rho_sweep()
    old = json.load(open(os.path.join(params.ROOT, "configs", "table1_1000A.json")))
    mid = lambda g: sorted(g + [0.5 * (a + b) for a, b in zip(g, g[1:])])
    rows = []
    for tag, *a in [("nominal", CFG, RPM, TRQ), ("L x1.5", scaled(1.5), RPM, TRQ), ("L x2", scaled(2.0), RPM, TRQ),
                    ("no-load magnet flux", light_load(), RPM, TRQ), ("former parameter set (1000 A)", old, RPM, TRQ),
                    ("half time step", CFG, RPM, TRQ, 0.125e-6), ("17 x 17 grid", CFG, mid(RPM), mid(TRQ))]:
        rows += wltc_rows(tag, *a)
        pd.DataFrame(rows).round(4).to_csv(os.path.join(TAB, "check_wltc_sensitivity.csv"), index=False)


if __name__ == "__main__":
    main()
