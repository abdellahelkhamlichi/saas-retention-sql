"""Figures from the SQL results."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter

NAVY, TEAL, GOLD, RED, BG = "#14213d", "#1f8a8a", "#d4a017", "#c0392b", "#f7f8fa"
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG,
                     "font.size": 11, "axes.edgecolor": "#8893a4",
                     "axes.labelcolor": NAVY, "text.color": NAVY,
                     "xtick.color": NAVY, "ytick.color": NAVY,
                     "axes.spines.top": False, "axes.spines.right": False})
cmap = LinearSegmentedColormap.from_list("t", ["#f7f8fa", "#a8d5d5", TEAL, NAVY])

# --- cohort retention heatmap ------------------------------------------------
c = pd.read_csv("outputs/cohort_retention.csv")
piv = c.pivot(index="signup_month", columns="tenure_month", values="retained_pct")
piv = piv.loc[:, piv.columns <= 18]
fig, ax = plt.subplots(figsize=(11.5, 7.2))
im = ax.imshow(piv.values, cmap=cmap, vmin=0, vmax=100, aspect="auto")
ax.set_xticks(range(len(piv.columns)), piv.columns)
ax.set_yticks(range(len(piv.index)), [m[:7] for m in piv.index], fontsize=9)
for i in range(piv.shape[0]):
    for j in range(piv.shape[1]):
        v = piv.values[i, j]
        if not np.isnan(v):
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7.6,
                    color="white" if v > 55 else NAVY)
ax.set_xlabel("Months since signup")
ax.set_ylabel("Signup cohort")
ax.set_title("Logo retention by cohort (%)\nempty cells to the right are months "
             "a cohort has not lived through yet, not zeros",
             loc="left", fontsize=13, pad=14)
fig.tight_layout(); fig.savefig("outputs/fig_cohort_heatmap.png", dpi=150)

# --- GRR vs NRR ---------------------------------------------------------------
r = pd.read_csv("outputs/revenue_retention.csv")
agg = r.groupby("tenure_month")[["grr_pct", "nrr_pct"]].mean()
agg = agg[agg.index <= 18]
fig, ax = plt.subplots(figsize=(8.6, 5.4))
ax.fill_between(agg.index, agg.grr_pct, agg.nrr_pct, color=GOLD, alpha=0.28,
                label="filled by expansion")
ax.plot(agg.index, agg.nrr_pct, color=TEAL, lw=2.4, label="NRR (net)")
ax.plot(agg.index, agg.grr_pct, color=NAVY, lw=2.4, label="GRR (gross)")
ax.axhline(100, color="#8893a4", lw=1, ls="--")
ax.set_xlabel("Months since signup")
ax.set_ylabel("Revenue retention (%)")
ax.set_title("Gross and net revenue retention, averaged across cohorts\n"
             "the gap is expansion revenue, and it is the reason both get reported",
             loc="left", fontsize=12.5, pad=12)
ax.legend(frameon=False, fontsize=9.5)
fig.tight_layout(); fig.savefig("outputs/fig_grr_nrr.png", dpi=150)

# --- MRR bridge ----------------------------------------------------------------
m = pd.read_csv("outputs/mrr_movement.csv")
last = m.iloc[-1]
opening = last.closing_mrr - last.net_change_mrr
steps = [("Opening", opening, None, "#9bb0c9"),
         ("New", last.new_mrr, opening, TEAL),
         ("Expansion", last.expansion_mrr, opening + last.new_mrr, GOLD),
         ("Contraction", -last.contraction_mrr,
          opening + last.new_mrr + last.expansion_mrr, "#e08c7d"),
         ("Churned", -last.churned_mrr,
          opening + last.new_mrr + last.expansion_mrr - last.contraction_mrr, RED),
         ("Closing", last.closing_mrr, None, NAVY)]
lo = min(opening, last.closing_mrr) * 0.975
hi = (opening + last.new_mrr + last.expansion_mrr) * 1.012
fig, ax = plt.subplots(figsize=(9.6, 5.6))
for i, (label, val, base, col) in enumerate(steps):
    if base is None:
        ax.bar(i, val - lo, bottom=lo, color=col)
        ax.text(i, val + (hi - lo) * 0.015, f"\u20ac{val:,.0f}", ha="center",
                fontsize=10, weight="bold")
    else:
        ax.bar(i, val, bottom=base, color=col, width=0.62)
        top = base + max(val, 0)
        ax.text(i, top + (hi - lo) * 0.015,
                f"{'+' if val > 0 else '\u2212'}\u20ac{abs(val):,.0f}",
                ha="center", fontsize=10)
        ax.plot([i - 0.31, i + 0.31], [base + val, base + val], color="#8893a4",
                lw=0.9)
ax.set_ylim(lo, hi)
ax.set_xticks(range(len(steps)), [s[0] for s in steps])
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"\u20ac{v/1000:,.0f}k"))
ax.set_title(f"Where MRR moved in {last.month[:7]}\n"
             "new + expansion \u2212 contraction \u2212 churned = net change, and it balances exactly",
             loc="left", fontsize=12.5, pad=12)
ax.annotate(f"axis starts at \u20ac{lo/1000:,.0f}k, not zero",
            xy=(0.004, 0.015), xycoords="axes fraction", fontsize=8.6,
            color="#4a5768")
fig.tight_layout(); fig.savefig("outputs/fig_mrr_bridge.png", dpi=150)

# --- churn drivers ---------------------------------------------------------------
d = pd.read_csv("outputs/churn_drivers.csv")
order = ["tenure", "seats", "billing", "plan", "channel"]
d = d[d.dimension.isin(order)].copy()
d["label"] = d.segment + "   (" + d.dimension + ")"
d = d.sort_values("monthly_churn_pct")
fig, ax = plt.subplots(figsize=(8.8, 7.0))
colors = {"tenure": NAVY, "seats": TEAL, "billing": GOLD, "plan": "#6b7a8f",
          "channel": "#b9c3cf"}
ax.barh(d.label, d.monthly_churn_pct, color=[colors[x] for x in d.dimension])
for y, (v, n) in enumerate(zip(d.monthly_churn_pct, d.account_months_at_risk)):
    ax.text(v + 0.06, y, f"{v:.2f}%   n={n:,}", va="center", fontsize=8.6,
            color="#4a5768")
ax.set_xlabel("Monthly churn rate, per account-month at risk")
ax.set_xlim(0, d.monthly_churn_pct.max() * 1.35)
ax.set_title("Churn rate by segment\nexposure-adjusted, so cohorts observed for "
             "3 months and 18 months are comparable",
             loc="left", fontsize=12.5, pad=12)
fig.tight_layout(); fig.savefig("outputs/fig_churn_drivers.png", dpi=150)
print("figures written")
