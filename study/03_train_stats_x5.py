"""Training half only: how the SMS effect varies with each thing known before the SMS.

For every candidate variable: effect in the lower and upper half, the gap between them with an interval,
then a table by fifths. Effects are extra buyers per 1,000 SMS and extra revenue per SMS (rubles, buyer
assumed to spend their own average past receipt). Forty-odd cells are read here, so single cells are noisy.
"""
import pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
pd.set_option("display.width", 220)
sp = pd.read_csv(ROOT / "splits/x5_split.csv")
d = pd.read_csv(ROOT / "data/raw/x5/uplift_train.csv.gz").merge(sp[sp.part == "train"], on="client_id")   # held-out half never loaded
d = d.merge(pd.read_csv(ROOT / "eda/x5_purchase_summary.csv", parse_dates=["last"]), on="client_id")
d = d.merge(pd.read_csv(ROOT / "data/raw/x5/clients.csv.gz", usecols=["client_id", "first_issue_date", "age", "gender"], parse_dates=["first_issue_date"]), on="client_id")
END = pd.Timestamp("2019-03-19")
d["basket"] = d.spend / d.n_tx
d["value"] = d.target * d.basket
d["days_since_last"] = (END - d["last"]).dt.days
d["card_age_months"] = (END - d.first_issue_date).dt.days / 30.4
d["age"] = d.age.where(d.age.between(14, 100))
NAMES = {"n_tx": "past receipts", "spend": "past spend (rubles)", "basket": "average receipt (rubles)", "days_since_last": "days since last purchase",
         "stores": "stores visited", "age": "age", "card_age_months": "card age (months)"}

def eff(s, col):
    t, c = s.loc[s.treatment_flg == 1, col], s.loc[s.treatment_flg == 0, col]
    return t.mean() - c.mean(), np.sqrt(t.var() / len(t) + c.var() / len(c))

rows = []
for v, name in NAMES.items():
    x = d.dropna(subset=[v]); med = x[v].median()
    lo, hi = x[x[v] <= med], x[x[v] > med]
    (ul, sl), (uh, sh) = eff(lo, "target"), eff(hi, "target")
    (rl, tl), (rh, th) = eff(lo, "value"), eff(hi, "value")
    rows.append({"variable": name, "split at": round(med, 1), "share low": len(lo) / len(x), "buyers/1k low": 1000 * ul, "buyers/1k high": 1000 * uh,
                 "gap": 1000 * (ul - uh), "gap +/-": 1960 * np.hypot(sl, sh), "rub/SMS low": rl, "rub/SMS high": rh, "rub gap": rl - rh, "rub gap +/-": 1.96 * np.hypot(tl, th)})
for label, mask in (("gender: women vs rest", d.gender == "F"), ("gender: unknown vs known", d.gender == "U")):
    a, b = d[mask], d[~mask]
    (ul, sl), (uh, sh) = eff(a, "target"), eff(b, "target"); (rl, tl), (rh, th) = eff(a, "value"), eff(b, "value")
    rows.append({"variable": label, "split at": np.nan, "share low": len(a) / len(d), "buyers/1k low": 1000 * ul, "buyers/1k high": 1000 * uh,
                 "gap": 1000 * (ul - uh), "gap +/-": 1960 * np.hypot(sl, sh), "rub/SMS low": rl, "rub/SMS high": rh, "rub gap": rl - rh, "rub gap +/-": 1.96 * np.hypot(tl, th)})
print(f"training half: {len(d):,} clients\n\n== Lower half against upper half of each variable (for gender: first group against second)")
print(pd.DataFrame(rows).round({"share low": 2, "buyers/1k low": 0, "buyers/1k high": 0, "gap": 0, "gap +/-": 0, "rub/SMS low": 1, "rub/SMS high": 1, "rub gap": 1, "rub gap +/-": 1}).to_string(index=False))

for v, name in NAMES.items():
    x = d.dropna(subset=[v]).copy(); x["band"] = pd.qcut(x[v], 5, duplicates="drop")
    out = []
    for b, s in x.groupby("band", observed=True):
        u, su = eff(s, "target"); r, sr = eff(s, "value")
        out.append({name: str(b), "share": len(s) / len(x), "buy rate no SMS": s[s.treatment_flg == 0].target.mean(), "avg receipt": s.basket.mean(),
                    "buyers/1k": 1000 * u, "+/-": 1960 * su, "rub/SMS": r, "rub +/-": 1.96 * sr})
    print(f"\n== By fifths of {name}")
    print(pd.DataFrame(out).round({"share": 2, "buy rate no SMS": 2, "avg receipt": 0, "buyers/1k": 0, "+/-": 0, "rub/SMS": 1, "rub +/-": 1}).to_string(index=False))
print("\ncorrelations between the candidates (Spearman)")
print(d[list(NAMES)].corr(method="spearman").round(2).rename(index=NAMES, columns={k: k[:10] for k in NAMES}).to_string())
