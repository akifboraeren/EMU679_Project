"""Figures like Fig. 2 and 3 of the paper from results/exp1*/raw.csv.

  python src/plot_exp1.py results/exp1
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

d = sys.argv[1] if len(sys.argv) > 1 else "results/exp1"
df = pd.read_csv(os.path.join(d, "raw.csv"))
bad = df[df.status.astype(str).str.startswith("FAILED")]
if len(bad):
    print("FAILED runs:\n", bad[["N", "rep", "method", "status"]].to_string())
df = df[~df.status.astype(str).str.startswith("FAILED")]
style = {"G2": ("tab:blue", "--", "s"), "IP2": ("tab:blue", "-", "o"),
         "G4": ("tab:red", "--", "s"), "IP4": ("tab:red", "-", "o")}
Ns = sorted(df.N.unique())

summary = df.groupby(["method", "N"]).agg(
    runs=("rep", "count"), perf_train=("perf_train", "mean"), perf_test=("perf_test", "mean"),
    median_time=("time", "median"), max_time=("time", "max"),
    mean_gap=("gap", "mean"), max_gap=("gap", "max"),
    excl_train=("n_excl_train", "sum"), excl_test=("n_excl_test", "sum")).reset_index()
ip = df[df.method.str.startswith("IP")]
hit = ip.assign(limit=ip.status.astype(str) != "2").groupby(["method", "N"]).limit.sum().rename("hit_limit")
summary = summary.merge(hit.reset_index(), how="left", on=["method", "N"])
summary.to_csv(os.path.join(d, "summary.csv"), index=False)
print(summary.to_string(index=False))

fig, ax = plt.subplots(1, 2, figsize=(10, 4), sharey=False)
for i, col in enumerate(["perf_train", "perf_test"]):
    for m, (cl, ls, mk) in style.items():
        s = summary[summary.method == m]
        ax[i].plot(s.N, 100 * s[col], color=cl, ls=ls, marker=mk, label=m)
    ax[i].set(xlabel="training scenarios N", ylabel="average performance (%)",
              title=f"({'a' if i == 0 else 'b'}) {'training' if i == 0 else 'test'}",
              xticks=Ns)
    ax[i].grid(alpha=.3)
ax[0].legend()
fig.tight_layout()
fig.savefig(os.path.join(d, "fig2_performance.png"), dpi=150)

fig, ax = plt.subplots(figsize=(5.5, 4))
for m, (cl, ls, mk) in style.items():
    s = summary[summary.method == m]
    ax.plot(s.N, s.median_time, color=cl, ls=ls, marker=mk, label=m)
ax.set(yscale="log", xlabel="training scenarios N", ylabel="median time (s)", xticks=Ns)
ax.grid(alpha=.3, which="both")
ax.legend()
fig.tight_layout()
fig.savefig(os.path.join(d, "fig3_time.png"), dpi=150)

fig, ax = plt.subplots(figsize=(5.5, 4))
for m in ["IP2", "IP4"]:
    s = summary[summary.method == m]
    ax.plot(s.N, 100 * s.mean_gap, marker="o", label=f"{m} mean gap")
ax.set(xlabel="training scenarios N", ylabel="Gurobi MIP gap at stop (%)", xticks=Ns)
ax.grid(alpha=.3)
ax.legend()
fig.tight_layout()
fig.savefig(os.path.join(d, "fig_gap.png"), dpi=150)
print("saved figures to", d)
