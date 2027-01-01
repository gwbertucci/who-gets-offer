"""Are gender-'U' (unknown) clients less engaged? Pre-campaign behaviour, baseline purchase rate (control only), uplift."""
import pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
pd.set_option("display.width", 200)
tr = pd.read_csv(ROOT / "data/raw/x5/uplift_train.csv.gz")
cl = pd.read_csv(ROOT / "data/raw/x5/clients.csv.gz", parse_dates=["first_issue_date", "first_redeem_date"])
p = pd.read_csv(ROOT / "eda/x5_purchase_summary.csv", parse_dates=["first", "last"])
df = tr.merge(cl, on="client_id").merge(p, on="client_id")
END = pd.Timestamp("2019-03-19")
df["basket"] = df.spend / df.n_tx
df["days_since_last"] = (END - df["last"]).dt.days
df["tenure_months"] = (END - df.first_issue_date).dt.days / 30.4
df["age_junk"] = ~df.age.between(14, 100)
df["redeemed_before_campaign"] = df.first_redeem_date < END
df["one_visit"] = df.n_tx <= 2

print("== 1. Pre-campaign behaviour by gender (all clients; medians unless noted)")
g = df.groupby("gender")
print(pd.DataFrame({"n": g.size(), "share": g.size() / len(df),
    "tx_median": g.n_tx.median(), "spend_median": g.spend.median(), "basket_median": g.basket.median(),
    "days_since_last_median": g.days_since_last.median(), "stores_mean": g.stores.mean(),
    "tenure_months_median": g.tenure_months.median(), "share_<=2_tx": g.one_visit.mean(),
    "redeemed_points_before_%": 100 * g.redeemed_before_campaign.mean(), "age_junk_%": 100 * g.age_junk.mean()}).round(2).T.to_string())

print("\n== 2. Is U about when the card was issued? Share of U by issue year")
print(df.groupby(df.first_issue_date.dt.year).gender.apply(lambda s: round((s == "U").mean(), 3)).to_string())

print("\n== 3. Baseline purchase rate (control group only) and uplift, by gender")
rows = []
for gname, sub in df.groupby("gender"):
    c, t = sub[sub.treatment_flg == 0].target, sub[sub.treatment_flg == 1].target
    se = np.sqrt(c.var() / len(c) + t.var() / len(t))
    rows.append({"gender": gname, "control_rate": c.mean(), "uplift_per1k": 1000 * (t.mean() - c.mean()), "ci_per1k": 1960 * se})
print(pd.DataFrame(rows).round(3).to_string(index=False))

print("\n== 4. Same comparison holding activity fixed: control rate and uplift by gender within transaction-count quintile")
df["tx_q"] = pd.qcut(df.n_tx, 5, labels=["q1 fewest", "q2", "q3", "q4", "q5 most"])
t = df.groupby(["tx_q", "gender", "treatment_flg"], observed=True).target.mean().unstack()
t["uplift_per1k"] = 1000 * (t[1] - t[0])
print(t.rename(columns={0: "control_rate", 1: "treated_rate"}).round(3).unstack("gender").to_string())
print("\ngender mix within each quintile:")
print(pd.crosstab(df.tx_q, df.gender, normalize="index").round(3).to_string())
