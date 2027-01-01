"""Lenta: profile the columns known before the campaign, to map them onto the two inputs the X5 rules need.

The outcome column (response_att) is never loaded here. Only `group` (test / control) and pre-campaign features are read.
"""
import pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "data/raw/lenta/lenta_dataset.csv.gz"
OUTCOME = "response_att"
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 400)

cols = [c for c in pd.read_csv(SRC, nrows=0).columns if c != OUTCOME]
d = pd.read_csv(SRC, usecols=cols, dtype={c: "float32" for c in cols if c not in ("group", "gender")})
assert OUTCOME not in d.columns
print(f"{len(d):,} clients, {d.shape[1]} columns loaded (outcome not loaded)")
print("group:", d.group.value_counts().to_dict(), "| gender:", d.gender.value_counts(dropna=False).to_dict())

num = d.select_dtypes("number")
prof = pd.DataFrame({"missing": num.isna().mean(), "zero": (num == 0).mean(), "min": num.min(), "p25": num.quantile(.25), "median": num.median(),
                     "p75": num.quantile(.75), "p99": num.quantile(.99), "max": num.max()})
print("\n== Every numeric column: share missing, share zero, spread")
print(prof.round(3).to_string())

print("\n== Missing together? Share of clients by which 15-day columns are present")
d15 = [c for c in num.columns if "15d" in c]
pat = num[d15].notna()
print("15-day columns:", d15)
print(pat.sum(axis=1).value_counts(normalize=True).sort_index().round(4).to_string())
print("\ncorrelation of 'is present' flags among the 15-day columns (1.0 = always missing together)")
print(pat.astype(float).corr().round(2).to_string())

print("\n== Receipt counts by product group: how many groups are present, and the largest count per client")
for w in ("3m", "6m", "12m"):
    cc = [c for c in num.columns if c.startswith(f"cheque_count_{w}_")]
    mx = num[cc].max(axis=1)
    print(f"cheque_count_{w}: {len(cc)} groups | largest count across groups: missing {mx.isna().mean():.3f}, quantiles {mx.quantile([.1, .25, .5, .75, .9, .99]).round(1).to_dict()}")
    print("   which group holds the largest count most often:", num[cc].idxmax(axis=1).value_counts(normalize=True).head(4).round(3).to_dict())
