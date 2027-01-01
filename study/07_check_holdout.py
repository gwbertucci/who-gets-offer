"""Independent check of the held-out scores (run after 06 holdout; the rules are not touched).

1. Recompute Rule A and B by a different route (group means table) and a bootstrap interval for the gaps.
2. Why send-to-everyone differs between halves: chance imbalance in recency between arms, and the
   estimate after reweighting each recency group to its share of all clients (post-stratification).
"""
import pathlib, sys
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "study"))
import rules_x5 as R

sp = pd.read_csv(ROOT / "splits/x5_split.csv")
d = pd.read_csv(ROOT / "data/raw/x5/uplift_train.csv.gz").merge(sp, on="client_id")
d = d.merge(pd.read_csv(ROOT / "eda/x5_purchase_summary.csv", parse_dates=["first", "last"]), on="client_id")
d["value"] = d.target * d.spend / d.n_tx
d["days"] = R.days_since_last(d)
d["A"] = np.where(R.rule_a(d), "kept", "dropped"); d["B"] = np.where(R.rule_b(d), "kept", "dropped")
h = d[d.part == "holdout"]

print("== 1a. Held-out half, group means table (SMS minus control)")
for rule in ("A", "B"):
    m = h.groupby([rule, "treatment_flg"])[["target", "value"]].mean().unstack()
    diff = pd.DataFrame({"buyers per 1,000": 1000 * (m[("target", 1)] - m[("target", 0)]), "rubles per SMS": m[("value", 1)] - m[("value", 0)]})
    print(f"Rule {rule}\n{diff.round(1).to_string()}\n  gap kept minus dropped: {(diff.loc['kept'] - diff.loc['dropped']).round(1).to_dict()}")

print("\n== 1b. Bootstrap intervals for the gap, 2,000 resamples within each group and arm")
rng = np.random.default_rng(20261208)
for rule in ("A", "B"):
    for col, scale, unit in (("value", 1, "rubles per SMS"), ("target", 1000, "buyers per 1,000 SMS")):
        cells = {(g, t): h.loc[(h[rule] == g) & (h.treatment_flg == t), col].to_numpy() for g in ("kept", "dropped") for t in (0, 1)}
        boot = {k: np.array([v[rng.integers(0, len(v), len(v))].mean() for _ in range(2000)]) for k, v in cells.items()}
        gap = (boot[("kept", 1)] - boot[("kept", 0)]) - (boot[("dropped", 1)] - boot[("dropped", 0)])
        lo, hi = np.percentile(gap, [2.5, 97.5])
        print(f"Rule {rule}, {unit:21s}: gap 95% interval {scale*lo:5.1f} to {scale*hi:5.1f} | share of resamples with gap <= 0: {(gap <= 0).mean():.3f}")

print("\n== 2. Send to everyone: raw difference versus recency-reweighted difference")
def eff(s, col):
    t, c = s.loc[s.treatment_flg == 1, col], s.loc[s.treatment_flg == 0, col]
    return t.mean() - c.mean(), np.sqrt(t.var() / len(t) + c.var() / len(c))
for part, s in (("train", d[d.part == "train"]), ("holdout", h), ("both", d)):
    recent = s.groupby("treatment_flg").apply(lambda x: (x.days <= 4).mean())
    line = f"{part:8s} share bought in last 4 days: SMS arm {recent[1]:.4f}, control {recent[0]:.4f} (difference {100*(recent[1]-recent[0]):+.2f} pp)"
    for col, scale, unit in (("target", 1000, "buyers/1,000"), ("value", 1, "rubles/SMS")):
        raw, se = eff(s, col)
        band = s.days.clip(upper=15)            # days 15 to 22 pooled: the last days hold too few clients to stand alone
        w = band.value_counts(normalize=True)
        parts = [(w[k],) + eff(s[band == k], col) for k in w.index]
        adj = sum(wk * e for wk, e, _ in parts); se_adj = np.sqrt(sum((wk * sk) ** 2 for wk, _, sk in parts))
        line += f"\n         {unit:13s} raw {scale*raw:5.1f} ± {scale*1.96*se:4.1f} | reweighted by day since last purchase {scale*adj:5.1f} ± {scale*1.96*se_adj:4.1f}"
    print(line)
