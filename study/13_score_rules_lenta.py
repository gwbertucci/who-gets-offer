"""Score the translated rules on Lenta with an adjusted estimate. Lenta is not a clean randomised comparison.

  python 13_score_rules_lenta.py placebo   rehearsal: pre-campaign columns stand in for the outcome (response_att is not loaded)
  python 13_score_rules_lenta.py score     one-way: run once, after study/LOCK_LENTA.sha256 exists
"""
import hashlib, pathlib, sys
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "study"))
import rules_lenta as R

mode = sys.argv[1]
assert mode in ("placebo", "score")
if mode == "score":
    sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
    lock = dict(line.split()[::-1] for line in (ROOT / "study/LOCK_LENTA.sha256").read_text().splitlines() if line.strip())
    for name, digest in lock.items():
        assert sha(ROOT / "study" / name) == digest, f"{name} changed after the lock"
    print("lock verified: rules, criteria, weights and this script are unchanged since the lock\n")

SRC = ROOT / "data/raw/lenta/lenta_dataset.csv.gz"
cols = [c for c in pd.read_csv(SRC, nrows=0).columns if mode == "score" or c != "response_att"]
d = pd.read_csv(SRC, usecols=cols, dtype={c: "float32" for c in cols if c not in ("group", "gender")})
P = np.load(ROOT / "study/out/11_lenta_propensity.npz")
assert len(P["all_pre"]) == len(d)
T, C = (d.group == "test").to_numpy(), (d.group == "control").to_numpy()
print(f"Lenta, mode {mode}: {len(d):,} clients, {T.sum():,} test / {C.sum():,} control | mean predicted share test: test arm {P['all_pre'][T].mean():.4f}, control arm {P['all_pre'][C].mean():.4f}")
WEIGHTS = {"reweighted on all pre-campaign columns (primary)": P["all_pre"] / (1 - P["all_pre"]), "plain": None, "reweighted on history only": P["history"] / (1 - P["history"])}
PRIMARY = "reweighted on all pre-campaign columns (primary)"
if mode == "score":
    OUT = {"visitors per 1,000 messages": d.response_att.to_numpy().astype(float)}
else:
    OUT = {"placebo: active in the last month, per 1,000": (d.food_share_1m > 0).to_numpy().astype(float), "placebo: women, per 1,000": (d.gender == "Ж").to_numpy().astype(float)}
keepA, keepB = R.rule_a(d).to_numpy(), R.rule_b(d).to_numpy()
recent, many = R.active_15d(d).to_numpy(), (R.receipts_6m(d) > R.MANY_RECEIPTS).to_numpy()
n = len(d)


def eff(mask, y, w):
    """Test mean minus control mean inside mask; control reweighted by w when given. Returns effect, standard error, control mean."""
    t, c = y[mask & T], y[mask & C]
    if w is None:
        return t.mean() - c.mean(), np.sqrt(t.var(ddof=1) / len(t) + c.var(ddof=1) / len(c)), c.mean()
    wc = w[mask & C]; mc = np.sum(wc * c) / wc.sum()
    return t.mean() - mc, np.sqrt(t.var(ddof=1) / len(t) + np.sum(wc ** 2 * (c - mc) ** 2) / wc.sum() ** 2), mc


def reading(gap, se):
    if gap <= 0:
        return "FAILS"
    return "HOLDS" if gap - 1.96 * se > 0 else "SAME DIRECTION, NOT SETTLED"


for oname, y in OUT.items():
    print(f"\n################ {oname}")
    for wname, w in WEIGHTS.items():
        e, se, base = eff(np.ones(n, bool), y, w)
        print(f"everyone, {wname:50s} control rate {base:6.2%} | effect {1000*e:6.1f} ± {1960*se:4.1f}")
    for rname, keep, doc in (("A", keepA, R.rule_a.__doc__), ("B", keepB, R.rule_b.__doc__)):
        print(f"== Rule {rname}: {doc.split(': ', 1)[1]}  (kept {keep.mean():.0%}, dropped {1 - keep.mean():.0%})")
        for wname, w in WEIGHTS.items():
            (ek, sk, bk), (ed, sd, bd) = eff(keep, y, w), eff(~keep, y, w)
            gap, sg = ek - ed, np.hypot(sk, sd)
            print(f"  {wname:50s} kept: control rate {bk:6.2%}, effect {1000*ek:6.1f} ± {1960*sk:4.1f} | dropped: control rate {bd:6.2%}, effect {1000*ed:6.1f} ± {1960*sd:4.1f} | gap {1000*gap:6.1f} ± {1960*sg:4.1f} -> {reading(gap, sg)}")
    print("== The four cells, primary estimate")
    for label, mask in (("not recent, few receipts", ~recent & ~many), ("not recent, many receipts", ~recent & many), ("recent, few receipts", recent & ~many), ("recent, many receipts", recent & many)):
        e, se, base = eff(mask, y, WEIGHTS[PRIMARY])
        print(f"  {label:28s} {mask.mean():4.0%} of clients | control rate {base:6.2%} | effect {1000*e:6.1f} ± {1960*se:4.1f}")

print("\n== Balance of pre-campaign columns inside each side of rule A, before and after the primary weights (share of columns beyond a standardised gap of 2)")
num = [c for c in d.columns if c not in ("group", "gender", "response_att", "response_sms", "response_viber")]
w = WEIGHTS[PRIMARY]
for label, mask in (("kept", keepA), ("dropped", ~keepA)):
    zb, za = [], []
    for c in num:
        v = d[c].to_numpy().astype(float); ok = ~np.isnan(v)
        if v[mask & ok].std() == 0:
            continue
        e0, s0, _ = eff(mask & ok, v, None); e1, s1, _ = eff(mask & ok, v, w)
        zb.append(e0 / s0); za.append(e1 / s1)
    zb, za = np.abs(zb), np.abs(za)
    print(f"  {label:8s} {len(zb)} columns | before: {np.mean(zb > 2):.0%} beyond 2, median {np.median(zb):.2f} | after: {np.mean(za > 2):.0%} beyond 2, median {np.median(za):.2f}")
