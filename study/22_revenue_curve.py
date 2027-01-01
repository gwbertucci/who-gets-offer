"""X5 held-out half: extra revenue against share of clients sent to, for the model, the two rules, and sending at random.

Drawn with a regression-adjusted score per client (AIPW with the known 50/50 assignment, outcome models cross-fitted on
the held-out half), because then the kept and dropped sides add up to the whole. The deciding comparison stays the one
locked in MODEL_LOCKED.md and reported in 20_model_scores.txt.
"""
import pathlib, sys
import numpy as np, pandas as pd, lightgbm as lgb
from sklearn.model_selection import KFold

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "study"))
import models_x5 as M, rules_x5 as R
train, d = M.load("train"), M.load("holdout"); score = M.fit_direct(train)(d); n = len(d)
t, y = d.treatment_flg.to_numpy(), d.value.to_numpy(); m = np.zeros((2, n))
for tr, te in KFold(5, shuffle=True, random_state=3).split(d):
    for a in (0, 1):
        i = tr[t[tr] == a]; m[a, te] = M._lgb("regression").fit(d.iloc[i][M.FEATURES], y[i]).predict(d.iloc[te][M.FEATURES])
phi = m[1] - m[0] + 2 * t * (y - m[1]) - 2 * (1 - t) * (y - m[0])


def rev(keep):
    v = phi * keep; return 1000 * v.mean(), 1960 * v.std() / np.sqrt(n)


print("extra revenue per 1,000 clients, regression-adjusted (± 95%)"); print("everyone: %.0f ± %.0f" % rev(np.ones(n)))
A, B = R.rule_a(d).to_numpy(), R.rule_b(d).to_numpy(); out = []
for name, k in (("rule A", A), ("rule B", B)):
    r, pm = rev(k); out.append({"what": name, "share": k.mean(), "revenue": r, "pm": pm}); print(f"{name}: sends {k.mean():.1%}, {r:,.0f} ± {pm:,.0f}")
for q in np.round(np.arange(0, 1.0001, 0.1), 2):
    r, pm = rev(~M.lowest(score, 1 - q) if q < 1 else np.ones(n)) if q > 0 else (0, 0); out.append({"what": "model", "share": q, "revenue": r, "pm": pm})
for name, k in (("rule A", A), ("rule B", B)):
    mk = ~M.lowest(score, 1 - k.mean()); v = phi * (mk.astype(float) - k); print(f"model minus {name} at the same share: {1000*v.mean():+,.0f} ± {1960*v.std()/np.sqrt(n):,.0f} | model keeps {rev(mk)[0]:,.0f}")
p = pd.DataFrame(out); p.to_csv(ROOT / "study/out/22_revenue_curve.csv", index=False); print(p.round(2).to_string(index=False))
