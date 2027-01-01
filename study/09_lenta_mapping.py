"""Lenta: candidate stand-ins for the two inputs of the X5 rules (how recently the client bought, how often they shop).

Pre-campaign columns and the arm flag only. The outcome column (response_att) is never loaded.
"""
import pathlib
import numpy as np, pandas as pd
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "data/raw/lenta/lenta_dataset.csv.gz"
pd.set_option("display.width", 220)
head = pd.read_csv(SRC, nrows=0).columns
use = ["group", "food_share_15d", "promo_share_15d", "mean_discount_depth_15d", "food_share_1m", "k_var_cheque_15d", "k_var_days_between_visits_15d",
       "k_var_days_between_visits_1m", "k_var_days_between_visits_3m", "crazy_purchases_cheque_count_1m", "crazy_purchases_cheque_count_12m", "months_from_register"]
use += [c for c in head if c.startswith("cheque_count_")]
assert "response_att" not in use
d = pd.read_csv(SRC, usecols=use)
n = len(d)

print("== 1. Arms")
cnt = d.group.value_counts()
print(cnt.to_dict(), "| share test", round(cnt["test"] / n, 4), "| sample ratio test against 75/25: p =", round(stats.chisquare(cnt[["test", "control"]].values, [0.75 * n, 0.25 * n]).pvalue, 3))

print("\n== 2. Recency: was there a purchase in the last 15 days?")
flags = {c: d[c] > 0 for c in ("food_share_15d", "promo_share_15d", "mean_discount_depth_15d")}
a15 = flags["food_share_15d"] | flags["promo_share_15d"] | flags["mean_discount_depth_15d"]
a1m = d.food_share_1m > 0
has3m = d.cheque_count_3m_g25.notna()
print("share positive:", {k: round(v.mean(), 3) for k, v in flags.items()}, "| any of the three:", round(a15.mean(), 3), "| food_share_1m > 0:", round(a1m.mean(), 3), "| 3-month receipt counts present:", round(has3m.mean(), 3))
print("consistency: active in 1m given active in 15d:", round(a1m[a15].mean(), 4), "| 3m counts present given active in 15d:", round(has3m[a15].mean(), 4), "| active in 15d given 3m counts missing:", round(a15[~has3m].mean(), 4))
state = lambda s: np.where(s.isna(), "missing", np.where(s > 0, "positive", "zero"))
for c in ("k_var_cheque_15d", "k_var_days_between_visits_15d", "k_var_days_between_visits_1m", "k_var_days_between_visits_3m"):
    print(f"{c} by 15-day activity (share of all clients):"); print(pd.crosstab(state(d[c]), np.where(a15, "active 15d", "not active 15d"), normalize="all").round(3).to_string())

print("\n== 3. Frequency: receipts per client (counts are per product group, so the largest group count is a floor on receipts)")
freq = {}
for w in ("3m", "6m", "12m"):
    cc = [c for c in d.columns if c.startswith(f"cheque_count_{w}_")]
    freq[f"max_{w}"] = d[cc].max(axis=1).fillna(0); freq[f"sum_{w}"] = d[cc].sum(axis=1)
f = pd.DataFrame(freq)
print(f.describe(percentiles=[.25, .5, .75, .9]).round(1).T.to_string())
print("Spearman correlations:"); print(f.corr(method="spearman").round(2).to_string())
print("share above the median:", {c: round((f[c] > f[c].median()).mean(), 3) for c in f})

print("\n== 4. Shares of the four cells, for each frequency stand-in cut at its median (X5 training half: away & few 33%, away & many 13%, recent & few 18%, recent & many 36%)")
rows = []
for c in f:
    many = f[c] > f[c].median()
    rows.append({"frequency stand-in": c, "median": f[c].median(), "not recent & few": (~a15 & ~many).mean(), "not recent & many": (~a15 & many).mean(), "recent & few": (a15 & ~many).mean(), "recent & many": (a15 & many).mean()})
print(pd.DataFrame(rows).round(3).to_string(index=False))
print("visits in the last 15 days uneven enough to give a positive k_var_days_between_visits_15d (three or more visits):", round((d.k_var_days_between_visits_15d > 0).mean(), 3))

print("\n== 5. Balance of the stand-ins between arms (share or mean in test, in control)")
chk = pd.DataFrame({"active 15d": a15.astype(float), "max_6m": f.max_6m, "sum_6m": f.sum_6m, "max_12m": f.max_12m, "months_from_register": d.months_from_register})
m = chk.groupby(d.group).mean().T
t, c = chk[d.group == "test"], chk[d.group == "control"]
m["z"] = (t.mean() - c.mean()) / np.sqrt(t.var() / t.count() + c.var() / c.count())
print(m.round(4).to_string())
