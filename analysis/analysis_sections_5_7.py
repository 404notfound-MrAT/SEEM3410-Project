"""SEEM3410 project - analysis for Sections 5, 6 and 7.
Input : results.csv (columns: Replication_ID, Design_Point, Baristas, Machines,
        Mean_Wq, Mean_Lq, Utilization_Barista, Utilization_Machine)
Output: printed tables + interaction_plot.png
Usage : python analysis_sections_5_7.py results.csv
"""
import sys
import numpy as np, pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

df = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else "results.csv")
R = df.Replication_ID.nunique()
T = stats.t.ppf(0.975, R - 1)

def ci(x):
    """mean and 95% t-CI of a per-replication series"""
    x = np.asarray(x); m = x.mean(); h = T * x.std(ddof=1) / np.sqrt(len(x))
    return m, m - h, m + h

def wide(col):
    return df.pivot(index="Replication_ID", columns="Design_Point", values=col)

# ---------- Section 5.1: design-point means + 95% CI (Table 5.1) ----------
print("== Table 5.1 ==")
for col in ["Mean_Wq", "Mean_Lq", "Utilization_Barista", "Utilization_Machine"]:
    for d in ["(1)", "a", "b", "ab"]:
        m, lo, hi = ci(wide(col)[d])
        print(f"{col:20s} {d:4s} {m:8.4f} [{lo:8.4f}, {hi:8.4f}]")

# ---------- Section 5.2: factorial effects, computed per replication (CRN pairing) ----------
print("\n== Effects on Mean_Wq (Table 5.2) ==")
W = wide("Mean_Wq"); y1, a, b, ab = W["(1)"], W["a"], W["b"], W["ab"]
effects = {
    "A|B-  (add barista, m=1)": a - y1,
    "A|B+  (add barista, m=2)": ab - b,
    "B|A-  (add machine, c=2)": b - y1,
    "B|A+  (add machine, c=3)": ab - a,
    "E_A  (main)":              ((a - y1) + (ab - b)) / 2,
    "E_B  (main)":              ((b - y1) + (ab - a)) / 2,
    "E_AB (interaction)":       ((ab - b) - (a - y1)) / 2,
    "-2*E_AB (gap vs additive)": -((ab - b) - (a - y1)),
}
for name, e in effects.items():
    m, lo, hi = ci(e); p = stats.ttest_1samp(e, 0).pvalue
    print(f"{name:28s} {m:8.3f} [{lo:8.3f}, {hi:8.3f}]  p={p:.3g}")

# ---------- Section 7: ab vs baseline, paired difference ----------
print("\n== ab vs baseline (1), paired ==")
for col in ["Mean_Wq", "Mean_Lq"]:
    w = wide(col); d = w["ab"] - w["(1)"]; m, lo, hi = ci(d)
    print(f"{col}: diff {m:.2f} [{lo:.2f}, {hi:.2f}], relative {m / w['(1)'].mean() * 100:.1f}%")

# ---------- Section 6: capacity-scaling approximation k* = 1/rho ----------
print("\n== k* = 1/rho (Section 6) ==")
for d in ["(1)", "a", "b", "ab"]:
    rb, rm = wide("Utilization_Barista")[d].mean(), wide("Utilization_Machine")[d].mean()
    print(f"{d:4s} k*_barista={1/rb:.2f}  k*_machine={1/rm:.2f}")
m, lo, hi = ci(wide("Utilization_Machine")["ab"])
print(f"ab machine k* 95% range: [{1/hi:.2f}, {1/lo:.2f}]   (limits reversed)")

# ---------- Figure 5.1: interaction plots ----------
def panel(ax, col, ylabel, scale=1.0):
    w = wide(col) * scale
    for m_, style, cols in [(1, "o--", ("(1)", "a")), (2, "s-", ("b", "ab"))]:
        stats_ = [ci(w[c]) for c in cols]
        ax.errorbar([2, 3], [s[0] for s in stats_], yerr=[(s[2] - s[1]) / 2 for s in stats_],
                    fmt=style, capsize=4, label=f"m = {m_} machine(s)")
    ax.set_xticks([2, 3]); ax.set_xlabel("Number of baristas (c)")
    ax.set_ylabel(ylabel); ax.grid(alpha=.3); ax.legend()

fig, axes = plt.subplots(1, 2, figsize=(10, 4))
panel(axes[0], "Mean_Wq", "Mean W_q (min)"); axes[0].set_title("Interaction plot: waiting time")
panel(axes[1], "Utilization_Barista", "Barista utilization (%)", 100)
axes[1].set_title("Interaction plot: barista utilization")
plt.tight_layout(); plt.savefig("interaction_plot.png", dpi=200)
print("\nSaved interaction_plot.png")
