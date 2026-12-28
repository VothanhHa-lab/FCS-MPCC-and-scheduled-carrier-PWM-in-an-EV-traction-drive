"""LaTeX tables of the Simulink cross-implementation check, from the exported comparison files.

    python3 scripts/simulink_tables.py <folder with compare_all.csv, compare_equal_torque.csv> <output_dir>
"""
import os
import sys

import numpy as np
import pandas as pd

SRC, OUT = sys.argv[1:3]
d = pd.read_csv(os.path.join(SRC, "compare_all.csv"))
base = [c[:-3] for c in d.columns if c.endswith("_sl")]
dev = pd.DataFrame({b: (d[b + "_sl"] - d[b + "_py"]).abs() / d[b + "_py"].abs().where(d[b + "_py"] != 0) for b in base})
assert all((d[b + "_sl"].isna() == d[b + "_py"].isna()).all() for b in base)
assert all((d.loc[d[b + "_py"] == 0, b + "_sl"] == 0).all() for b in base)
print(d.groupby("set").size(), dev.max().sort_values().tail(6), sep="\n")
rest = dev.drop(columns="THD").max(axis=1)
sci = lambda x: "--" if not np.isfinite(x) else "$%s\\times10^{%d}$" % (("%.1e" % x).split("e")[0], int(("%.1e" % x).split("e")[1]))
NAMES = {"S1": "Current step", "S2": "Road-grade step (2 seeds)", "S3": "Speed step (2 seeds)", "S4": "Steady state", "S5": "Parameter mismatch (1 seed)"}
lab = {**NAMES, "fsw": "Switching-frequency sweep", "loss": "Loss at three operating points", "torque": "Delivered torque at four operating points"}
rows = []
for s in lab:
    k = d["set"] == s
    rows.append((s, int(k.sum()), rest[k].max(), dev.THD[k].max(), int((dev.THD[k] > 1e-6).sum())))
print(rows, rest.max())
with open(os.path.join(OUT, "simulink_agreement.tex"), "w") as f:
    f.write("\\small\n\\begin{tabular}{@{}lrrr@{}}\n\\toprule\n & & \\multicolumn{2}{c}{Largest relative deviation} \\\\ \\cmidrule(l){3-4}\nTest & Runs & All metrics except THD & THD$_i$ \\\\\n\\midrule\n")
    for s, n, a, t, _ in rows:
        f.write(f"{lab[s]} & {n} & {sci(a)} & {sci(t)} \\\\\n")
    f.write("\\midrule\nTotal & %d & %s & %s \\\\\n\\bottomrule\n\\end{tabular}\n" % (len(d), sci(rest.max()), sci(dev.THD.max())))

e = pd.read_csv(os.path.join(SRC, "compare_equal_torque.csv"))
eb = [c[:-3] for c in e.columns if c.endswith("_sl")]
print("equal torque, max dev", max(((e[b + "_sl"] - e[b + "_py"]).abs() / e[b + "_py"].abs()).max() for b in eb), len(e), e["mode"].unique(), e.method.unique())
g = e.groupby(["rpm", "T_request", "mode", "method"]).mean(numeric_only=True)
modes = ["command", [m for m in e["mode"].unique() if m != "command"][0]]
pw = [m for m in e.method.unique() if "DPWM" in m][0]
fc = [m for m in e.method.unique() if "DPWM" not in m][0]
sg = lambda x: ("$%+.1f$" % x)
with open(os.path.join(OUT, "simulink_equal.tex"), "w") as f:
    f.write("\\footnotesize\\setlength{\\tabcolsep}{4pt}\n\\begin{tabular}{@{}rrrrrrrrrr@{}}\n\\toprule\n & & \\multicolumn{3}{c}{Equal torque command} & \\multicolumn{5}{c}{Corrected command} \\\\ \\cmidrule(lr){3-5}\\cmidrule(l){6-10}\n"
            "Speed & Torque & DPWM-I & FCS-MPCC & Diff. & DPWM-I & FCS-MPCC & Diff. & $\\bar T_e$, DPWM-I / FCS-MPCC & Diff., rescaled \\\\\n(rpm) & (N\\,m) & (W) & (W) & (\\%) & (W) & (W) & (\\%) & (N\\,m) & (\\%) \\\\\n\\midrule\n")
    for rpm, tq in [(1000, 30), (1000, 100), (3000, 30), (3000, 100)]:
        a, b, c, h = (g.loc[(rpm, tq, m, x)] for m in modes for x in (pw, fc))
        adj = [x.P_total_sl + (x.Pcu_sl + x.Pcond_sl) * ((tq / x.T_mean_sl) ** 2 - 1) for x in (c, h)]
        print(rpm, tq, "Trms", c.T_rms_sl, h.T_rms_sl, "T cmd", a.T_mean_sl, b.T_mean_sl, 100 * (adj[1] / adj[0] - 1))
        f.write(f"{rpm} & {tq} & {a.P_total_sl:.1f} & {b.P_total_sl:.1f} & {sg(100 * (b.P_total_sl / a.P_total_sl - 1))} & {c.P_total_sl:.1f} & {h.P_total_sl:.1f} & {sg(100 * (h.P_total_sl / c.P_total_sl - 1))} & "
                f"{c.T_mean_sl:.2f} / {h.T_mean_sl:.2f} & {sg(100 * (adj[1] / adj[0] - 1))} \\\\\n")
    f.write("\\bottomrule\n\\end{tabular}\n")
s4 = d[d["set"] == "S4"].groupby("label", sort=False)[["T_mean_sl", "T_rms_sl", "THD_sl", "fsw_sl"]].mean()
print(s4)
