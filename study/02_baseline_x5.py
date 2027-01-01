"""Baseline on the training half only: send the SMS to everyone.

Extra buyers per 1,000 SMS, and extra revenue per SMS under the stated assumption that a client who
buys spends their own average receipt from before the campaign (value-weighted outcome).
"""
import pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
sp = pd.read_csv(ROOT / "splits/x5_split.csv")
tr = pd.read_csv(ROOT / "data/raw/x5/uplift_train.csv.gz").merge(sp[sp.part == "train"], on="client_id")   # held-out half never loaded
p = pd.read_csv(ROOT / "eda/x5_purchase_summary.csv")
d = tr.merge(p, on="client_id"); d["basket"] = d.spend / d.n_tx
d["value"] = d.target * d.basket                      # rubles if they buy, 0 if not

def effect(col):
    t, c = d.loc[d.treatment_flg == 1, col], d.loc[d.treatment_flg == 0, col]
    est = t.mean() - c.mean(); se = np.sqrt(t.var() / len(t) + c.var() / len(c))
    return est, est - 1.96 * se, est + 1.96 * se, c.mean(), t.mean()

n = len(d); print(f"training half: {n:,} clients ({(d.treatment_flg == 1).sum():,} sent the SMS, {(d.treatment_flg == 0).sum():,} not)")
u, lo, hi, c, t = effect("target")
print(f"bought: {100*t:.2f}% with SMS, {100*c:.2f}% without")
print(f"extra buyers per 1,000 SMS: {1000*u:.1f}  (95% interval {1000*lo:.1f} to {1000*hi:.1f})")
r, rlo, rhi, rc, rt = effect("value")
print(f"average past receipt: {d.basket.mean():.0f} rubles")
print(f"extra revenue per SMS: {r:.1f} rubles  (95% interval {rlo:.1f} to {rhi:.1f})")
print("\nprofit per SMS before the cost of sending it = the most an SMS can cost and still pay, on average")
for m in (0.15, 0.25, 0.35):
    print(f"  margin {m:.0%}: {r*m:.1f} rubles  ({rlo*m:.1f} to {rhi*m:.1f})")
print(f"\nper 1,000 clients, sending to all: 1,000 SMS, {1000*u:.0f} extra buyers, {1000*r:,.0f} rubles of extra revenue")
