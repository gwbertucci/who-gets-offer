"""First look at X5 RetailHero: arms, outcome, client fields, and the effect by age, gender, spend, receipts and recency.

It covers all the clients. It was read in November, before they were split in two in December, so the later test of a
recency rule is not a fully clean one. Needs eda/x5_purchase_summary.csv, from x5_purchases_summary.py.
"""
import pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / "data/raw/x5"
pd.set_option("display.width", 200)
tr = pd.read_csv(D / "uplift_train.csv.gz"); cl = pd.read_csv(D / "clients.csv.gz")
print("train", tr.shape, list(tr.columns)); print("clients", cl.shape, list(cl.columns))
df = tr.merge(cl, on="client_id", how="left")

print("\n== Arms and outcome")
g = df.groupby("treatment_flg")["target"]
print(pd.DataFrame({"n": g.size(), "target_rate": g.mean()}).round(4).to_string())
p1, p0 = g.mean()[1], g.mean()[0]; n1, n0 = g.size()[1], g.size()[0]
se = np.sqrt(p1 * (1 - p1) / n1 + p0 * (1 - p0) / n0)
print(f"ATE {p1-p0:+.4f} [{p1-p0-1.96*se:+.4f}, {p1-p0+1.96*se:+.4f}], per 1,000: {1000*(p1-p0):+.1f}")

print("\n== Client fields")
print("age:", df.age.describe(percentiles=[.01, .05, .5, .95, .99]).round(1).to_dict())
print("age outside 14-100:", int(((df.age < 14) | (df.age > 100)).sum()))
print("gender:", df.gender.value_counts(dropna=False).to_dict())
for c in ["first_issue_date", "first_redeem_date"]:
    s = pd.to_datetime(df[c], errors="coerce")
    print(c, "min", s.min(), "max", s.max(), "missing", int(s.isna().sum()))
print("missing first_redeem by arm:", df.groupby("treatment_flg").first_redeem_date.apply(lambda s: round(s.isna().mean(), 4)).to_dict())

print("\n== Balance")
df["age_ok"] = df.age.where(df.age.between(14, 100))
print(df.groupby("treatment_flg")[["age_ok"]].mean().round(2).to_string())
print(pd.crosstab(df.gender, df.treatment_flg, normalize="columns").round(3).to_string())

print("\n== Uplift by age band and gender (per 1,000)")
df["age_band"] = pd.cut(df.age_ok, [13, 25, 35, 45, 55, 65, 100])
for seg in ["age_band", "gender"]:
    t = df.groupby([seg, "treatment_flg"], observed=True).target.agg(["mean", "size"]).unstack()
    t["uplift_per1k"] = 1000 * (t[("mean", 1)] - t[("mean", 0)])
    print(t.round(4).to_string())

p = pd.read_csv(ROOT / "eda/x5_purchase_summary.csv", parse_dates=["last"])
df = df.merge(p, on="client_id")
df["days_since_last"] = (pd.Timestamp("2019-03-19") - df["last"]).dt.days
for v, q in (("spend", 5), ("n_tx", 5), ("days_since_last", 4)):
    df["b"] = pd.qcut(df[v], q, duplicates="drop")
    t = df.groupby(["b", "treatment_flg"], observed=True).target.agg(["mean", "size"]).unstack()
    m, n = t["mean"], t["size"]
    t["uplift_per1k"] = 1000 * (m[1] - m[0])
    t["ci_halfwidth_per1k"] = 1960 * np.sqrt((m * (1 - m) / n).sum(axis=1))
    print(f"\n== Uplift by {v} quintile/quartile"); print(t.round(3).to_string())
