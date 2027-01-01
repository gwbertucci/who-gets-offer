"""One balance check for every dataset, the same way: columns beyond a standardised gap of 2, the largest gap in standard
deviations, and whether a model can tell the arms apart (out-of-fold AUC, 0.5 = no). Hillstrom and X5 here; Lenta and
Criteo are in 10, 11 and 18. No outcome is used."""
import pathlib, sys
import numpy as np, pandas as pd, lightgbm as lgb
from scipy import stats
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "study"))
import models_x5 as M


def check(name, X, t):
    a, b = X[t == 1], X[t == 0]
    z = (a.mean() - b.mean()) / np.sqrt(a.var() / a.count() + b.var() / b.count()); smd = (a.mean() - b.mean()) / X.std()
    p = np.zeros(len(X))
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=0).split(X, t):
        p[te] = lgb.LGBMClassifier(n_estimators=150, learning_rate=0.05, num_leaves=31, min_child_samples=200, verbose=-1, n_jobs=4).fit(X.iloc[tr], t[tr]).predict_proba(X.iloc[te])[:, 1]
    auc = roc_auc_score(t, p); n1, n0 = t.sum(), (1 - t).sum(); se = np.sqrt((n1 + n0 + 1) / (12 * n1 * n0))
    print(f"{name:26s} {len(z)} columns | beyond a gap of 2: {(z.abs() > 2).sum()} | largest gap {smd.abs().max():.3f} standard deviations | AUC {auc:.4f} (chance alone gives 0.5 ± {1.96*se:.4f})")


h = pd.read_csv(ROOT / "data/raw/hillstrom/hillstorm_no_indices.csv.gz")
X = pd.concat([h[["recency", "history", "mens", "womens", "newbie"]], pd.get_dummies(h[["zip_code", "channel"]], dtype=float)], axis=1); X.columns = [c.replace(" ", "_") for c in X.columns]
check("Hillstrom, either email", X, (h.segment != "No E-Mail").to_numpy(int))
d = pd.concat([M.load("train"), M.load("holdout")], ignore_index=True)
check("X5", d[M.FEATURES].astype(float), d.treatment_flg.to_numpy(int))
for n1, n0, name in ((515892, 171137, "Lenta"), (0.85 * 1.5e6, 0.15 * 1.5e6, "Criteo, 1.5 million rows")):
    print(f"{name}: chance alone gives an AUC of 0.5 ± {1.96*np.sqrt((n1+n0+1)/(12*n1*n0)):.4f}")
