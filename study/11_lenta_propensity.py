"""Lenta, still blind to the outcome. Two questions answered from pre-campaign columns and the arm flag alone:

1. Can the arm be predicted from the columns? Under random assignment it cannot (AUC 0.5). This is a classifier
   two-sample test. Out-of-fold predictions, so the model cannot score well by memorising.
2. Placebo test: after reweighting control clients to match the test arm on long-run history (3 to 12 month columns
   and static attributes), is the tilt in recent activity (15-day and 1-month columns) gone? If yes, recent activity
   is explained by history and can be treated as pre-campaign. If not, the recent columns carry something more.

The outcome column (response_att) is never loaded. Propensities are saved for the scoring script.
"""
import pathlib
import numpy as np, pandas as pd, lightgbm as lgb
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "data/raw/lenta/lenta_dataset.csv.gz"
pd.set_option("display.width", 220)
cols = [c for c in pd.read_csv(SRC, nrows=0).columns if c != "response_att"]
d = pd.read_csv(SRC, usecols=cols, dtype={c: "float32" for c in cols if c not in ("group", "gender")})
assert "response_att" not in d.columns
y = (d.group == "test").to_numpy().astype(int)
X = d.drop(columns=["group"]); X["gender"] = X.gender.astype("category").cat.codes.astype("float32")

RESP = ["response_sms", "response_viber"]
SHORT = [c for c in X.columns if "_15d" in c or "_1m" in c or c == "perdelta_days_between_visits_15_30d"]
SETS = {"history": [c for c in X.columns if c not in RESP + SHORT], "all_pre": [c for c in X.columns if c not in RESP], "with_response": list(X.columns)}
print(f"{len(X):,} clients | columns: history {len(SETS['history'])}, recent (15 days and 1 month) {len(SHORT)}, response {len(RESP)}", flush=True)

def out_of_fold(colset):
    p = np.zeros(len(X))
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=20261209).split(X, y):
        m = lgb.LGBMClassifier(n_estimators=150, learning_rate=0.05, num_leaves=31, min_child_samples=200, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1)
        m.fit(X.iloc[tr][colset], y[tr]); p[te] = m.predict_proba(X.iloc[te][colset])[:, 1]
    return p

P = {}
print("\n== 1. Can the arm be predicted? Out-of-fold AUC (0.5 = no better than chance)")
for name, colset in SETS.items():
    P[name] = out_of_fold(colset)
    print(f"  {name:14s} AUC {roc_auc_score(y, P[name]):.4f} | predicted share test: 1st percentile {np.quantile(P[name], .01):.3f}, median {np.median(P[name]):.3f}, 99th {np.quantile(P[name], .99):.3f}", flush=True)
np.savez_compressed(ROOT / "study/out/11_lenta_propensity.npz", **P)

def gaps(frame, w):
    """Test mean minus control mean for each column: plain, and with control reweighted by w. Returns z-scores."""
    t, c = frame[y == 1], frame[y == 0]
    raw = t.mean() - c.mean(); z_raw = raw / np.sqrt(t.var() / t.count() + c.var() / c.count())
    wc = pd.Series(w[y == 0], index=c.index)
    ok = c.notna(); W = ok.mul(wc, axis=0)
    mc = (c.fillna(0).mul(wc, axis=0)).sum() / W.sum()
    var_c = ((c.sub(mc, axis=1) ** 2).fillna(0).mul(wc ** 2, axis=0)).sum() / W.sum() ** 2
    adj = t.mean() - mc; z_adj = adj / np.sqrt(t.var() / t.count() + var_c)
    return pd.DataFrame({"test": t.mean(), "control": c.mean(), "gap": raw, "z": z_raw, "control reweighted": mc, "gap after": adj, "z after": z_adj})

w_hist = P["history"] / (1 - P["history"])          # control clients reweighted to look like the test arm
print(f"\nweights on control (history model): median {np.median(w_hist[y == 0]):.2f}, 99th percentile {np.quantile(w_hist[y == 0], .99):.2f}, max {w_hist[y == 0].max():.2f}")
num = X.astype("float64")
num["active_15d"] = ((X.food_share_15d > 0) | (X.promo_share_15d > 0) | (X.mean_discount_depth_15d > 0)).astype(float)
num["active_1m"] = (X.food_share_1m > 0).astype(float)
g = gaps(num, w_hist)
summ = lambda z: f"|z| > 2 in {(z.abs() > 2).mean():.0%}, median |z| {z.abs().median():.2f}"
print("\n== 2. Balance before and after reweighting control on history")
print(f"  history columns ({len(SETS['history'])}), which the weights were built on: before {summ(g.loc[SETS['history'], 'z'])} | after {summ(g.loc[SETS['history'], 'z after'])}")
print(f"  recent columns ({len(SHORT)}), not used for the weights (the placebo): before {summ(g.loc[SHORT, 'z'])} | after {summ(g.loc[SHORT, 'z after'])}")
print(f"  response columns: before z {g.loc[RESP, 'z'].round(1).to_dict()} | after {g.loc[RESP, 'z after'].round(1).to_dict()}")
show = ["active_15d", "active_1m", "food_share_15d", "promo_share_15d", "mean_discount_depth_15d", "food_share_1m", "crazy_purchases_cheque_count_1m", "k_var_days_between_visits_15d", "k_var_days_between_visits_1m"]
print("\nplacebo detail: recent-activity columns"); print(g.loc[show].round(4).to_string())
