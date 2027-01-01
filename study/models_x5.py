"""Candidate models for X5: each fit(train) returns a function that scores clients (higher = send the SMS first)."""
import pathlib
import numpy as np, pandas as pd
import lightgbm as lgb
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.model_selection import KFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import QuantileTransformer

ROOT = pathlib.Path(__file__).resolve().parents[1]
REF = pd.Timestamp("2019-03-19")
FEATURES = ["n_tx", "spend", "basket", "basket_sd", "lines", "stores", "days", "span", "points_share", "points_in", "weekend", "hour", "n_7", "spend_7", "n_14", "spend_14",
            "n_30", "spend_30", "usual_gap", "overdue", "trend_30", "age", "card_age", "female", "gender_unknown"]


def load(part):
    """One half of the experiment with its pre-campaign features. value = own average past receipt if they bought, else 0."""
    sp = pd.read_csv(ROOT / "splits/x5_split.csv")
    d = pd.read_csv(ROOT / "data/raw/x5/uplift_train.csv.gz").merge(sp[sp.part == part], on="client_id")
    d = d.merge(pd.read_csv(ROOT / "study/out/16_x5_features.csv.gz"), on="client_id")
    d = d.merge(pd.read_csv(ROOT / "data/raw/x5/clients.csv.gz", usecols=["client_id", "first_issue_date", "age", "gender"], parse_dates=["first_issue_date"]), on="client_id")
    d["age"] = d.age.where(d.age.between(14, 100)); d["card_age"] = (REF - d.first_issue_date).dt.days / 30.4
    d["female"] = (d.gender == "F").astype(float); d["gender_unknown"] = (d.gender == "U").astype(float)
    d["last"] = REF - pd.to_timedelta(d.days, unit="D")   # so the locked rules can be applied unchanged
    d["value"] = d.target * d.basket
    return d


def eff(s, col="value"):
    t, c = s.loc[s.treatment_flg == 1, col], s.loc[s.treatment_flg == 0, col]
    return t.mean() - c.mean(), np.sqrt(t.var() / len(t) + c.var() / len(c))


def lowest(score, share):
    """True for the given share of clients with the lowest scores."""
    r = pd.Series(score).rank(method="first").to_numpy()
    return r <= share * len(r)


def dropped_revenue(d, drop):
    """Extra revenue given up by not sending to `drop`, rubles per 1,000 clients in the base, and its standard error."""
    e, se = eff(d[drop]); return 1000 * drop.mean() * e, 1000 * drop.mean() * se


def _lgb(objective, leaves=8, n=150):
    cls = lgb.LGBMClassifier if objective == "binary" else lgb.LGBMRegressor
    return cls(objective=objective, n_estimators=n, learning_rate=0.03, num_leaves=leaves, min_child_samples=500, subsample=0.7, subsample_freq=1, colsample_bytree=0.6, reg_lambda=10, verbose=-1, random_state=0, n_jobs=4)


def fit_response(d):
    """Not an uplift model: send first to those least likely to buy anyway."""
    c = d[d.treatment_flg == 0]; m = _lgb("binary").fit(c[FEATURES], c.target)
    return lambda x: -m.predict_proba(x[FEATURES])[:, 1]


def fit_two_models(d):
    """Two purchase models, one per arm; score = difference in purchase probability times the client's own basket."""
    m = [_lgb("binary").fit(d.loc[d.treatment_flg == a, FEATURES], d.loc[d.treatment_flg == a, "target"]) for a in (0, 1)]
    return lambda x: (m[1].predict_proba(x[FEATURES])[:, 1] - m[0].predict_proba(x[FEATURES])[:, 1]) * x.basket.to_numpy()


def _residual_target(d, col):
    """2 x (outcome minus its expected level) with the sign of the arm: its average inside any group is the uplift (R-learner with a known 50/50 assignment)."""
    out = np.zeros(len(d)); w = np.where(d.treatment_flg == 1, 2.0, -2.0)
    for tr, te in KFold(4, shuffle=True, random_state=1).split(d):
        m = _lgb("regression").fit(d.iloc[tr][FEATURES], d.iloc[tr][col]); out[te] = d[col].to_numpy()[te] - m.predict(d.iloc[te][FEATURES])
    return w * out


def fit_direct(d):
    """Boosted trees fitted to the uplift itself (purchases), times the client's own basket."""
    m = _lgb("regression", leaves=4, n=100).fit(d[FEATURES], _residual_target(d, "target"))
    return lambda x: m.predict(x[FEATURES]) * x.basket.to_numpy()


def fit_direct_value(d):
    """Boosted trees fitted to the uplift in rubles."""
    m = _lgb("regression", leaves=4, n=100).fit(d[FEATURES], _residual_target(d, "value"))
    return lambda x: m.predict(x[FEATURES])


def fit_logistic(d):
    """One logistic regression in which the SMS effect may vary with six plain features; score as in two_models."""
    F = ["n_tx", "days", "basket", "n_30", "age", "card_age"]
    med = d[F].median(); q = QuantileTransformer(n_quantiles=200, random_state=0).fit(d[F].fillna(med))
    z = lambda x: q.transform(x[F].fillna(med)) - 0.5
    X = lambda x, t: np.column_stack([z(x), z(x) ** 2, t[:, None], z(x) * t[:, None], (z(x) ** 2) * t[:, None]])
    m = LogisticRegression(C=0.3, max_iter=2000).fit(X(d, d.treatment_flg.to_numpy(float)), d.target)
    one = lambda x: np.ones(len(x))
    return lambda x: (m.predict_proba(X(x, one(x)))[:, 1] - m.predict_proba(X(x, 0 * one(x)))[:, 1]) * x.basket.to_numpy()


MODELS = {"response only (least likely to buy anyway)": fit_response, "two purchase models": fit_two_models, "trees on the uplift": fit_direct,
          "trees on the uplift in rubles": fit_direct_value, "logistic, six features": fit_logistic}
