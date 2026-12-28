"""LaTeX tables of the manuscript and of the Supplementary Material, generated from results/ and configs/.

    python3 scripts/paper_tables.py <output_dir>
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from aifcs import params  # noqa: E402

OUT = sys.argv[1]
RES = os.path.join(params.ROOT, "results")
TAB = os.path.join(RES, "tables")
CFG = params.load_config()
REP = json.load(open(os.path.join(RES, "training_Ts50us", "paper_nn_report.json")))
BP = REP["best_fixed_pair"]
rd = lambda n, **k: pd.read_csv(os.path.join(TAB, n + ".csv"), **k)
NAMES = {"PI-SVPWM": "PI-SVPWM", "Deadbeat-SVPWM": "Deadbeat-SVPWM", "FCS-MPCC (1,1)": r"FCS-MPCC, $(1,1)$",
         "FCS-MPCC best fixed": rf"FCS-MPCC, best fixed $({BP[0]:g},{BP[1]:g})$", "AI-FCS-MPCC (paper)": "FCS-MPCC, NN weights"}
METH = {"PI-SVPWM": "PI-SVPWM", "PI-DPWM1": "PI-DPWM1", "PI-DPWM-I": "PI-DPWM-I", "FCS-MPCC (Ts = 10 us)": r"FCS-MPCC $(\lambda_{sw})$",
        "FCS-MPCC (Ts, lam_sw)": r"FCS-MPCC $(T_s,\lambda_{sw})$", "FCS-MPCC (Ts, lam_sw, rho)": r"FCS-MPCC $(T_s,\lambda_{sw},\rho)$"}
LIM = {"abs3": r"\Trms $\le$ 12.9\,N\,m (3\,\% of peak torque)", "abs1": r"\Trms $\le$ 4.3\,N\,m (1\,\% of peak torque)",
       "rel5": r"\Trms $\le$ max(5\,\% of $T^*$, 3\,N\,m)"}
FIX = {"PI-SVPWM 10 kHz": "PI-SVPWM, 10 kHz", "PI-SVPWM 3.6 kHz": "PI-SVPWM, 3.6 kHz", "PI-DPWM-I 3.6 kHz": "PI-DPWM-I, 3.6 kHz carrier",
       "FCS-MPCC lam_sw=0": r"FCS-MPCC, $\lambda_{sw}=0$", "FCS-MPCC best fixed lam_sw": r"FCS-MPCC, fixed $\lambda_{sw}$",
       "FCS-MPCC + LUT lam_sw": r"FCS-MPCC, LUT $\lambda_{sw}$", "FCS-MPCC + NN lam_sw": r"FCS-MPCC, NN $\lambda_{sw}$"}


def num(x, n=2, sign=False):
    if x is None or not np.isfinite(x):
        return "--"
    s = f"{x:+.{n}f}" if sign else f"{x:.{n}f}"
    if float(s) == 0:
        s = f"{0:.{n}f}"
    return s.replace("-", "$-$").replace("+", "$+$")


def pm(m, s, n):
    return f"{num(m, n)} $\\pm$ {num(s, n)}"


def write(name, spec, head, rows, size=r"\small"):
    """rows: list of lists of cells, or a string (full-width group header)."""
    ncol = len(head[-1])
    out = [size, rf"\begin{{tabular}}{{@{{}}{spec}@{{}}}}", r"\toprule"]
    for h in head:
        out.append(h if isinstance(h, str) else " & ".join(h) + r" \\")
    out.append(r"\midrule")
    for i, r in enumerate(rows):
        if isinstance(r, str):
            if i:
                out.append(r"\addlinespace")
            out.append(rf"\multicolumn{{{ncol}}}{{@{{}}l}}{{\textit{{{r}}}}} \\")
        else:
            out.append(" & ".join(r) + r" \\")
    out += [r"\bottomrule", r"\end{tabular}"]
    with open(os.path.join(OUT, name + ".tex"), "w") as f:
        f.write("\n".join(out) + "\n")


def stats(csv, by, cols):
    g = rd(csv).groupby(by, sort=False)[cols]
    return g.mean(), g.std(ddof=1)


def params_table():
    m, i, v, c = (CFG[k] for k in ("motor", "inverter", "vehicle", "control"))
    R = [("$R_s$", r"Phase resistance (20\,$^\circ$C)", num(1e3 * m["Rs"], 2), r"m$\Omega$", "MXP"), ("$p$", "Pole pairs", "3", "--", "MXP"),
         (r"$\psi_f$", "PM flux linkage under peak load", num(1e3 * m["psi_f"], 1), "mWb", "DER"),
         (r"$\psi_{f0}$", "PM flux linkage at no load (iron model only)", num(1e3 * m["psi_noload"], 1), "mWb", "DER"),
         ("$L_d$", "$d$-axis inductance (saturated)", num(1e6 * m["Ld"], 1), r"\textmu H", "DER"),
         ("$L_q$", "$q$-axis inductance (saturated)", num(1e6 * m["Lq"], 1), r"\textmu H", "DER"),
         (r"$I_{\max}$", r"Peak phase current (953\,A rms)", num(m["Imax"], 0), "A", "MXP"),
         (r"$T_\mathrm{peak}$", "Torque limit", num(m["T_peak"], 0), r"N\,m", "MXP"), (r"$P_\mathrm{peak}$", "Power limit", num(m["P_peak"] / 1e3, 0), "kW", "EVS"),
         ("$J_r$", "Rotor inertia (solid-rotor estimate)", num(m["J_rotor"], 4), r"kg\,m$^2$", "DER"), ("$B$", "Viscous friction", num(1e3 * m["B"], 1), r"mN\,m\,s", "ASM"),
         (r"$V_{dc}$", "DC-link voltage", num(i["Vdc"], 0), "V", "EVS"), ("$t_d$", "Dead time", num(1e6 * i["dead_time"], 2), r"\textmu s", "ASM"),
         (r"$E_{sw,\mathrm{ref}}$", r"Energy per commutation at $V_\mathrm{ref}$, $I_\mathrm{ref}$", num(1e3 * i["Esw_ref"], 0), "mJ", "ASM"),
         (r"$V_\mathrm{ref}$", "Reference voltage", num(i["Vref"], 0), "V", "ASM"), (r"$I_\mathrm{ref}$", "Reference current", num(i["Iref"], 0), "A", "ASM"),
         (r"$r_\mathrm{on}$", "On-resistance per leg", num(1e3 * i["r_on"], 1), r"m$\Omega$", "ASM"),
         ("$m$", "Vehicle curb mass", num(v["m"], 0), "kg", "EVS"), ("$C_d$", "Drag coefficient", num(v["Cd"], 2), "--", "EVS"), ("$G$", "Gear ratio", num(v["G"], 0), "--", "EVS"),
         ("$R_w$", "Wheel radius", num(v["Rw"], 3), "m", "ASM"), ("$A$", "Frontal area", num(v["A"], 2), r"m$^2$", "ASM"), ("$C_r$", "Rolling-resistance coefficient", num(v["Cr"], 3), "--", "ASM"),
         (r"$\sigma_i$", r"Current-sensor noise (1\,$\sigma$)", num(c["sigma_i"], 1), "A", "ASM"), (r"$\sigma_\omega$", r"Speed noise (1\,$\sigma$)", num(c["sigma_w"], 1), "rpm", "ASM")]
    write("params", "llrll", [["Symbol", "Quantity", "Value", "Unit", "Source"]], [list(r) for r in R])


def s4():
    m, s = stats("S4_ripple_all_seeds", "controller", ["T_mean", "T_pp", "T_rms", "id_std", "iq_std", "THD_i", "f_sw_Hz", "P_sw_W"])
    rows = [[NAMES[c], num(m.T_mean[c], 1), pm(m.T_pp[c], s.T_pp[c], 1), pm(m.T_rms[c], s.T_rms[c], 2), num(m.id_std[c], 1), num(m.iq_std[c], 1),
             pm(100 * m.THD_i[c], 100 * s.THD_i[c], 2), pm(m.f_sw_Hz[c] / 1e3, s.f_sw_Hz[c] / 1e3, 2), num(m.P_sw_W[c], 0)] for c in m.index]
    write("s4", "lrrrrrrrr", [["Controller", r"$\bar T_e$", r"$T_{pp}$", r"\Trms", r"$\sigma(i_d)$", r"$\sigma(i_q)$", "THD$_i$", r"$f_{sw}$", r"$P_{sw}$"],
                              ["", r"(N\,m)", r"(N\,m)", r"(N\,m)", "(A)", "(A)", r"(\%)", "(kHz)", "(W)"]], rows, r"\footnotesize")


def monte_carlo():
    d = rd("MonteCarlo_all_samples")
    e = rd("check_nn_vs_fixed_ratio_all")
    e = e[e.controller == "rho = NN mean"]
    base = d[d.controller == "FCS-MPCC (1,1)"].set_index("sample").RMSE_iq
    rows = []
    for c in list(NAMES) + ["eq"]:
        g = (e if c == "eq" else d[d.controller == c]).set_index("sample")
        name = rf"FCS-MPCC, fixed $\rho={g.rho_gmean.mean():.3f}$" if c == "eq" else NAMES[c]
        rows.append([name, pm(g.RMSE_iq.mean(), g.RMSE_iq.std(ddof=1), 2), num(np.percentile(g.RMSE_iq, 95), 2), pm(g.RMSE_id.mean(), g.RMSE_id.std(ddof=1), 2),
                     pm(g.T_rms.mean(), g.T_rms.std(ddof=1), 2), "--" if c == "FCS-MPCC (1,1)" else str(int((g.RMSE_iq < base).sum()))])
    write("montecarlo", "lrrrrr", [["Controller", "RMSE of $i_q$", "95th pct", "RMSE of $i_d$", r"\Trms", r"Lower $i_q$ RMSE"],
                                   ["", "(A)", "(A)", "(A)", r"(N\,m)", r"than $(1,1)$ (of 40)"]], rows, r"\footnotesize")


RH = [("FCS-MPCC (1,1)", "1"), ("FCS-MPCC rho=0.1", "0.1"), ("FCS-MPCC rho=0.04", "0.04")]


def matched():
    d = rd("Table11_fsw_matched")
    head = [r" & \multicolumn{4}{c}{$\rho=1$} & \multicolumn{4}{c}{$\rho=0.1$} & \multicolumn{4}{c}{$\rho=0.04$} \\ \cmidrule(lr){2-5}\cmidrule(lr){6-9}\cmidrule(l){10-13}",
            [r"$T_s$ (\textmu s)"] + [r"$f_{sw}$", r"\Trms", "$R_T$", r"$R_\mathrm{THD}$"] * 3]

    def block(rpm, tq):
        g = d[(d.rpm == rpm) & (d.torque == tq)]
        out = []
        for ts in (50, 25, 20, 12.5, 10, 7.5):
            r = [f"{ts:g}"]
            for c, _ in RH:
                x = g[(g.controller == c) & np.isclose(g.Ts_us, ts)].iloc[0]
                r += [num(x.f_sw_Hz / 1e3, 1), num(x.T_rms, 2), num(x.ratio_T_rms, 2), num(x.ratio_THD, 2)]
            out.append(r)
        return out
    write("matched", "r" + "rrrr" * 3, head, block(1500, 200), r"\footnotesize")
    write("S_matched_other", "r" + "rrrr" * 3, head, [r"1500\,rpm, 100\,N\,m"] + block(1500, 100) + [r"3000\,rpm, 50\,N\,m"] + block(3000, 50), r"\footnotesize")
    rows = []
    for rpm, tq in ((1500, 200), (1500, 100), (3000, 50)):
        rows.append(rf"{rpm}\,rpm, {tq}\,N\,m")
        for x in d[(d.rpm == rpm) & (d.torque == tq) & (d.controller == "PI-SVPWM")].itertuples():
            rows.append([num(x.f_sw_Hz / 1e3, 1), num(x.T_rms, 2), num(100 * x.THD_i, 2), num(x.P_sw_W, 0), num(x.P_fe, 0)])
    write("S_matched_pi", "rrrrr", [[r"$f_c$ (kHz)", r"\Trms\ (N\,m)", r"THD$_i$ (\%)", r"$P_{sw}$ (W)", r"$P_{fe}$ (W)"]], rows)


def ripple_constrained():
    d = rd("Table16_ripple_constrained_WLTC")
    kinds = d.kind.unique()
    rows = []
    for lk in LIM:
        rows.append(LIM[lk])
        ref = d[(d.limit == lk) & (d.kind == kinds[0]) & (d.method == "PI-DPWM-I")].loss_Wh_per_km.iloc[0]
        for me in METH:
            a, b, c = (d[(d.limit == lk) & (d.method == me) & (d.kind == k)].iloc[0] for k in kinds)
            rows.append([METH[me], num(a.loss_Wh_per_km, 2), "ref." if me == "PI-DPWM-I" else num(100 * (a.loss_Wh_per_km / ref - 1), 1, True), num(a.ripple_mean_Nm, 2),
                         num(a.fsw_mean_kHz, 1), num(b.loss_Wh_per_km, 2), num(100 * b.viol_time_frac, 1), num(c.loss_Wh_per_km, 2)])
    write("ripple", "lrrrrrrr", [r" & \multicolumn{4}{c}{Ideal scheduling} & \multicolumn{2}{c}{$9\times 9$ LUT} & Best single \\ \cmidrule(lr){2-5}\cmidrule(lr){6-7}",
                                ["Method", "Loss", "vs.\\ DPWM-I", r"$\bar T_\mathrm{rms}$", r"$\bar f_{sw}$", "Loss", "Over limit", "setting, loss"],
                                ["", "(Wh/km)", r"(\%)", r"(N\,m)", "(kHz)", "(Wh/km)", r"(\% of time)", "(Wh/km)"]], rows, r"\footnotesize")


CASES = [("nominal", "Nominal"), ("Esw x0.5", r"$E_{sw}{\times}0.5$"), ("Esw x2", r"$E_{sw}{\times}2$"), ("r_on x0.5", r"$r_\mathrm{on}{\times}0.5$"), ("r_on x2", r"$r_\mathrm{on}{\times}2$"),
         ("Rs hot x1.235", r"$R_s{\times}1.235$"), ("iron x0.5", r"$P_{fe}{\times}0.5$"), ("iron x2", r"$P_{fe}{\times}2$"), ("no iron", "Nominal"), ("no iron, Esw x0.5", r"$E_{sw}{\times}0.5$"), ("no iron, Esw x2", r"$E_{sw}{\times}2$")]


def loss_cases():
    d, a = rd("Table16l_vs_DPWMI_pct"), rd("Table16c_scheduled_loss_Wh_per_km_by_loss_case")
    head = [r" & \multicolumn{8}{c}{With stator iron loss} & \multicolumn{3}{c}{Without iron loss} \\ \cmidrule(lr){2-9}\cmidrule(l){10-12}", ["Method"] + [c[1] for c in CASES]]
    rows, full = [], []
    for lk in LIM:
        rows.append(LIM[lk])
        full.append(LIM[lk])
        g, h = d[d.limit == lk].set_index("loss_case"), a[a.limit == lk].set_index("method")
        rows.append([r"PI-DPWM-I (Wh/km)"] + [num(h.loc["PI-DPWM-I", c], 2) for c, _ in CASES])
        for me in METH:
            full.append([METH[me]] + [num(h.loc[me, c], 2) for c, _ in CASES])
            if me != "PI-DPWM-I":
                rows.append([METH[me] + r" (\%)"] + [num(g.loc[c, me], 1, True) for c, _ in CASES])
    write("losscases", "l" + "r" * 11, head, rows, r"\scriptsize\setlength{\tabcolsep}{3.2pt}")
    write("S_losscases", "l" + "r" * 11, head, full, r"\scriptsize\setlength{\tabcolsep}{3.2pt}")


SENS = [("nominal", "Nominal"), ("L x1.5", r"$L_d$, $L_q$ $\times 1.5$"), ("L x2", r"$L_d$, $L_q$ $\times 2$"), ("no-load magnet flux", r"$\psi_f$ at its no-load value (77.2\,mWb)"),
        ("former parameter set (1000 A)", r"$L_d=81.1$\,\textmu H, $L_q=113.1$\,\textmu H, $\psi_f=77.2$\,mWb"), ("half time step", r"Integration step 0.125\,\textmu s"), ("17 x 17 grid", r"Map with $17\times17$ nodes")]


def sensitivity():
    d = rd("check_wltc_sensitivity")
    rows = []
    for c, name in SENS:
        g = d[d.case == c]
        if g.empty:
            continue
        r = [name]
        for iron in (True, False):
            for me in ("FCS (Ts, lam_sw)", "FCS (Ts, lam_sw, rho)"):
                r += [num(g[(g.iron == iron) & (g.limit == lk) & (g.method == me)].vs_DPWMI_pct.iloc[0], 1, True) for lk in LIM]
        rows.append(r)
    write("sensitivity", "l" + "rrr" * 4, [r" & \multicolumn{6}{c}{With stator iron loss} & \multicolumn{6}{c}{Without iron loss} \\ \cmidrule(lr){2-7}\cmidrule(l){8-13}",
          r" & " + r" & ".join([r"\multicolumn{3}{c}{$(T_s,\lambda_{sw})$}", r"\multicolumn{3}{c}{$(T_s,\lambda_{sw},\rho)$}"] * 2) + r" \\ \cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(lr){8-10}\cmidrule(l){11-13}",
          ["Case"] + ["12.9", "4.3", "rel."] * 4], rows, r"\footnotesize\setlength{\tabcolsep}{4pt}")


# ---------------------------------------------------------------- Supplementary Material
def dynamics():
    m, s = stats("S1_step_all_seeds", "controller", ["overshoot_A", "t_settle_ms", "RMSE_iq", "T_rms", "f_sw_Hz"])
    n = rd("S1_step_all_seeds").groupby("controller").t_settle_ms.count()
    write("S_step", "lrrrrr", [["Controller", "Overshoot", "Settling", "RMSE of $i_q$", r"\Trms", r"$f_{sw}$"], ["", "(A)", "(ms)", "(A)", r"(N\,m)", "(kHz)"]],
          [[NAMES[c], pm(m.overshoot_A[c], s.overshoot_A[c], 1), pm(m.t_settle_ms[c], s.t_settle_ms[c], 2) if n[c] else "n.s.", pm(m.RMSE_iq[c], s.RMSE_iq[c], 1),
            pm(m.T_rms[c], s.T_rms[c], 2), pm(m.f_sw_Hz[c] / 1e3, s.f_sw_Hz[c] / 1e3, 2)] for c in m.index])
    m, s = stats("S2_grade_all_seeds", "controller", ["speed_dev_rpm", "t_recover_ms", "RMSE_iq", "RMSE_id", "T_rms", "f_sw_Hz"])
    write("S_grade", "lrrrrrr", [["Controller", "Speed dev.", "Recovery", "RMSE of $i_q$", "RMSE of $i_d$", r"\Trms", r"$f_{sw}$"], ["", "(rpm)", "(ms)", "(A)", "(A)", r"(N\,m)", "(kHz)"]],
          [[NAMES[c], pm(m.speed_dev_rpm[c], s.speed_dev_rpm[c], 2), pm(m.t_recover_ms[c], s.t_recover_ms[c], 0), pm(m.RMSE_iq[c], s.RMSE_iq[c], 1), pm(m.RMSE_id[c], s.RMSE_id[c], 1),
            pm(m.T_rms[c], s.T_rms[c], 2), num(m.f_sw_Hz[c] / 1e3, 2)] for c in m.index], r"\footnotesize")
    m, s = stats("S3_speed_all_seeds", "controller", ["speed_overshoot_rpm", "t_settle_ms", "RMSE_iq", "RMSE_id", "T_rms", "f_sw_Hz"])
    write("S_speed", "lrrrrrr", [["Controller", "Overshoot", "Settling", "RMSE of $i_q$", "RMSE of $i_d$", r"\Trms", r"$f_{sw}$"], ["", "(rpm)", "(ms)", "(A)", "(A)", r"(N\,m)", "(kHz)"]],
          [[NAMES[c], pm(m.speed_overshoot_rpm[c], s.speed_overshoot_rpm[c], 2), pm(m.t_settle_ms[c], s.t_settle_ms[c], 0), pm(m.RMSE_iq[c], s.RMSE_iq[c], 1),
            pm(m.RMSE_id[c], s.RMSE_id[c], 1), pm(m.T_rms[c], s.T_rms[c], 2), num(m.f_sw_Hz[c] / 1e3, 2)] for c in m.index], r"\footnotesize")
    rows = []
    for t, f in (("RMSE of $i_q$ (A)", "Table9_robustness_RMSE_iq"), ("RMSE of $i_d$ (A)", "Table9c_robustness_RMSE_id"), (r"Torque ripple \Trms\ (N\,m)", "Table9b_robustness_T_rms")):
        rows.append(t)
        for x in rd(f).itertuples(index=False):
            nm = {"Rs +50%": r"$R_s+50\,\%$", "Ld,Lq +20%": r"$L_d,L_q+20\,\%$", "Ld,Lq -20%": r"$L_d,L_q-20\,\%$", "psi_f -10%": r"$\psi_f-10\,\%$", "J +30% (mass)": r"$J+30\,\%$",
                  "Vdc -15%": r"$V_{dc}-15\,\%$"}.get(x[0], x[0])
            rows.append([nm] + [num(v, 2) for v in x[1:]])
    write("S_mismatch", "lrrrrr", [["Plant mismatch", "PI-SVPWM", "Deadbeat", r"FCS $(1,1)$", rf"FCS $({BP[0]:g},{BP[1]:g})$", "FCS, NN"]], rows)


def nn_tables():
    rows = [[n] + [str(REP[k][c]) for c in ("n_train", "n_val", "n_test")] + [num(REP[k][c], 2) for c in ("mse_train", "mse_val", "mse_test")] + [str(REP[k]["epochs"])]
            for n, k in (("Random sample split (70/15/15)", "random_sample_split"), ("Split by operating condition (deployed)", "condition_split"))]
    write("S_nntrain", "lrrrrrrr", [["Split", r"$n_\mathrm{train}$", r"$n_\mathrm{val}$", r"$n_\mathrm{test}$", "MSE train", "MSE val", "MSE test", "Epochs"]], rows, r"\footnotesize")
    d = rd("check_nn_vs_fixed_ratio")
    fx = d[d.controller != "NN"].sort_values("rho")
    nn = d[d.controller == "NN"].iloc[0]
    rows = [["NN weights", f"{nn.rho:.3f}", num(nn.RMSE_iq, 2), num(nn.RMSE_id, 2), num(nn.T_rms, 2), num(nn.f_sw_Hz / 1e3, 2), "--", "--", "--"]]
    for r in fx.itertuples():
        rows.append([("fixed (mean NN output)" if "mean" in r.controller else "fixed"), f"{r.rho:.3g}", num(r.RMSE_iq, 2), num(r.RMSE_id, 2), num(r.T_rms, 2), num(r.f_sw_Hz / 1e3, 2)]
                    + [f"{int(getattr(r, c + '_NN_better_of_40'))}" for c in ("RMSE_iq", "RMSE_id", "T_rms")])
    write("S_nnratio", "lrrrrrrrr", [r" & & & & & & \multicolumn{3}{c}{Samples (of 40) with NN lower in} \\ \cmidrule(l){7-9}",
          ["Weights", r"$\rho$", "RMSE $i_q$ (A)", "RMSE $i_d$ (A)", r"\Trms\ (N\,m)", r"$f_{sw}$ (kHz)", "RMSE $i_q$", "RMSE $i_d$", r"\Trms"]], rows, r"\scriptsize")
    d = rd("check_rho_sweep")
    rows = []
    for (rpm, tq), g in d.groupby(["rpm", "torque"], sort=False):
        rows.append(rf"{rpm:.0f}\,rpm, {tq:.0f}\,N\,m")
        rows += [[f"{r.rho:g}", num(r.T_mean, 1), num(r.T_rms, 2), num(r.id_std, 1), num(r.iq_std, 1), num(100 * r.THD_i, 1), num(r.f_sw_Hz / 1e3, 2)] for r in g.itertuples()]
    write("S_rhosweep", "rrrrrrr", [[r"$\rho$", r"$\bar T_e$ (N\,m)", r"\Trms\ (N\,m)", r"$\sigma(i_d)$ (A)", r"$\sigma(i_q)$ (A)", r"THD$_i$ (\%)", r"$f_{sw}$ (kHz)"]], rows, r"\footnotesize")


def small_tables():
    ops = [("PI-SVPWM", 60, r"$\sin,\cos$", r"two PI loops, decoupling, inverse Park, min--max SVPWM"), ("Deadbeat-SVPWM", 90, r"$2\times(\sin,\cos)$", "delay compensation, one-step inverse model, SVPWM"),
           ("FCS-MPCC", 254, r"$2\times(\sin,\cos)$", r"delay compensation, 8 switching states $\times$ (rotation, prediction, cost)"),
           ("FCS-MPCC, NN weights", 394, r"$2\times(\sin,\cos)$, 10 $\tanh$, 2 $\exp$", "FCS-MPCC and the 4--10--2 network"),
           (r"FCS-MPCC, NN $\lambda_{sw}$", 316, r"$2\times(\sin,\cos)$, 6 $\tanh$, $\exp$, pow", "FCS-MPCC and the 2--6--1 network")]
    write("S_ops", "lrll", [["Controller", "Operations", "Transcendental calls", "Content"]], [[a, str(b), c, e] for a, b, c, e in ops], r"\footnotesize")
    d = rd("Table15_L_sensitivity")
    cols = [("PI-SVPWM", 100), ("PI-SVPWM", 50), ("FCS-MPCC (1,1)", 50), ("FCS-MPCC (1,1)", 20), ("FCS-MPCC (1,1)", 10), ("FCS-MPCC best fixed", 50), ("AI-FCS-MPCC (paper)", 50)]
    rows = []
    for (k, tq), g in d.groupby(["L_factor", "torque"], sort=False):
        r = [f"{k:g}", f"{tq:.0f}"]
        for c, ts in cols:
            x = g[(g.controller == c) & (g.Ts_us == ts)].iloc[0]
            r.append(f"{x.T_rms:.2f} ({x.f_sw_Hz / 1e3:.1f})")
        rows.append(r)
    write("S_inductance", "rrrrrrrrr", [["$L$", "$T_e$", "PI", "PI", r"$(1,1)$", r"$(1,1)$", r"$(1,1)$", rf"$({BP[0]:g},{BP[1]:g})$", "NN"],
                                        ["factor", r"(N\,m)"] + [rf"{ts}\,\textmu s" for _, ts in cols]], rows, r"\scriptsize")
    d = rd("Table16i_iq_step_vs_carrier")
    rows = []
    for fc, g in d.groupby("carrier_kHz", sort=False):
        g = g.set_index("family")
        fam = ["PI-SVPWM", "PI-DPWM1", "PI-DPWM-I"]
        rows.append([f"{fc:.3g}", f"{g.bandwidth_Hz.iloc[0]:.0f}"] + [num(g.t_settle_ms[f], 2) for f in fam] + [num(g.overshoot_pct[f], 1) for f in fam])
    write("S_carrierstep", "rrrrrrrr", [r" & & \multicolumn{3}{c}{Settling time (ms)} & \multicolumn{3}{c}{Overshoot (\%)} \\ \cmidrule(lr){3-5}\cmidrule(l){6-8}",
                                       ["$f_c$ (kHz)", "Bandwidth (Hz)"] + ["SVPWM", "DPWM1", "DPWM-I"] * 2], rows)
    d = rd("Table16h_settings_failing_torque_tracking")
    rows = []
    for lab in ("1 kHz", "1.5 kHz", "2 kHz", "2.5 kHz"):
        v = [int(d[(d.family == f) & (d.label == lab)].nodes_failing_torque_tracking.iloc[0]) for f in ("PI-SVPWM", "PI-DPWM1", "PI-DPWM-I")]
        rows.append([f"PWM carrier {lab}", " / ".join(map(str, v))])
    for rho in ("", " rho=0.04", " rho=0.2", " rho=5"):
        for ts in ("10", "20", "50"):
            g = d[d.family == f"FCS Ts={ts}us{rho}"]
            if len(g):
                lams = [l.split("=")[1] for l in g.label]
                rows.append([rf"FCS-MPCC, $\rho={rho.split('=')[1] if rho else '1'}$, $T_s={ts}$\,\textmu s", "; ".join(rf"{l}: {n}" for l, n in zip(lams, g.nodes_failing_torque_tracking))])
    write("S_excluded", "ll", [["Setting", r"Nodes failing (PWM: SVPWM / DPWM1 / DPWM-I; FCS-MPCC: $\lambda_{sw}$: nodes)"]], rows, r"\footnotesize")


def fixed_frequency():
    for rule in ("abs", "rel"):
        d = rd(f"Table12_lam_sw_heldout_{rule}").set_index("controller")
        write(f"S_heldout_{rule}", "lrrrrrrrrr", [["Controller", r"$\bar P_\mathrm{loss}$", r"$\bar P_{cu}$", r"$\bar P_{cond}$", r"$\bar P_{sw}$", r"$\bar P_{fe}$", r"$\bar T_\mathrm{rms}$", r"max \Trms", r"$\bar f_{sw}$", "Limit met"],
              ["", "(kW)", "(kW)", "(kW)", "(kW)", "(kW)", r"(N\,m)", r"(N\,m)", "(kHz)", r"(\% of runs)"]],
              [[FIX[c]] + [num(d.loc[c, k] / 1e3, 2) for k in ("P_loss_W", "P_cu_W", "P_cond_W", "P_sw_W", "P_fe_W")]
               + [num(d.T_rms_Nm[c], 2), num(d.T_rms_max[c], 1), num(d.f_sw_Hz[c] / 1e3, 1), num(100 * d.ripple_ok_frac[c], 0)] for c in FIX], r"\scriptsize")
    d, w = rd("Table14d_WLTC_with_iron_loss").set_index("controller"), rd("Table14_WLTC_energy_and_sensitivity")
    w = w[w.loss_case == "nominal"].set_index("controller")
    write("S_wltcfixed", "lrrrrrrrr", [["Controller", "Cu + inv.", "Iron, fund.", "Iron, harm.", "Total", "Iron share", "Cycle energy", r"$\bar T_\mathrm{rms}$", r"$\overline{T_\mathrm{rms}/|T^*|}$"],
          ["", "(Wh/km)", "(Wh/km)", "(Wh/km)", "(Wh/km)", r"(\%)", "(Wh/km)", r"(N\,m)", r"(\%)"]],
          [[FIX[c], num(d.loss_noiron_Wh_per_km[c], 2), num(d.iron_fund_Wh_per_km[c], 2), num(d.iron_harm_Wh_per_km[c], 2), num(d.loss_with_iron_Wh_per_km[c], 2),
            num(100 * d.iron_share_of_drive_loss[c], 0), num(d.battery_Wh_per_km_with_iron[c], 1), num(w.T_rms_mean_Nm[c], 2), num(100 * w.T_rms_rel_mean[c], 1)] for c in FIX], r"\scriptsize")
    e = rd("Table14e_WLTC_iron_sensitivity")
    f = rd("Table14f_WLTC_ranking_vs_iron_case")
    lab = {"nominal": "Nominal", "no skin screening (upper bound)": "No skin-effect screening", "FFT-resolved band only (lower bound)": "FFT-resolved band only", "fundamental only (harmonic x0)": "Fundamental only",
           "adverse: k_c x2, k_e x2, no screening, harm x2": r"Combined adverse case$^\dagger$"}
    rows = []
    for x in f.itertuples():
        g = e[e.iron_case == x.iron_case].set_index("controller")
        L = g.loss_with_iron_Wh_per_km
        n = lab.get(x.iron_case, x.iron_case.replace("k_h", "$k_h$").replace("k_c", "$k_c$").replace("k_e", "$k_e$").replace(" x", r" $\times$").replace("harmonic", "Harmonic").replace("build", "Build"))
        rows.append([n, num(100 * g.harm_share_of_iron["FCS-MPCC best fixed lam_sw"], 0)] + [num(L[c], 2) for c in ("FCS-MPCC best fixed lam_sw", "PI-DPWM-I 3.6 kHz", "PI-SVPWM 3.6 kHz", "PI-SVPWM 10 kHz")]
                    + [num(v, 1, True) for v in (x.FCS_vs_DPWMI3p6k_pct, x.FCS_vs_PI3p6k_pct, x.FCS_vs_PI10k_pct)])
    write("S_ironsens", "lrrrrrrrr", [r" & Harm. & \multicolumn{4}{c}{WLTC drive loss (Wh/km)} & \multicolumn{3}{c}{FCS-MPCC relative to (\%)} \\ \cmidrule(lr){3-6}\cmidrule(l){7-9}",
          ["Case", r"share (\%)", "FCS-MPCC", "DPWM-I 3.6", "SVPWM 3.6", "SVPWM 10", "DPWM-I 3.6", "SVPWM 3.6", "SVPWM 10"]], rows, r"\scriptsize")
    d = rd("S7_lam_sw_manoeuvre_all")
    m, s = d.groupby("controller", sort=False).mean(numeric_only=True), d.groupby("controller", sort=False).std(ddof=1, numeric_only=True)
    write("S_manoeuvre", "lrrrrr", [["Controller", r"$E_{sw}$ (kJ)", r"$E_{cu+inv}$ (kJ)", r"\Trms\ (N\,m)", r"$f_{sw}$ (kHz)", "Settling (ms)"]],
          [[FIX[c], num(m.E_sw_J[c] / 1e3, 3), num(m.E_loss_J[c] / 1e3, 2), pm(m.T_rms[c], s.T_rms[c], 2), num(m.f_sw_Hz[c] / 1e3, 2), num(m.t_settle_ms[c], 0)] for c in FIX], r"\footnotesize")


def validation():
    d = rd("Table16g_heldout_validation")
    rows = []
    for lk in LIM:
        rows.append(LIM[lk])
        for me in METH:
            x = d[(d.limit == lk) & (d.method == me)].iloc[0]
            rows.append([METH[me], num(x.LUT_loss_W, 0), num(x.oracle_loss_W, 0), num(x.LUT_regret_pct, 2), num(x.LUT_ripple_Nm, 1), num(x.oracle_ripple_Nm, 1), num(100 * x.LUT_feasible_frac, 0)])
    write("S_validation", "lrrrrrr", [["Method", "LUT loss", "Oracle loss", "Regret", r"LUT \Trms", r"Oracle \Trms", "LUT meets limit"], ["", "(W)", "(W)", r"(\%)", r"(N\,m)", r"(N\,m)", r"(\% of points)"]], rows, r"\footnotesize")
    d = rd("Table11c_loss_optimal_fsw")
    fam = {"PI-SVPWM (carrier sweep)": r"PI-SVPWM ($f_c$ swept)", "FCS-MPCC lam_sw=0 (Ts sweep)": r"FCS-MPCC, $\lambda_{sw}=0$ ($T_s$ swept)", "FCS-MPCC Ts=10us (lam_sw sweep)": r"FCS-MPCC, $T_s=10$\,\textmu s ($\lambda_{sw}$ swept)"}
    rows = []
    for (rpm, tq), g in d.groupby(["rpm", "torque"], sort=False):
        rows.append(rf"{rpm:.0f}\,rpm, {tq:.0f}\,N\,m")
        rows += [[fam[r.family], num(r.fsw_opt_noiron_kHz, 2), num(r.fsw_opt_with_iron_kHz, 2), num(r.P_total_min_W, 0), num(r.P_fe_at_opt_W, 0), num(r.fsw_opt_with_iron_ripple_limited_kHz, 2), num(r.P_total_ripple_limited_W, 0),
                  num(r.Trms_ripple_limited_Nm, 1), "yes" if r.optimum_at_sweep_boundary else "no"] for r in g.itertuples()]
    write("S_optfsw", "lrrrrrrrl", [r" & No iron & \multicolumn{3}{c}{With iron} & \multicolumn{3}{c}{With iron, \Trms $\le$ 12.9\,N\,m} & At sweep \\ \cmidrule(lr){2-2}\cmidrule(lr){3-5}\cmidrule(lr){6-8}",
          ["Family", r"$f_{sw}^*$ (kHz)", r"$f_{sw}^*$ (kHz)", "Loss (W)", "Iron (W)", r"$f_{sw}^*$ (kHz)", "Loss (W)", r"\Trms\ (N\,m)", "boundary"]], rows, r"\scriptsize")
    d = rd("schedule_loss_components")
    nm = {"PI-SVPWM VSF": "PI-SVPWM", "PI-DPWM1 VSF": "PI-DPWM1", "PI-DPWM-I VSF": "PI-DPWM-I", "FCS lam_sw sched (Ts=10us)": METH["FCS-MPCC (Ts = 10 us)"], "FCS (Ts, lam_sw) sched": METH["FCS-MPCC (Ts, lam_sw)"],
          "FCS (Ts, lam_sw, rho) sched": METH["FCS-MPCC (Ts, lam_sw, rho)"]}
    rows = []
    for lk in LIM:
        rows.append(LIM[lk])
        rows += [[nm[r.method]] + [num(v, 3) for v in (r.P_cu, r.P_cond, r.P_sw, r.P_fund, r.P_fe_harm, r.total)] for r in d[d.limit == lk].itertuples()]
    write("S_components", "lrrrrrr", [["Method", "Copper", "Conduction", "Switching", "Iron, fund.", "Iron, harm.", "Total"]], rows, r"\footnotesize")
    if os.path.exists(os.path.join(TAB, "check_equal_command.csv")):
        d = rd("check_equal_command")
        rows = []
        for iron in (True, False):
            rows.append("With stator iron loss" if iron else "Without iron loss")
            for lk, n in (("abs3", r"12.9\,N\,m"), ("abs1", r"4.3\,N\,m"), ("rel5", r"max(5\,\%, 3\,N\,m)")):
                r = [n]
                for c in ("equal command", "equal torque"):
                    g = d[(d.iron == iron) & (d.limit == lk) & (d.case == c)].set_index("method")
                    r += [num(g.torque_error_pct["PI-DPWM-I"], 1, True), num(g.torque_error_pct["FCS (Ts, lam_sw)"], 1, True), num(g.vs_DPWMI_pct["FCS (Ts, lam_sw)"], 1, True)]
                rows.append(r)
        write("S_equalcommand", "lrrrrrr", [r" & \multicolumn{3}{c}{Equal torque command} & \multicolumn{3}{c}{Equal delivered torque} \\ \cmidrule(lr){2-4}\cmidrule(l){5-7}",
              ["Ripple limit"] + ["DPWM-I", "FCS-MPCC", "Excess loss"] * 2, [""] + [r"torque error (\%)", r"torque error (\%)", r"of FCS-MPCC (\%)"] * 2], rows, r"\footnotesize")


def iron_params():
    g, w, m = (CFG["iron"][k] for k in ("geometry", "winding", "material"))
    R = [("$D_o$", "Stator outer diameter", f"{1e3 * g['D_out']:.1f}", "mm", "MXP", "not varied"), ("$D_i$", "Stator bore diameter", f"{1e3 * g['D_bore']:.1f}", "mm", "MXP", "not varied"),
         (r"$L_{st}$", "Stack length", f"{1e3 * g['L_stack']:.0f}", "mm", "MXP", "not varied"), (r"$k_{st}$", "Stacking factor", f"{g['k_stack']}", "--", "ASM", "not varied"), ("$Q$", "Stator slots", f"{g['Q']}", "--", "MXP", "not varied"),
         ("$w_t$", r"Tooth width (no-load $B_t\approx1.66$\,T)", f"{1e3 * g['tooth_width']:.1f}", "mm", "ASM", "through $f_b$ only"), ("$h_y$", r"Yoke height (no-load $B_y\approx1.48$\,T)", f"{1e3 * g['yoke_height']:.0f}", "mm", "ASM", "through $f_b$ only"),
         (r"$\rho_{Fe}$", "Steel density", f"{g['rho_steel']:.0f}", r"kg\,m$^{-3}$", "ASM", "not varied"), ("$n_c$", "Turns per coil", f"{w['turns_per_coil']}", "--", "MXP", "not varied"),
         ("$a$", "Parallel paths", f"{w['parallel_paths']}", "--", "MXP", "not varied"), (r"$n_\mathrm{coil}$", "Coils per phase", f"{w['coils_per_phase']}", "--", "ASM", "not varied"),
         (r"$k_{w1}$", "Fundamental winding factor", f"{w['k_w1']}", "--", "ASM", "not varied"), (r"$\alpha$", "Hysteresis exponent", "2.0", "--", "ASM", "fixed by the harmonic sum"),
         ("$k_h$", "Hysteresis coefficient", f"{m['k_h']}", r"W\,s\,kg$^{-1}$\,T$^{-2}$", "ASM", r"$\times0.5$, $\times2$"), ("$k_c$", "Classical eddy coefficient", r"$3.87\times10^{-5}$", r"W\,kg$^{-1}$\,(Hz\,T)$^{-2}$", "DER", r"$\times0.5$, $\times2$"),
         ("$k_e$", "Excess-loss coefficient", r"$3.8\times10^{-4}$", r"W\,kg$^{-1}$\,(Hz\,T)$^{-1.5}$", "ASM", r"$\times0.5$, $\times2$"), ("$d$", "Lamination thickness", "0.30", "mm", "ASM", "screening on/off"),
         (r"$\sigma$", "Lamination conductivity", "2.0", r"MS\,m$^{-1}$", "ASM", "screening on/off"), (r"$\mu_{r,\mathrm{eff}}$", "Effective permeability", "300", "--", "ASM", "screening on/off"),
         ("$f_b$", "Building factor", f"{m['build_factor']}", "--", "ASM", r"$\times0.5$, $\times2$")]
    write("S_ironparams", "llrlll", [["Symbol", "Quantity", "Value", "Unit", "Source", "Sensitivity case"]], [list(r) for r in R], r"\footnotesize")


if __name__ == "__main__":
    for f in (params_table, s4, monte_carlo, matched, ripple_constrained, loss_cases, sensitivity, dynamics, nn_tables, small_tables, fixed_frequency, validation, iron_params):
        f()
