"""Lenta: randomisation check. Does every pre-campaign column look the same in the test and control arms?

The outcome column (response_att) is never loaded. For each column: mean in each arm and the standardised gap (z),
and the same for the share of missing values. Under clean random assignment about 5% of columns exceed |z| = 2.
"""
import pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "data/raw/lenta/lenta_dataset.csv.gz"
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 300)
cols = [c for c in pd.read_csv(SRC, nrows=0).columns if c != "response_att"]
d = pd.read_csv(SRC, usecols=cols, dtype={c: "float32" for c in cols if c not in ("group", "gender")})
t, c = d[d.group == "test"], d[d.group == "control"]
num = [x for x in cols if x not in ("group", "gender")]

def z_table(a, b):
    return pd.DataFrame({"test": a.mean(), "control": b.mean(), "z": (a.mean() - b.mean()) / np.sqrt(a.var() / a.count() + b.var() / b.count())})

val = z_table(t[num].astype("float64"), c[num].astype("float64"))
mis = z_table(t[num].isna().astype(float), c[num].isna().astype(float)).dropna()
mis = mis[(mis.test > 0) | (mis.control > 0)]
for name, tab in (("values", val), ("share missing", mis)):
    a = tab.z.abs()
    print(f"== {name}: {len(tab)} columns | |z| > 2: {(a > 2).mean():.0%} (5% expected) | |z| > 3: {(a > 3).mean():.0%} (0.3% expected) | median |z| {a.median():.2f} (0.67 expected)")
print("gender mix, test:", t.gender.value_counts(normalize=True, dropna=False).round(4).to_dict(), "| control:", c.gender.value_counts(normalize=True, dropna=False).round(4).to_dict())

val["window"] = val.index.to_series().str.extract(r"_(15d|1m|3m|6m|12m)")[0].fillna("none")
val["kind"] = val.index.to_series().str.replace(r"_(15d|1m|3m|6m|12m).*", "", regex=True)
print("\n== values: mean |z| and share of columns higher in test, by look-back window")
print(val.assign(absz=val.z.abs(), higher_in_test=val.z > 0).groupby("window").agg(columns=("z", "size"), mean_abs_z=("absz", "mean"), higher_in_test=("higher_in_test", "mean")).reindex(["15d", "1m", "3m", "6m", "12m", "none"]).round(2).to_string())
print("\n== columns that cannot move after the campaign starts")
print(val.loc[["age", "children", "months_from_register", "main_format", "response_sms", "response_viber"]].drop(columns=["window", "kind"]).round(4).to_string())
print("\n== the 25 largest gaps in values")
print(val.reindex(val.z.abs().sort_values(ascending=False).index).head(25).drop(columns=["window", "kind"]).round(4).to_string())
print("\n== the 10 largest gaps in share missing")
print(mis.reindex(mis.z.abs().sort_values(ascending=False).index).head(10).round(4).to_string())

pre = [x for x in num if x not in ("response_sms", "response_viber")]
gap = ((t[pre].astype("float64").mean() - c[pre].astype("float64").mean()) / d[pre].astype("float64").std()).abs()
print(f"\n== the {len(pre)} columns known before the campaign: {(val.z[pre].abs() > 2).mean():.0%} beyond |z| = 2 | largest gap {gap.max():.3f} standard deviations ({gap.idxmax()})")
