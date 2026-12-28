"""Figures of the manuscript and of the Supplementary Material, drawn from the files in results/.

    python3 scripts/paper_figures.py <output_dir>
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
sys.path.insert(0, HERE)
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import NullFormatter, ScalarFormatter  # noqa: E402
from aifcs import core, params, vsf, wltc  # noqa: E402
from vsf_baselines import LIMITS  # noqa: E402

OUT = sys.argv[1]
RES = os.path.join(params.ROOT, "results")
TAB, RAW = os.path.join(RES, "tables"), os.path.join(RES, "raw")
CFG = params.load_config()
plt.rcParams.update({"font.family": "STIXGeneral", "mathtext.fontset": "stix", "font.size": 9, "axes.labelsize": 9, "legend.fontsize": 7.5,
                     "xtick.labelsize": 8, "ytick.labelsize": 8, "lines.linewidth": 1.5, "axes.grid": True, "grid.alpha": 0.35,
                     "grid.linewidth": 0.5, "axes.linewidth": 0.7, "pdf.fonttype": 42, "legend.framealpha": 0.92})
BLUE, GREEN, CYAN, ORANGE, RED, PURPLE, BROWN = "#1f77b4", "#2ca02c", "#0a9396", "#ff7f0e", "#d62728", "#7b3fa0", "#8c564b"
W1, W2 = 3.5, 7.0
BEST = pd.read_json(os.path.join(RES, "training_Ts50us", "paper_nn_report.json"), typ="series")["best_fixed_pair"]
FIVE = [("PI-SVPWM", "PI-SVPWM", "PI-SVPWM", BLUE, "-"), ("Deadbeat-SVPWM", "Deadbeat-SVPWM", "Deadbeat-SVPWM", GREEN, "--"),
        ("FCS-MPCC (1,1)", "FCS-MPCC_11", "FCS-MPCC (1, 1)", ORANGE, "-"),
        ("FCS-MPCC best fixed", "FCS-MPCC_best_fixed", f"FCS-MPCC ({BEST[0]:g}, {BEST[1]:g})", BROWN, "--"),
        ("AI-FCS-MPCC (paper)", "AI-FCS-MPCC_paper", "FCS-MPCC, NN weights", RED, ":")]


def label(ax, k):
    ax.set_title("(" + "abcdefgh"[k] + ")", loc="left", fontsize=9, fontweight="bold", pad=3)


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".pdf"), bbox_inches="tight", dpi=300)
    fig.savefig(os.path.join(OUT, name + ".png"), bbox_inches="tight", dpi=200)
    plt.close(fig)


def raw(tag, key):
    return np.load(os.path.join(RAW, f"{tag}_{key}_seed0.npz"))


def log_x(ax, ticks):
    ax.set_xscale("log")
    ax.set_xticks(ticks)
    ax.xaxis.set_major_formatter(ScalarFormatter())
    ax.xaxis.set_minor_formatter(NullFormatter())


# ---------------------------------------------------------------- main text
def matched_frequency():
    d = pd.read_csv(os.path.join(TAB, "Table11_fsw_matched.csv"))
    d = d[(d.rpm == 1500) & (d.torque == 200)]
    fig, axs = plt.subplots(1, 2, figsize=(W2, 2.7))
    for ctl, name, c, ls, mk in [("PI-SVPWM", "PI-SVPWM", BLUE, "-", "o"), ("FCS-MPCC (1,1)", r"FCS-MPCC, $\rho=1$", ORANGE, "-", "s"),
                                 ("FCS-MPCC rho=0.1", r"FCS-MPCC, $\rho=0.1$", RED, "--", "^"), ("FCS-MPCC rho=0.04", r"FCS-MPCC, $\rho=0.04$", PURPLE, ":", "D")]:
        g = d[d.controller == ctl].sort_values("f_sw_Hz")
        axs[0].plot(g.f_sw_Hz / 1e3, g.T_rms, color=c, ls=ls, marker=mk, ms=4, label=name)
        axs[1].plot(g.f_sw_Hz / 1e3, 100 * g.THD_i, color=c, ls=ls, marker=mk, ms=4, label=name)
    for k, (ax, yl) in enumerate(zip(axs, [r"Torque ripple $T_\mathrm{rms}$ (N m)", "Phase-current THD (%)"])):
        log_x(ax, [2, 5, 10, 20, 40])
        ax.set_yscale("log")
        ax.set_yticks([1, 2, 5, 10])
        ax.yaxis.set_major_formatter(ScalarFormatter())
        ax.yaxis.set_minor_formatter(NullFormatter())
        ax.set_xlabel("Average device switching frequency (kHz)")
        ax.set_ylabel(yl)
        ax.legend()
        label(ax, k)
    fig.tight_layout()
    save(fig, "fig_matched")


def nn_vs_ratio():
    d = pd.read_csv(os.path.join(TAB, "check_nn_vs_fixed_ratio.csv"))
    fx = d[~d.controller.isin(["NN", "rho = NN mean"])].sort_values("rho")
    nn, eq = d[d.controller == "NN"].iloc[0], d[d.controller == "rho = NN mean"].iloc[0]
    fig, axs = plt.subplots(1, 2, figsize=(W2, 2.7))
    f = fx[fx.rho >= 0.02]
    axs[0].plot(f.RMSE_iq, f.RMSE_id, color=BLUE, marker="o", ms=4, label=r"fixed ratio $\rho$")
    for r in f.itertuples():
        if r.rho in (0.02, 0.04, 0.1, 0.2):
            axs[0].annotate(f"{r.rho:g}", (r.RMSE_iq, r.RMSE_id), xytext=(5, 4), textcoords="offset points", fontsize=7.5)
    axs[0].plot(nn.RMSE_iq, nn.RMSE_id, marker="*", ms=12, color=RED, ls="", label="NN weights")
    axs[0].set_xlabel(r"RMSE of $i_q$ (A)")
    axs[0].set_ylabel(r"RMSE of $i_d$ (A)")
    axs[0].set_ylim(38, 86)
    axs[0].set_xlim(16.4, 23.8)
    axs[0].legend()
    a = pd.read_csv(os.path.join(TAB, "check_nn_vs_fixed_ratio_all.csv"))
    p = a.pivot(index="sample", columns="controller")
    for name, col, mk, lab in [("rho=0.1", BROWN, "s", r"best fixed pair, $\rho=0.1$"), ("rho = NN mean", GREEN, "o", rf"$\rho={eq.rho:.3f}$ (mean NN output)")]:
        axs[1].plot(p["RMSE_iq"]["NN"] - p["RMSE_iq"][name], p["RMSE_id"]["NN"] - p["RMSE_id"][name], ls="", marker=mk, ms=4, color=col, label=lab)
    axs[1].axhline(0, color="k", lw=0.7)
    axs[1].axvline(0, color="k", lw=0.7)
    axs[1].set_xlabel(r"$\Delta$RMSE of $i_q$, NN $-$ fixed (A)")
    axs[1].set_ylabel(r"$\Delta$RMSE of $i_d$, NN $-$ fixed (A)")
    axs[1].legend(loc="upper right")
    for k, ax in enumerate(axs):
        label(ax, k)
    fig.tight_layout()
    save(fig, "fig_nn_ratio")


MET = [("PI-SVPWM", "PI-SVPWM", BLUE, "-"), ("PI-DPWM1", "PI-DPWM1", GREEN, "--"), ("PI-DPWM-I", "PI-DPWM-I", CYAN, "-"),
       ("FCS-MPCC (Ts = 10 us)", r"FCS-MPCC ($\lambda_{sw}$)", ORANGE, "-"), ("FCS-MPCC (Ts, lam_sw)", r"FCS-MPCC ($T_s,\lambda_{sw}$)", RED, "-"),
       ("FCS-MPCC (Ts, lam_sw, rho)", r"FCS-MPCC ($T_s,\lambda_{sw},\rho$)", PURPLE, "--")]


def pareto():
    sw = pd.read_csv(os.path.join(TAB, "Table16f_scheduled_frontier_sweep.csv"))
    t = pd.read_csv(os.path.join(TAB, "Table16_ripple_constrained_WLTC.csv"))
    t = t[t.kind.str.startswith("scheduled, ideal")]
    fig, ax = plt.subplots(figsize=(5.0, 3.5))
    for m, name, c, ls in MET:
        g = sw[sw.method == m].sort_values("limit_Nm")
        ax.plot(g.ripple_mean_Nm, g.loss_Wh_per_km, color=c, ls=ls, label=name)
        for lk, mk in (("abs3", "o"), ("abs1", "s"), ("rel5", "^")):
            x = t[(t.method == m) & (t.limit == lk)].iloc[0]
            ax.plot(x.ripple_mean_Nm, x.loss_Wh_per_km, mk, ms=5.5, mfc=c, mec="k", mew=0.6, zorder=5)
    h, _ = ax.get_legend_handles_labels()
    h += [Line2D([], [], marker=mk, ls="", mfc="0.75", mec="k", ms=5.5, label=lb) for mk, lb in
          (("o", "limit 12.9 N m"), ("s", "limit 4.3 N m"), ("^", r"limit max(5 % of $T^*$, 3 N m)"))]
    ax.legend(handles=h, loc="upper right")
    ax.set_xlabel(r"Cycle-mean torque ripple $\bar T_\mathrm{rms}$ (N m)")
    ax.set_ylabel("WLTC drive loss with iron (Wh/km)")
    fig.tight_layout()
    save(fig, "fig_pareto")


def schedule_components():
    """Cu, inverter, fundamental and harmonic iron part of the ideal schedules of Table 6."""
    m = pd.read_csv(os.path.join(TAB, "vsf_maps_seed_mean.csv"))
    rg, tg = np.sort(m.rpm.unique()), np.sort(m.torque.unique())
    ids = [(s["family"], s["label"]) for s in vsf.settings_list()]
    ev = vsf.WltcEval(CFG, rg, tg)
    ser = vsf.setting_series(ev, m, ids)
    m["P_inv"], m["P_fund"] = m.P_cond + m.P_sw, m.P_fe - m.P_fe_harm
    comp = {}
    for col in ("P_cu", "P_cond", "P_sw", "P_fund", "P_fe_harm"):
        comp[col] = np.array([ev.series(vsf.to_grid(m[(m.family == f) & (m.label == l)], col, rg, tg)) for f, l in ids])
    rows = []
    for lk in ("abs3", "abs1", "rel5"):
        for name, fams in vsf.METHODS.items():
            _, k = vsf.eval_pointwise(ev, ser, [i for i, (f, _) in enumerate(ids) if f in fams], LIMITS[lk][1])
            n = np.arange(k.size)
            rows.append(dict(limit=lk, method=name, **{c: v[k, n][ev.moving].sum() / 3600 / ev.dist for c, v in comp.items()}))
    d = pd.DataFrame(rows)
    d["total"] = d[list(comp)].sum(axis=1)
    d.round(4).to_csv(os.path.join(TAB, "schedule_loss_components.csv"), index=False)
    return d


def breakdown():
    d = schedule_components()
    fig, axs = plt.subplots(1, 3, figsize=(W2, 2.9), sharey=True)
    names = ["PI-SVPWM VSF", "PI-DPWM-I VSF", "FCS (Ts, lam_sw) sched", "FCS (Ts, lam_sw, rho) sched"]
    short = ["PI-SVPWM", "PI-DPWM-I", "FCS\n" + r"$(T_s,\lambda_{sw})$", "FCS\n" + r"$(T_s,\lambda_{sw},\rho)$"]
    parts = [("P_cu", "copper", "#3b6fb6", ""), ("P_cond", "inverter, conduction", "#8fb8de", "//"), ("P_sw", "inverter, switching", ORANGE, ""),
             ("P_fund", "iron, fundamental", "#6a994e", ""), ("P_fe_harm", "iron, PWM harmonics", "#bc4749", "\\\\")]
    for k, (ax, lk, tt) in enumerate(zip(axs, ("abs3", "abs1", "rel5"), ("12.9 N m", "4.3 N m", r"max(5 % of $T^*$, 3 N m)"))):
        g = d[d.limit == lk].set_index("method").loc[names]
        b = np.zeros(4)
        for col, lb, c, ht in parts:
            ax.bar(range(4), g[col], bottom=b, color=c, hatch=ht, edgecolor="white", linewidth=0.4, width=0.68, label=lb, zorder=3)
            b += g[col].values
        for i, v in enumerate(b):
            ax.text(i, v + 0.15, f"{v:.2f}", ha="center", fontsize=7.5)
        ax.set_xticks(range(4), short, fontsize=6.5)
        ax.grid(axis="x", visible=False)
        ax.set_ylim(0, 13)
        ax.set_title(f"({'abc'[k]}) {tt}", fontsize=9)
    axs[0].set_ylabel("WLTC drive loss (Wh/km)")
    fig.legend(*axs[0].get_legend_handles_labels(), ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.05), frameon=False, columnspacing=1.0)
    fig.tight_layout()
    save(fig, "fig_breakdown")


# ---------------------------------------------------------------- Supplementary Material
def s1_step():
    fig, axs = plt.subplots(5, 1, figsize=(5.0, 6.6), sharex=True, sharey=True)
    for k, (ax, (_, key, name, c, _)) in enumerate(zip(axs, FIVE)):
        r = raw("S1", key)
        f, lg = r["fine"], r["log"]
        w = (f[:, core.FT] >= 0.02) & (f[:, core.FT] <= 0.045)
        ax.plot(1e3 * f[w, core.FT], f[w, core.FIQ], color=c, lw=0.8, label=r"$i_q$")
        ax.plot(1e3 * lg[:, core.LT], lg[:, core.LIQREF], "k--", lw=1.0, label=r"$i_q^*$")
        ax.set_xlim(20, 45)
        ax.set_ylabel(r"$i_q$ (A)")
        ax.legend(loc="lower right", ncol=2, title=name, title_fontsize=7.5)
        label(ax, k)
    axs[-1].set_xlabel("Time (ms)")
    fig.tight_layout(h_pad=0.2)
    save(fig, "figS_step")


def s23_vehicle():
    fig, axs = plt.subplots(3, 2, figsize=(W2, 5.2), sharex="col")
    for j, tag in enumerate(("S2", "S3")):
        for _, key, name, c, ls in FIVE:
            r = raw(tag, key)
            f = r["fine"]
            t = f[:, core.FT]
            n = int(round(1e-3 / (t[1] - t[0])))
            avg = lambda x: np.convolve(x, np.ones(n) / n, "valid")[::n]
            ts = t[n - 1:][::n]
            axs[0, j].plot(t[::n], f[::n, core.FW] * 30 / np.pi, color=c, ls=ls, lw=1.2, label=name)
            axs[1, j].plot(ts, avg(f[:, core.FIQ]), color=c, ls=ls, lw=1.0)
            axs[2, j].plot(ts, avg(f[:, core.FTE]), color=c, ls=ls, lw=1.0)
        lg = raw(tag, "PI-SVPWM")["log"]
        axs[0, j].plot(lg[:, core.LT], lg[:, core.LWREF] * 30 / np.pi, "k-.", lw=0.9, label="reference")
        axs[0, j].set_title("road-grade step" if j == 0 else "speed step", fontsize=9)
        axs[2, j].set_xlabel("Time (s)")
    for ax, yl in zip(axs[:, 0], ("Speed (rpm)", r"$i_q$, 1-ms mean (A)", r"$T_e$, 1-ms mean (N m)")):
        ax.set_ylabel(yl)
    for k, ax in enumerate(axs.flat):
        label(ax, k)
    fig.legend(*axs[0, 0].get_legend_handles_labels(), ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.06), frameon=False)
    fig.tight_layout()
    save(fig, "figS_vehicle")


def s4_torque():
    fig, axs = plt.subplots(2, 1, figsize=(5.0, 3.8), sharex=True, sharey=True)
    for k, group in enumerate((FIVE[:2], FIVE[2:])):
        for _, key, name, c, ls in group:
            f = raw("S4", key)["fine"]
            w = (f[:, core.FT] >= 0.05) & (f[:, core.FT] < 0.054)
            axs[k].plot(1e3 * (f[w, core.FT] - 0.05), f[w, core.FTE], color=c, ls=ls, lw=1.2, label=name)
        axs[k].set_ylabel(r"$T_e$ (N m)")
        axs[k].legend(loc="upper right", ncol=3)
        label(axs[k], k)
    axs[0].set_ylim(165, 250)
    axs[1].set_xlabel("Time (ms)")
    fig.tight_layout()
    save(fig, "figS_torque")


def nn_output():
    lg = raw("S1", "AI-FCS-MPCC_paper")["log"]
    fig, axs = plt.subplots(2, 1, figsize=(5.0, 3.2), sharex=True)
    t = 1e3 * lg[:, core.LT]
    axs[0].plot(t, lg[:, core.LLD], color=BLUE, label=r"$\lambda_d$")
    axs[0].plot(t, lg[:, core.LLQ], color=RED, label=r"$\lambda_q$")
    axs[0].set_ylabel("Weight")
    axs[1].plot(t, lg[:, core.LLD] / lg[:, core.LLQ], color="k", label=r"$\rho=\lambda_d/\lambda_q$")
    axs[1].set_ylabel(r"$\rho$")
    axs[1].set_xlabel("Time (ms)")
    for k, ax in enumerate(axs):
        ax.legend()
        label(ax, k)
    fig.tight_layout()
    save(fig, "figS_nn")


def wltc_demand():
    d = wltc.demand(CFG)
    fig, axs = plt.subplots(2, 1, figsize=(5.0, 3.2), sharex=True)
    axs[0].plot(3.6 * d["v"], color=BLUE, lw=1.0)
    axs[0].set_ylabel("Speed (km/h)")
    axs[1].plot(d["T"], color=RED, lw=0.8)
    axs[1].set_ylabel("Motor torque (N m)")
    axs[1].set_xlabel("Time (s)")
    for k, ax in enumerate(axs):
        label(ax, k)
    fig.tight_layout()
    save(fig, "figS_wltc")


def loss_vs_fsw():
    d = pd.read_csv(os.path.join(TAB, "Table11b_fsw_total_loss.csv"))
    fig, axs = plt.subplots(1, 2, figsize=(W2, 3.0))
    fam = [("PI-SVPWM (carrier sweep)", r"PI-SVPWM ($f_c$ swept)", BLUE, "o"), ("FCS-MPCC lam_sw=0 (Ts sweep)", r"FCS-MPCC, $\lambda_{sw}=0$ ($T_s$ swept)", ORANGE, "s"),
           ("FCS-MPCC Ts=10us (lam_sw sweep)", r"FCS-MPCC, $T_s=10$ µs ($\lambda_{sw}$ swept)", RED, "^")]
    for k, (ax, (n, tq)) in enumerate(zip(axs, ((1500, 200), (3000, 30)))):
        for key, name, c, mk in fam:
            g = d[(d.rpm == n) & (d.torque == tq) & (d.family == key)].sort_values("f_sw_Hz")
            ax.plot(g.f_sw_Hz / 1e3, g.P_total, color=c, marker=mk, ms=4, label=name)
            ax.plot(g.f_sw_Hz / 1e3, g.P_noiron, color=c, ls="--", lw=1.0)
            b = g.loc[g.P_total.idxmin()]
            ax.plot(b.f_sw_Hz / 1e3, b.P_total, "k*", ms=9, zorder=6)
        log_x(ax, [1, 2, 5, 10, 20, 40])
        ax.set_xlabel("Average device switching frequency (kHz)")
        ax.set_title(f"({'ab'[k]}) {n} rpm, {tq} N m", fontsize=9)
    axs[0].set_ylabel("Drive loss (W)")
    h, _ = axs[0].get_legend_handles_labels()
    h += [Line2D([], [], color="0.3", label="with stator iron loss"), Line2D([], [], color="0.3", ls="--", lw=1, label="copper + inverter only"),
          Line2D([], [], color="k", marker="*", ls="", ms=9, label="minimum, with iron")]
    fig.legend(handles=h, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.12), frameon=False)
    fig.tight_layout()
    save(fig, "figS_loss_fsw")


def efficiency():
    fig, axs = plt.subplots(1, 2, figsize=(W2, 2.9), sharey=True)
    n = np.linspace(200, 9500, 80)
    for k, (ax, key, name) in enumerate(zip(axs, ("PI-DPWM-I_3.6_kHz", "FCS-MPCC_best_fixed_lam_sw"), ("PI-DPWM-I, 3.6 kHz", r"FCS-MPCC, $\lambda_{sw}=1000$, $T_s=10$ µs"))):
        d = pd.read_csv(os.path.join(TAB, "lossmap_all_controllers.csv"))
        g = d[d.controller == key.replace("_", " ").replace("lam sw", "lam_sw")].copy()
        g["eta"] = 100 * g.P_mech / (g.P_mech + g.P_cu + g.P_cond + g.P_sw + g.P_fe)
        Z = g.pivot(index="torque", columns="rpm", values="eta")
        cs = ax.contourf(Z.columns, Z.index, np.ma.masked_invalid(Z.values), levels=np.arange(60, 101, 2.5), cmap="viridis", extend="min")
        cl = ax.contour(Z.columns, Z.index, np.ma.masked_invalid(Z.values), levels=[80, 90, 95], colors="w", linewidths=0.8)
        ax.clabel(cl, fmt="%d %%", fontsize=7)
        ax.plot(n, [params.max_torque(CFG, x) for x in n], "k-", label="torque limit")
        ax.set_xlabel("Speed (rpm)")
        ax.set_title(f"({'ab'[k]}) {name}", fontsize=9)
        ax.legend(loc="upper right")
    axs[0].set_ylabel("Torque (N m)")
    fig.colorbar(cs, ax=axs, label="Shaft power / (shaft power + modelled loss) (%)", pad=0.02)
    save(fig, "figS_efficiency")


if __name__ == "__main__":
    for f in (matched_frequency, nn_vs_ratio, pareto, breakdown, s1_step, s23_vehicle, s4_torque, nn_output, wltc_demand, loss_vs_fsw, efficiency):
        f()
