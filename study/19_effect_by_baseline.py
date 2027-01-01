"""Effect of the contact against how likely the customer is to act anyway, in four datasets. Predictions: PREDICTIONS_BASELINE.md.

Baseline = probability of acting with no contact, from a model fitted on control customers only and cross-fitted, so nobody
is scored by a model that saw their own outcome. Ten equal groups by predicted baseline; in each, the actual control rate
and the effect. Lenta and Criteo failed their balance checks, so their control customers are reweighted (p / (1 - p)).

  python 19_effect_by_baseline.py x5|hillstrom|lenta|criteo      writes study/out/19_baseline_<name>.csv
"""
import hashlib, pathlib, sys
import numpy as np, pandas as pd, lightgbm as lgb
from scipy.optimize import minimize_scalar

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "study"))
assert hashlib.sha256((ROOT / "study/PREDICTIONS_BASELINE.md").read_bytes()).hexdigest() == (ROOT / "study/PREDICTIONS.sha256").read_text().split()[0], "predictions changed"
name = sys.argv[1]


def model(big):
    return lgb.LGBMClassifier(n_estimators=250, learning_rate=0.04, num_leaves=31 if big else 8, min_child_samples=300, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, n_jobs=6, random_state=0)


if name == "x5":
    import models_x5 as M
    d = pd.concat([M.load("train"), M.load("holdout")], ignore_index=True)
    X, t, y, w = d[M.FEATURES], d.treatment_flg.to_numpy(), d.target.to_numpy(float), None
elif name == "hillstrom":
    d = pd.read_csv(ROOT / "data/raw/hillstrom/hillstorm_no_indices.csv.gz")
    X = pd.concat([d[["recency", "history", "mens", "womens", "newbie"]], pd.get_dummies(d[["zip_code", "channel"]], dtype=float)], axis=1)
    X.columns = [c.replace(" ", "_") for c in X.columns]
    t, y, w = (d.segment != "No E-Mail").to_numpy(int), d.visit.to_numpy(float), None
elif name == "lenta":
    src = ROOT / "data/raw/lenta/lenta_dataset.csv.gz"; cols = list(pd.read_csv(src, nrows=0).columns)
    d = pd.read_csv(src, dtype={c: "float32" for c in cols if c not in ("group", "gender")})
    X = d.drop(columns=["group", "gender", "response_att", "response_sms", "response_viber"]).assign(gender=d.gender.astype("category").cat.codes.astype("float32"))
    t, y = (d.group == "test").to_numpy(int), d.response_att.to_numpy(float)
    p = np.load(ROOT / "study/out/11_lenta_propensity.npz")["all_pre"]; w = p / (1 - p)
else:
    F = [f"f{i}" for i in range(12)]
    d = pd.read_csv(ROOT / "data/raw/criteo/criteo-research-uplift-v2.1.csv.gz", usecols=F + ["treatment", "visit"], dtype={**{f: "float32" for f in F}, "treatment": "int8", "visit": "int8"})
    X, t, y = d[F], d.treatment.to_numpy(int), d.visit.to_numpy(float)

big = len(y) > 500_000
fold = np.random.default_rng(29).integers(0, 5, len(y)); base = np.zeros(len(y)); prop = np.zeros(len(y))
for k in range(5):
    te, tr = fold == k, (fold != k) & (t == 0)
    base[te] = model(big).fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
    if name == "criteo":                                     # propensity, cross-fitted on a 3-million sample of the other folds
        idx = np.flatnonzero(fold != k); idx = np.random.default_rng(k).choice(idx, 3_000_000, replace=False)
        prop[te] = lgb.LGBMClassifier(n_estimators=150, learning_rate=0.05, num_leaves=31, min_child_samples=500, verbose=-1, n_jobs=6).fit(X.iloc[idx], t[idx]).predict_proba(X[te])[:, 1]
    print("fold", k + 1, "done", flush=True)
if name == "criteo":
    w = prop / (1 - prop)
    np.savez_compressed(ROOT / "study/out/19_criteo_scores.npz", base=base.astype("float32"), prop=prop.astype("float32"))


def eff(m, w=w):
    a, b = y[m & (t == 1)], y[m & (t == 0)]; q = np.ones(len(b)) if w is None else w[m & (t == 0)]
    mb = (q * b).sum() / q.sum()
    return a.mean() - mb, np.sqrt(a.var() / len(a) + (q ** 2 * (b - mb) ** 2).sum() / q.sum() ** 2), mb


rank = pd.Series(base).rank(method="first").to_numpy() / len(y); group = np.ceil(rank * 10).astype(int)
rows = []
for g in range(1, 11):
    e, se, b = eff(group == g); rows.append({"group": g, "control rate": b, "effect per 1,000": 1000 * e, "se": 1000 * se, "customers": int((group == g).sum())})
r = pd.DataFrame(rows); r.to_csv(ROOT / f"study/out/19_baseline_{name}.csv", index=False)
print(f"\n== {name}: {len(y):,} customers, {t.mean():.1%} contacted" + ("" if w is None else ", control reweighted")); print(r.round({"control rate": 4, "effect per 1,000": 1, "se": 2}).to_string(index=False))
allm = np.ones(len(y), bool); e, se, b = eff(allm); print(f"everyone: control rate {b:.2%}, effect {1000*e:.1f} ± {1960*se:.1f} per 1,000" + ("" if w is None else f" | plain {1000*eff(allm, None)[0]:.1f}"))
for ww, lab in ((w, "as reported"),) + (((None, "plain"),) if w is not None else ()):
    (hi, sh, bh), (lo, sl, bl) = eff(rank > .5, ww), eff(rank <= .5, ww); gap, sg = hi - lo, np.hypot(sh, sl)
    print(f"top half by baseline ({bh:.1%} act anyway) {1000*hi:.1f} ± {1960*sh:.1f} | bottom half ({bl:.1%}) {1000*lo:.1f} ± {1960*sl:.1f} | top minus bottom {1000*gap:+.1f} ± {1960*sg:.1f} [{lab}]")
    print(f"   share of all extra actions that come from the top half: {hi/(hi+lo):.0%}")
# one shared shift of the odds: fit it, then see how far the ten groups are from it
p0, u, s = r["control rate"].to_numpy(), r["effect per 1,000"].to_numpy() / 1000, r["se"].to_numpy() / 1000
pred = lambda k: 1 / (1 + (1 - p0) / p0 * np.exp(-k)) - p0
fit = minimize_scalar(lambda k: (((u - pred(k)) / s) ** 2).sum(), bounds=(-1, 2), method="bounded")
print(f"one shared shift of the odds: x{np.exp(fit.x):.3f}; misfit chi-square {fit.fun:.1f} on 9 degrees of freedom"); print("   effect it implies per group:", (1000 * pred(fit.x)).round(1).tolist())
print(f"flat effect: misfit chi-square {(((u - (u / s**2).sum() / (1 / s**2).sum()) / s) ** 2).sum():.1f} on 9 degrees of freedom")
