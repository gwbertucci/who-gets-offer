"""Score the locked model on the X5 held-out half against rules A and B. Run once, after study/LOCK_MODEL.sha256 exists.

  python 20_score_model_x5.py rehearse    trains on one part of the training half, scores the other part
  python 20_score_model_x5.py score       trains on the training half, scores the held-out half
"""
import hashlib, pathlib, sys
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "study"))
import models_x5 as M, rules_x5 as R
mode = sys.argv[1]; assert mode in ("rehearse", "score")
if mode == "score":
    for line in (ROOT / "study/LOCK_MODEL.sha256").read_text().splitlines():
        digest, f = line.split(); assert hashlib.sha256((ROOT / "study" / f).read_bytes()).hexdigest() == digest, f"{f} changed after the lock"
    print("lock verified\n")
    train, test = M.load("train"), M.load("holdout")
else:
    d = M.load("train"); m = np.random.default_rng(1).random(len(d)) < 0.5; train, test = d[m].reset_index(drop=True), d[~m].reset_index(drop=True)
score = M.fit_direct(train)(test)
n = len(test); print(f"mode {mode}: trained on {len(train):,}, scored {n:,}")


def side(label, mask):
    u, su = M.eff(test[mask], "target"); r, sr = M.eff(test[mask])
    print(f"  {label:22s} {mask.mean():4.0%} | buys anyway {test[mask & (test.treatment_flg == 0).to_numpy()].target.mean():4.0%} | buyers per 1,000 {1000*u:5.1f} ± {1960*su:4.1f} | rubles per SMS {r:5.1f} ± {1.96*sr:4.1f}")


drops = {"rule A": ~R.rule_a(test).to_numpy(), "rule B": ~R.rule_b(test).to_numpy(), "model, 36%": M.lowest(score, 0.36), "model, 54%": M.lowest(score, 0.54)}
total = 1000 * M.eff(test)[0]
print(f"\nsending to everyone brings {total:,.0f} rubles of extra revenue per 1,000 clients")
for k, dr in drops.items():
    l, se = M.dropped_revenue(test, dr)
    print(f"\n{k}: gives up {l:,.0f} ± {1.96*se:,.0f} rubles per 1,000 clients (at random: {dr.mean()*total:,.0f})"); side("kept (sent)", ~dr); side("dropped (not sent)", dr)
    print("  profit at a 24.1% margin, rubles per 1,000: " + " | ".join(f"SMS at {c:.0f}: {0.241*(total-l) - 1000*c*(1-dr.mean()):+,.0f}" for c in (2, 4)))


def versus(m, r):
    """Extra revenue the model keeps and the rule does not, minus the reverse. Uses only clients on whom they disagree."""
    a, b = drops[r] & ~drops[m], drops[m] & ~drops[r]
    (x, sx), (y, sy) = M.dropped_revenue(test, a), M.dropped_revenue(test, b); diff, se = x - y, np.hypot(sx, sy)
    word = "MODEL BETTER" if diff - 1.96 * se > 0 else "MODEL WORSE" if diff + 1.96 * se < 0 else "NO CLEAR DIFFERENCE"
    print(f"{m} against {r}: {diff:+,.0f} ± {1.96*se:,.0f} rubles per 1,000 clients -> {word} | they disagree on {(a | b).mean():.0%} of clients")


print("\n== Deciding comparison"); versus("model, 36%", "rule B"); print("== Second comparison"); versus("model, 54%", "rule A")
print("\n== Whom the model drops: medians"); print(test.groupby(np.where(drops["model, 36%"], "model drops", "model keeps"))[["n_tx", "days", "spend", "basket", "n_30", "age", "card_age"]].median().round(1).to_string())
rows = []
for q in np.arange(0, 1.001, 0.05):
    keep = ~M.lowest(score, 1 - q) if q < 1 else np.ones(n, bool)
    rows.append({"share sent": round(q, 2), "extra revenue": 0 if q == 0 else 1000 * keep.mean() * M.eff(test[keep])[0]})
pd.DataFrame(rows).to_csv(ROOT / f"study/out/20_model_curve_{mode}.csv", index=False)
print("\nextra revenue per 1,000 clients by share sent, best-scored first:", {r["share sent"]: round(r["extra revenue"]) for r in rows if round(r["share sent"] * 20) % 2 == 0})
