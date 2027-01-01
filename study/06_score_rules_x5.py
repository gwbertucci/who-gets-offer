"""Score the locked rules on one half of the X5 split.

  python 06_score_rules_x5.py train     dress rehearsal: must reproduce the training-half figures
  python 06_score_rules_x5.py holdout   one-way: run once, after study/LOCK.sha256 exists

The same code runs on both halves, so the only new thing when the held-out half is opened is the data.
"""
import hashlib, pathlib, sys
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "study"))
import rules_x5 as R

part = sys.argv[1]
assert part in ("train", "holdout")
sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
assert sha(ROOT / "splits/x5_split.csv") == "5913a589f1daa9e958bdad57ab4ec3877a86c56e92c57fb204f09165766fda4d", "split file changed"
if part == "holdout":
    lock = dict(line.split()[::-1] for line in (ROOT / "study/LOCK.sha256").read_text().splitlines() if line.strip())
    for name in ("rules_x5.py", "RULES_LOCKED.md", "06_score_rules_x5.py"):
        assert sha(ROOT / "study" / name) == lock[name], f"{name} changed after the lock"
    print("lock verified: rules, criteria and this script are unchanged since the lock\n")

MARGINS, COSTS = (0.15, 0.25, 0.35), (1.0, 2.0, 3.0)

sp = pd.read_csv(ROOT / "splits/x5_split.csv")
d = pd.read_csv(ROOT / "data/raw/x5/uplift_train.csv.gz").merge(sp[sp.part == part], on="client_id")   # only the requested half is loaded
d = d.merge(pd.read_csv(ROOT / "eda/x5_purchase_summary.csv", parse_dates=["first", "last"]), on="client_id")
d["basket"] = d.spend / d.n_tx
d["value"] = d.target * d.basket        # assumed: a buyer spends their own average past receipt
n = len(d)
out = []


def eff(s, col):
    """Difference in means, SMS minus control, and its standard error."""
    t, c = s.loc[s.treatment_flg == 1, col], s.loc[s.treatment_flg == 0, col]
    return t.mean() - c.mean(), np.sqrt(t.var() / len(t) + c.var() / len(c))


def line(rule, group, s):
    u, su = eff(s, "target"); r, sr = eff(s, "value")
    base = s[s.treatment_flg == 0].target.mean()
    print(f"  {group:32s} {len(s):7,} clients ({len(s)/n:4.0%}) | buys anyway {base:4.0%} | extra buyers per 1,000 SMS {1000*u:5.1f} ± {1960*su:4.1f} | rubles per SMS {r:5.1f} ± {1.96*sr:4.1f}")
    out.append({"part": part, "rule": rule, "group": group, "clients": len(s), "share": len(s) / n, "buys_anyway": base,
                "buyers_per_1000": 1000 * u, "buyers_pm": 1960 * su, "rubles_per_sms": r, "rubles_pm": 1.96 * sr})
    return u, su, r, sr


def reading(gap, se):
    if gap <= 0:
        return "FAILS"
    return "HOLDS" if gap - 1.96 * se > 0 else "SAME DIRECTION, NOT SETTLED"


print(f"X5, {part} half: {n:,} clients, {int(d.treatment_flg.sum()):,} SMS / {int((1 - d.treatment_flg).sum()):,} control\n")
print("== Send to everyone")
line("all", "everyone", d)

for name, fn in (("A", R.rule_a), ("B", R.rule_b)):
    keep = fn(d)
    print(f"\n== Rule {name}: {fn.__doc__.split(': ', 1)[1]}")
    uk, suk, rk, srk = line(name, "kept (SMS sent)", d[keep])
    ud, sud, rd, srd = line(name, "dropped (no SMS)", d[~keep])
    gu, sgu = uk - ud, np.hypot(suk, sud)
    gr, sgr = rk - rd, np.hypot(srk, srd)
    print(f"  gap kept minus dropped: rubles per SMS {gr:5.1f} ± {1.96*sgr:4.1f}  -> {reading(gr, sgr)}")
    print(f"                          buyers per 1,000 SMS {1000*gu:5.1f} ± {1960*sgu:4.1f}  -> {reading(gu, sgu)}")
    out.append({"part": part, "rule": name, "group": "gap kept minus dropped", "buyers_per_1000": 1000 * gu, "buyers_pm": 1960 * sgu,
                "rubles_per_sms": gr, "rubles_pm": 1.96 * sgr, "reading": reading(gr, sgr)})
    print("  break-even SMS cost for the dropped group (dropping pays only if an SMS costs more):")
    for m in MARGINS:
        print(f"    margin {m:.0%}: {m*rd:4.1f} rubles (range {m*(rd-1.96*srd):4.1f} to {m*(rd+1.96*srd):4.1f})")
    print("  profit against sending to everyone, rubles per 1,000 clients in the base (positive = the rule earns more):")
    share_d = (~keep).mean()
    for m in MARGINS:
        cells = "   ".join(f"SMS at {c:.0f}: {1000*share_d*(c - m*rd):+7.0f} ({1000*share_d*(c - m*(rd+1.96*srd)):+6.0f} to {1000*share_d*(c - m*(rd-1.96*srd)):+6.0f})" for c in COSTS)
        print(f"    margin {m:.0%}:  {cells}")

print("\n== Where A and B disagree: bought in the last 4 days, 15 receipts or fewer (A drops them, B sends)")
line("A vs B", "recent but infrequent", d[R.rule_b(d) & ~R.rule_a(d)])

pd.DataFrame(out).to_csv(ROOT / f"study/out/06_scores_{part}.csv", index=False)
