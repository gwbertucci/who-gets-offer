"""Per-client summary of X5 purchases (45.8M lines), read in chunks. Writes eda/x5_purchase_summary.csv."""
import pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
src = ROOT / "data/raw/x5/purchases.csv.gz"
head = pd.read_csv(src, nrows=0); print(list(head.columns), flush=True)
cols = ["client_id", "transaction_id", "transaction_datetime", "purchase_sum", "regular_points_spent", "express_points_spent", "store_id"]
cols = [c for c in cols if c in head.columns]
parts, dmin, dmax, rows = [], None, None, 0
for ch in pd.read_csv(src, usecols=cols, chunksize=3_000_000):
    rows += len(ch)
    dt = pd.to_datetime(ch.transaction_datetime)
    dmin = dt.min() if dmin is None else min(dmin, dt.min()); dmax = dt.max() if dmax is None else max(dmax, dt.max())
    # purchase_sum repeats on every line of a transaction: keep one row per transaction
    tx = ch.drop_duplicates("transaction_id").assign(dt=dt)
    parts.append(tx.groupby("client_id").agg(n_tx=("transaction_id", "size"), spend=("purchase_sum", "sum"),
                                             first=("dt", "min"), last=("dt", "max"), stores=("store_id", "nunique")))
    print("rows", rows, flush=True)
p = pd.concat(parts).groupby(level=0).agg(n_tx=("n_tx", "sum"), spend=("spend", "sum"), first=("first", "min"),
                                           last=("last", "max"), stores=("stores", "max"))
p.to_csv(ROOT / "eda/x5_purchase_summary.csv")
print("lines", rows, "clients", len(p), "dates", dmin, "to", dmax)
print(p.describe(percentiles=[.1, .5, .9, .99]).round(1).to_string())
