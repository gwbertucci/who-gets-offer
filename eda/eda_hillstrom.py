"""Basic profile of the Hillstrom email experiment: balance, outcomes by arm, effects, segments."""
import pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
df = pd.read_csv(ROOT / "data/raw/hillstrom/hillstorm_no_indices.csv.gz")
pd.set_option("display.width", 200)
print(df.shape); print(df.dtypes.to_string())
arm = "segment"
print("\n== Arms"); print(df[arm].value_counts().to_string())

print("\n== Balance (means by arm)")
num = df.select_dtypes("number").columns.drop(["visit", "conversion", "spend"], errors="ignore")
print(df.groupby(arm)[list(num)].mean().round(3).T.to_string())
for c in ["zip_code", "channel", "history_segment"]:
    if c in df: print(pd.crosstab(df[c], df[arm], normalize="columns").round(3).to_string())

print("\n== Outcomes by arm")
g = df.groupby(arm)
out = pd.DataFrame({"n": g.size(), "visit": g.visit.mean(), "conversion": g.conversion.mean(),
                    "spend_per_customer": g.spend.mean(), "spend_per_converter": g.apply(lambda x: x.spend[x.conversion == 1].mean(), include_groups=False)})
print(out.round(4).to_string())

def diff(a, b, col):
    x, y = df.loc[df[arm] == a, col], df.loc[df[arm] == b, col]
    d = x.mean() - y.mean(); se = np.sqrt(x.var() / len(x) + y.var() / len(y))
    return d, d - 1.96 * se, d + 1.96 * se
print("\n== Effects vs No E-Mail (diff, 95% CI)")
for a in ["Mens E-Mail", "Womens E-Mail"]:
    for col in ["visit", "conversion", "spend"]:
        d, lo, hi = diff(a, "No E-Mail", col)
        print(f"{a:14s} {col:10s} {d:+.4f} [{lo:+.4f}, {hi:+.4f}]  per 1,000: {1000*d:+.1f}")

print("\n== Spend distribution among converters")
s = df.spend[df.conversion == 1]
print(s.describe(percentiles=[.5, .75, .9, .95, .99]).round(1).to_string())
print("share of total spend from top 5% of converters:", round(s.sort_values().iloc[int(.95 * len(s)):].sum() / s.sum(), 3))

print("\n== Conversion uplift by segment (treated arm minus control, per 1,000 customers)")
for seg in ["mens", "womens", "newbie", "channel", "zip_code", "history_segment"]:
    rows = []
    for v, sub in df.groupby(seg):
        c = sub[sub[arm] == "No E-Mail"].conversion.mean()
        rows.append({seg: v, "n": len(sub), "ctrl_conv_per1k": 1000 * c,
                     "mens_uplift": 1000 * (sub[sub[arm] == "Mens E-Mail"].conversion.mean() - c),
                     "womens_uplift": 1000 * (sub[sub[arm] == "Womens E-Mail"].conversion.mean() - c)})
    print(pd.DataFrame(rows).round(1).to_string(index=False))
