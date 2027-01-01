"""Criteo: randomisation check before any outcome is loaded. visit, conversion and exposure are not read."""
import pathlib
import numpy as np, pandas as pd, lightgbm as lgb
from sklearn.metrics import roc_auc_score

ROOT = pathlib.Path(__file__).resolve().parents[1]
F = [f"f{i}" for i in range(12)]
d = pd.read_csv(ROOT / "data/raw/criteo/criteo-research-uplift-v2.1.csv.gz", usecols=F + ["treatment"], dtype={**{f: "float32" for f in F}, "treatment": "int8"})
print(f"{len(d):,} rows | share assigned to advertising {d.treatment.mean():.6f}", flush=True)
t, c = d[d.treatment == 1], d[d.treatment == 0]
z = pd.DataFrame({"treated": t[F].astype("float64").mean(), "control": c[F].astype("float64").mean()})
sd = d[F].astype("float64").std()
z["gap in standard deviations"] = (z.treated - z.control) / sd
z["z"] = (z.treated - z.control) / np.sqrt(t[F].astype("float64").var() / len(t) + c[F].astype("float64").var() / len(c))
print(z.round(4).to_string(), flush=True)
rng = np.random.default_rng(0); idx = rng.permutation(len(d))[:3_000_000]; a, b = idx[:1_500_000], idx[1_500_000:]
m = lgb.LGBMClassifier(n_estimators=150, learning_rate=0.05, num_leaves=31, min_child_samples=500, verbose=-1, n_jobs=6).fit(d.iloc[a][F], d.treatment.iloc[a])
print("can a model tell the arms apart? AUC on 1.5 million rows it did not see:", round(roc_auc_score(d.treatment.iloc[b], m.predict_proba(d.iloc[b][F])[:, 1]), 4))
print("duplicated feature rows:", f"{d.duplicated(F).mean():.1%}")
