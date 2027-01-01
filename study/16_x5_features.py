"""Richer pre-campaign features per X5 client, for the model test. Reads purchase history only: no outcome, no arm flag.

One row per receipt first (purchase_sum repeats on every line), then per client: activity in the last 7, 14 and 30 days,
points spent, basket variety and spread. Writes study/out/16_x5_features.csv.gz.
"""
import pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
REF = pd.Timestamp("2019-03-19")
ids = set(pd.read_csv(ROOT / "splits/x5_split.csv", usecols=["client_id"]).client_id)
cols = ["client_id", "transaction_id", "transaction_datetime", "regular_points_received", "regular_points_spent", "express_points_spent", "purchase_sum", "store_id", "product_id"]
receipts, carry = [], None
for ch in pd.read_csv(ROOT / "data/raw/x5/purchases.csv.gz", usecols=cols, chunksize=4_000_000):
    ch = ch[ch.client_id.isin(ids)]
    if carry is not None:
        ch = pd.concat([carry, ch])
    last = ch.transaction_id.iloc[-1]                       # the last receipt may continue in the next chunk
    carry, ch = ch[ch.transaction_id == last], ch[ch.transaction_id != last]
    receipts.append(ch.groupby("transaction_id", sort=False).agg(client_id=("client_id", "first"), dt=("transaction_datetime", "first"), total=("purchase_sum", "first"),
                    pts_in=("regular_points_received", "first"), pts_out=("regular_points_spent", "first"), xpts_out=("express_points_spent", "first"), store=("store_id", "first"), lines=("product_id", "size")))
    print("receipts so far", sum(map(len, receipts)), flush=True)
receipts.append(carry.groupby("transaction_id", sort=False).agg(client_id=("client_id", "first"), dt=("transaction_datetime", "first"), total=("purchase_sum", "first"),
                pts_in=("regular_points_received", "first"), pts_out=("regular_points_spent", "first"), xpts_out=("express_points_spent", "first"), store=("store_id", "first"), lines=("product_id", "size")))
r = pd.concat(receipts); r["dt"] = pd.to_datetime(r.dt); r["ago"] = (REF - r.dt).dt.total_seconds() / 86400
r["paid_points"] = ((r.pts_out < 0) | (r.xpts_out < 0)).astype(float); r["weekend"] = (r.dt.dt.dayofweek >= 5).astype(float); r["hour"] = r.dt.dt.hour
g = r.groupby("client_id")
f = pd.DataFrame({"n_tx": g.size(), "spend": g.total.sum(), "basket": g.total.mean(), "basket_sd": g.total.std(), "lines": g.lines.mean(), "stores": g.store.nunique(),
                  "days": np.floor(g.ago.min()), "span": g.ago.max() - g.ago.min(), "points_share": g.paid_points.mean(), "points_in": g.pts_in.sum(), "weekend": g.weekend.mean(), "hour": g.hour.mean()})
for w in (7, 14, 30):
    s = r[r.ago <= w].groupby("client_id"); f[f"n_{w}"] = s.size(); f[f"spend_{w}"] = s.total.sum()
f = f.fillna({c: 0 for c in f.columns if c.startswith(("n_", "spend_"))})
f["usual_gap"] = f.span / (f.n_tx - 1).where(f.n_tx > 1); f["overdue"] = f.days / f.usual_gap.clip(lower=0.5); f["trend_30"] = f.n_30 / (f.n_tx * 30 / 118)
f.round(4).to_csv(ROOT / "study/out/16_x5_features.csv.gz")
old = pd.read_csv(ROOT / "eda/x5_purchase_summary.csv", usecols=["client_id", "n_tx", "spend"]).set_index("client_id").loc[f.index]
print(f"DONE {len(f):,} clients, {f.shape[1]} features | receipts match the earlier summary for {(old.n_tx == f.n_tx).mean():.2%} of clients, spend for {np.isclose(old.spend, f.spend, atol=1).mean():.2%}")
