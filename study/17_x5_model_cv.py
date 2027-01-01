"""X5, training half only: which kind of model sorts clients best? Repeated cross-validation, no held-out outcome loaded.

Every model turns pre-campaign features into a score (higher = send first). Scores are always out of fold. A score is
judged by the extra revenue lost when the lowest-scored clients are dropped, averaged over drop shares from 10% to 60%.
"""
import pathlib, sys
import numpy as np, pandas as pd
import lightgbm as lgb
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import QuantileTransformer

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "study"))
import models_x5 as M

d = M.load("train")
print(f"training half: {len(d):,} clients, {len(M.FEATURES)} features", flush=True)
SHARES = np.arange(0.10, 0.61, 0.05)
strata = d.treatment_flg * 2 + d.target
rows = []
for rep in range(4):
    S = {k: np.zeros(len(d)) for k in M.MODELS}
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=100 + rep).split(d, strata):
        for k, fit in M.MODELS.items():
            S[k][te] = fit(d.iloc[tr])(d.iloc[te])
    for k, s in S.items():
        lost = [M.dropped_revenue(d, M.lowest(s, q))[0] for q in SHARES]
        rand = [q * M.eff(d)[0] * 1000 for q in SHARES]
        l36, se36 = M.dropped_revenue(d, M.lowest(s, 0.36))
        rows.append({"rep": rep, "model": k, "lost, average": np.mean(lost), "saved against dropping at random": np.mean(rand) - np.mean(lost), "lost at 36% dropped": l36, "se": se36})
    print("repeat", rep + 1, "done", flush=True)
t = pd.DataFrame(rows).groupby("model").mean().drop(columns="rep").sort_values("saved against dropping at random", ascending=False)
sd = pd.DataFrame(rows).groupby("model")["saved against dropping at random"].std()
print("\nextra revenue lost by dropping the lowest-scored clients, rubles per 1,000 clients in the base (lower is better)")
print(t.assign(**{"sd across repeats": sd}).round(0).to_string())
import rules_x5 as R
for name, fn in (("A", R.rule_a), ("B", R.rule_b)):
    drop = ~fn(d).to_numpy(); l, se = M.dropped_revenue(d, drop)
    print(f"rule {name} (chosen on this same half, so flattered): drops {drop.mean():.0%}, loses {l:,.0f} (se {se:,.0f}); dropping at random would lose {drop.mean() * M.eff(d)[0] * 1000:,.0f}")
