"""X5 decision shown for both SMS cases: a one-part message and a two-part message.

Held-out half only, locked rules. For each group of clients: the revenue one SMS brings, and the margin above which
sending it pays (price of the message divided by that revenue). Then profit per 1,000 clients at X5's reported margin.
Writes study/out/15_two_sms_cases.png.
"""
import pathlib, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "study"))
import rules_x5 as R

CASES = {"one part (2 rubles)": 2.0, "two parts (4 rubles)": 4.0}       # list price per part; at volume rates, 1.5 and 3
MARGIN = 0.241                                                           # X5's reported gross margin for 2018
sp = pd.read_csv(ROOT / "splits/x5_split.csv")
d = pd.read_csv(ROOT / "data/raw/x5/uplift_train.csv.gz").merge(sp[sp.part == "holdout"], on="client_id")
d = d.merge(pd.read_csv(ROOT / "eda/x5_purchase_summary.csv", parse_dates=["first", "last"]), on="client_id")
d["value"] = d.target * d.spend / d.n_tx
d["days"] = R.days_since_last(d)


def eff(s, col="value"):
    t, c = s.loc[s.treatment_flg == 1, col], s.loc[s.treatment_flg == 0, col]
    return t.mean() - c.mean(), np.sqrt(t.var() / len(t) + c.var() / len(c))


band = d.days.clip(upper=15); w = band.value_counts(normalize=True)
parts = [(w[k],) + eff(d[band == k]) for k in w.index]                   # everyone, reweighted by recency (see 07_check_holdout)
groups = {"everyone": (sum(a * e for a, e, _ in parts), np.sqrt(sum((a * s) ** 2 for a, _, s in parts)), 1.0)}
for name, fn, kept, dropped in (("A", R.rule_a, "away more than 4 days", "bought in the last 4 days"), ("B", R.rule_b, "all but recent and frequent", "recent and frequent")):
    keep = fn(d)
    groups[f"rule {name} keeps: {kept}"] = eff(d[keep]) + (keep.mean(),)
    groups[f"rule {name} drops: {dropped}"] = eff(d[~keep]) + ((~keep).mean(),)

print("== 1. Revenue one SMS brings, and the margin above which sending it pays (X5's reported margin: 24.1%)")
need = {}
for g, (r, se, share) in groups.items():
    txt = f"  {g:42s} {share:4.0%} of clients | rubles per SMS {r:5.1f} ± {1.96*se:4.1f}"
    for case, c in CASES.items():
        lo, hi = c / (r + 1.96 * se), (c / (r - 1.96 * se) if r - 1.96 * se > 0 else np.inf)
        need[(g, case)] = 100 * c / r
        txt += f" | {case}: margin above {100*c/r:3.0f}% ({100*lo:.0f}% to {'never' if np.isinf(hi) else f'{100*hi:.0f}%'})"
    print(txt)

print(f"\n== 2. Profit per 1,000 clients at a {MARGIN:.1%} margin, rubles (a rule's profit = everyone's profit + its gain)")
r_all = groups["everyone"][0]
for label, c in (("one part, volume rate (1.5)", 1.5), ("one part, list rate (2.0)", 2.0), ("two parts, volume rate (3.0)", 3.0), ("two parts, list rate (4.0)", 4.0)):
    base = 1000 * (MARGIN * r_all - c); txt = f"  {label:30s} everyone {base:+7,.0f}"
    for name in ("A", "B"):
        r, se, share = next(v for k, v in groups.items() if k.startswith(f"rule {name} drops"))
        g0, g1, g2 = (1000 * share * (c - MARGIN * x) for x in (r, r + 1.96 * se, r - 1.96 * se))
        txt += f" | rule {name} {base + g0:+7,.0f}, gain {g0:+6,.0f} ({g1:+6,.0f} to {g2:+6,.0f})"
    print(txt)

print("\n== 3. Best option on point estimates, by margin (rows) and message (columns); the lead over the next option is in rubles per 1,000 clients")
for m in (0.15, 0.20, MARGIN, 0.30, 0.35):
    txt = f"  margin {m:5.1%}"
    for case, c in CASES.items():
        opts = {"send to nobody": 0.0, "everyone": 1000 * (m * r_all - c)}
        for name in ("A", "B"):
            r, se, share = next(v for k, v in groups.items() if k.startswith(f"rule {name} drops"))
            opts[f"rule {name}"] = opts["everyone"] + 1000 * share * (c - m * r)
        rank = sorted(opts.items(), key=lambda kv: -kv[1])
        txt += f" | {case}: {rank[0][0]} ({rank[0][1]:+,.0f}; next {rank[1][0]}, {rank[0][1]-rank[1][1]:,.0f} behind)"
    print(txt)

BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
fig, ax = plt.subplots(figsize=(8.2, 3.6))
names = list(groups)[::-1]; y = np.arange(len(names))
for (case, c), color in zip(CASES.items(), (BLUE, ORANGE)):
    ax.scatter([min(need[(g, case)], 100) for g in names], y, s=70, color=color, label=case, zorder=3)
for i, g in enumerate(names):
    ax.plot([min(need[(g, k)], 100) for k in CASES], [i, i], color=GRID, linewidth=2, zorder=2)
ax.axvline(100 * MARGIN, color=MUTED, linewidth=1); ax.annotate("X5's reported margin, 24%", (100 * MARGIN, len(names) - 0.45), xytext=(5, 0), textcoords="offset points", color=MUTED, va="center")
ax.set_yticks(y); ax.set_yticklabels(names); ax.set_xlim(0, 100); ax.set_ylim(-0.6, len(names) - 0.1)
ax.set_xlabel("margin needed for an SMS to this group to pay (%)", color=MUTED)
ax.set_title("An SMS pays where the dot sits left of the retailer's margin", loc="left", fontsize=11, color=INK)
ax.grid(axis="x", color=GRID, linewidth=1); ax.set_axisbelow(True)
for s in ("top", "right", "left"):
    ax.spines[s].set_visible(False)
ax.spines["bottom"].set_color(GRID); ax.tick_params(colors=MUTED, length=0)
ax.legend(frameon=False, labelcolor=INK, loc="upper right")
fig.savefig(ROOT / "study/out/15_two_sms_cases.png", dpi=160, bbox_inches="tight")
