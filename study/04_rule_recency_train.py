"""Training half only: rule A, send the SMS to clients whose last purchase was more than 4 days ago.

Effect inside and outside the rule, what the rule gives up, and how sensitive it is to the cut-off.
"""
import pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
sp = pd.read_csv(ROOT / "splits/x5_split.csv")
d = pd.read_csv(ROOT / "data/raw/x5/uplift_train.csv.gz").merge(sp[sp.part == "train"], on="client_id")   # held-out half never loaded
d = d.merge(pd.read_csv(ROOT / "eda/x5_purchase_summary.csv", parse_dates=["last"]), on="client_id")
d["basket"] = d.spend / d.n_tx; d["value"] = d.target * d.basket
d["days"] = (pd.Timestamp("2019-03-19") - d["last"]).dt.days

def eff(s, col):
    t, c = s.loc[s.treatment_flg == 1, col], s.loc[s.treatment_flg == 0, col]
    return t.mean() - c.mean(), 1.96 * np.sqrt(t.var() / len(t) + c.var() / len(c))

print("days since last purchase, training half:", d.days.describe(percentiles=[.25, .5, .75, .9]).round(1).to_dict())
print("\n== The rule: send if more than 4 days since last purchase")
for label, s in (("inside the rule (> 4 days)", d[d.days > 4]), ("outside the rule (<= 4 days)", d[d.days <= 4])):
    u, pu = eff(s, "target"); r, pr = eff(s, "value")
    print(f"{label:30s} {len(s):6,} clients ({len(s)/len(d):.0%}) | buys anyway {s[s.treatment_flg==0].target.mean():.0%} | avg receipt {s.basket.mean():.0f}"
          f" | extra buyers per 1,000 SMS {1000*u:.1f} ± {1000*pu:.1f} | rubles per SMS {r:.1f} ± {pr:.1f}")
ro, po = eff(d[d.days <= 4], "value")
print("\nthe SMS the rule drops still bring revenue; dropping them pays only if an SMS costs more than margin x that revenue:")
for m in (0.15, 0.25, 0.35):
    print(f"  margin {m:.0%}: break-even SMS cost {m*ro:.1f} rubles (range {m*(ro-po):.1f} to {m*(ro+po):.1f})")

print("\n== Sensitivity to the cut-off (send if days > k)")
rows = []
for k in range(0, 13):
    a, b = d[d.days > k], d[d.days <= k]
    ra, pa = eff(a, "value"); rb, pb = eff(b, "value")
    rows.append({"k": k, "share sent": len(a) / len(d), "rub/SMS sent": ra, "+/-": pa, "rub/SMS dropped": rb, "+/- ": pb})
print(pd.DataFrame(rows).round({"share sent": 2, "rub/SMS sent": 1, "+/-": 1, "rub/SMS dropped": 1, "+/- ": 1}).to_string(index=False))

print("\n== Each day on its own (noisy)")
rows = []
for lo, hi in ((0, 0), (1, 1), (2, 2), (3, 4), (5, 6), (7, 9), (10, 14), (15, 22)):
    s = d[d.days.between(lo, hi)]; u, pu = eff(s, "target"); r, pr = eff(s, "value")
    rows.append({"days": f"{lo}-{hi}", "share": len(s) / len(d), "buys anyway": s[s.treatment_flg == 0].target.mean(), "buyers/1k": 1000 * u, "+/-": 1000 * pu, "rub/SMS": r, "+/- ": pr})
print(pd.DataFrame(rows).round({"share": 2, "buys anyway": 2, "buyers/1k": 0, "+/-": 0, "rub/SMS": 1, "+/- ": 1}).to_string(index=False))
