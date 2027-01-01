"""Freeze a 50/50 split of the X5 clients into a training half and a held-out half.

Random, stratified by arm so each half is half treated, fixed seed, written once and never overwritten.
The balance check reads pre-campaign columns only: no outcome from the held-out half is opened here.
"""
import hashlib, pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
SEED = 20261207
dst = ROOT / "splits/x5_split.csv"
if dst.exists():
    raise SystemExit(f"{dst} already exists; the split is frozen and is not rewritten")
tr = pd.read_csv(ROOT / "data/raw/x5/uplift_train.csv.gz", usecols=["client_id", "treatment_flg"]).sort_values("client_id").reset_index(drop=True)
rng = np.random.default_rng(SEED)
part = pd.Series("holdout", index=tr.index)
for arm, idx in tr.groupby("treatment_flg").groups.items():
    idx = np.array(idx); rng.shuffle(idx)
    part.loc[idx[: len(idx) // 2]] = "train"
pd.DataFrame({"client_id": tr.client_id, "part": part}).to_csv(dst, index=False, lineterminator="\n")   # the same bytes on every system
print("seed", SEED, "| sha256", hashlib.sha256(dst.read_bytes()).hexdigest())

sp = pd.read_csv(dst).merge(tr, on="client_id")
print("\nclients by half and arm (0 = control, 1 = SMS)")
print(pd.crosstab(sp.part, sp.treatment_flg, margins=True).to_string())
p = pd.read_csv(ROOT / "eda/x5_purchase_summary.csv", parse_dates=["last"])
cl = pd.read_csv(ROOT / "data/raw/x5/clients.csv.gz", usecols=["client_id", "age", "gender"])
d = sp.merge(p, on="client_id").merge(cl, on="client_id")
d["basket"] = d.spend / d.n_tx
d["days_since_last"] = (pd.Timestamp("2019-03-19") - d["last"]).dt.days
d["age_ok"] = d.age.where(d.age.between(14, 100))
d["female"] = (d.gender == "F").astype(float); d["gender_unknown"] = (d.gender == "U").astype(float)
cols = ["n_tx", "spend", "basket", "days_since_last", "stores", "age_ok", "female", "gender_unknown"]
m = d.groupby("part")[cols].mean().T
se = np.sqrt(sum(d[d.part == k][cols].var() / (d.part == k).sum() for k in ("train", "holdout")))
m["z"] = (m["train"] - m["holdout"]) / se
print("\nbalance between halves, pre-campaign columns only (z beyond about 2 would be a flag)")
print(m.round(3).to_string())
