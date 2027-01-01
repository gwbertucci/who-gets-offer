"""Does basket size shrink where uplift is high? Extra revenue per 1,000 SMS by activity band.

Value of an extra buyer = the mean pre-campaign basket of their band (rubles). Revenue, not margin.

This multiplies two averages, a shortcut that flatters the band with the most receipts. The last table does it buyer by
buyer, as every later script does. No rule and no score used the shortcut.
"""
import pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
pd.set_option("display.width", 200)
tr = pd.read_csv(ROOT / "data/raw/x5/uplift_train.csv.gz")
p = pd.read_csv(ROOT / "eda/x5_purchase_summary.csv", parse_dates=["first", "last"])
df = tr.merge(p, on="client_id")
df["basket"] = df.spend / df.n_tx
df["days_since_last"] = (pd.Timestamp("2019-03-19") - df["last"]).dt.days

def table(band_col, labels):
    rows = []
    for b, s in df.groupby(band_col, observed=True):
        c, t = s[s.treatment_flg == 0].target, s[s.treatment_flg == 1].target
        up = t.mean() - c.mean(); se = np.sqrt(c.var() / len(c) + t.var() / len(t))
        bk = s.basket.mean()
        rows.append({labels: str(b), "n": len(s), "basket_median": s.basket.median(), "basket_mean": bk,
                     "uplift_per1k": 1000 * up, "uplift_ci": 1960 * se,
                     "extra_revenue_per1k_sms": 1000 * up * bk, "revenue_ci": 1960 * se * bk})
    out = pd.DataFrame(rows)
    out["revenue_rank"] = out.extra_revenue_per1k_sms.rank(ascending=False).astype(int)
    out["uplift_rank"] = out.uplift_per1k.rank(ascending=False).astype(int)
    print(out.round(0).to_string(index=False))

for col, q, lab in [("n_tx", 5, "transactions band"), ("spend", 5, "spend band"), ("days_since_last", 4, "days since last")]:
    df["band"] = pd.qcut(df[col], q, duplicates="drop")
    print(f"\n== By {lab}"); table("band", lab)

all_up = df[df.treatment_flg == 1].target.mean() - df[df.treatment_flg == 0].target.mean()
print(f"\nSend to everyone: {1000*all_up:.1f} extra buyers and {1000*all_up*df.basket.mean():,.0f} rubles extra revenue per 1,000 SMS (mean basket {df.basket.mean():.0f})")
print("Correlation across clients, basket vs transactions:", round(df[["basket", "n_tx"]].corr(method="spearman").iloc[0, 1], 2))

print("\n== The same by transactions band, buyer by buyer: each buyer counts their own mean basket (added later, see the note at the top)")
df["value"], df["band"] = df.target * df.basket, pd.qcut(df.n_tx, 5)
for b, s in df.groupby("band", observed=True):
    t, c = s[s.treatment_flg == 1], s[s.treatment_flg == 0]
    print(f"{str(b):14s} rubles per SMS: shortcut {(t.target.mean() - c.target.mean()) * s.basket.mean():5.1f} | buyer by buyer {t.value.mean() - c.value.mean():5.1f}"
          f" ± {1.96 * np.sqrt(t.value.var() / len(t) + c.value.var() / len(c)):.1f}")
