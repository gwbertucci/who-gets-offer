"""Score the translated rules on Hillstrom.

  python 12_score_rules_hillstrom.py placebo   rehearsal: pre-treatment columns stand in for outcomes, so every "effect" should be zero
  python 12_score_rules_hillstrom.py score     one-way: run once, after study/LOCK_HILLSTROM.sha256 exists
"""
import hashlib, pathlib, sys
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "study"))
import rules_hillstrom as R

mode = sys.argv[1]
assert mode in ("placebo", "score")
if mode == "score":
    sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
    lock = dict(line.split()[::-1] for line in (ROOT / "study/LOCK_HILLSTROM.sha256").read_text().splitlines() if line.strip())
    for name in ("rules_hillstrom.py", "RULES_HILLSTROM_LOCKED.md", "12_score_rules_hillstrom.py"):
        assert sha(ROOT / "study" / name) == lock[name], f"{name} changed after the lock"
    print("lock verified: rules, criteria and this script are unchanged since the lock\n")

PRE = ["recency", "history", "mens", "womens", "newbie", "segment"]
OUT = {"placebo": {"newbie": ("new customers per 1,000", 1000), "mens": ("past men's buyers per 1,000", 1000)},
       "score": {"visit": ("visits per 1,000", 1000), "conversion": ("buyers per 1,000", 1000), "spend": ("dollars per 1,000", 1000)}}[mode]
d = pd.read_csv(ROOT / "data/raw/hillstrom/hillstorm_no_indices.csv.gz", usecols=list(dict.fromkeys(PRE + list(OUT))))   # only the columns this mode needs
CONTROL = "No E-Mail"
TREATMENTS = {"either email": ["Mens E-Mail", "Womens E-Mail"], "men's email": ["Mens E-Mail"], "women's email": ["Womens E-Mail"]}
n = len(d)
first = list(OUT)[0]


def eff(s, col, arms):
    t, c = s.loc[s.segment.isin(arms), col], s.loc[s.segment == CONTROL, col]
    return t.mean() - c.mean(), np.sqrt(t.var() / len(t) + c.var() / len(c))


def reading(gap, se):
    if gap <= 0:
        return "FAILS"
    return "HOLDS" if gap - 1.96 * se > 0 else "SAME DIRECTION, NOT SETTLED"


def line(label, s, arms):
    base = s.loc[s.segment == CONTROL, first].mean()
    txt = f"  {label:34s} {len(s):6,} customers ({len(s)/n:4.0%}) | control rate of the first outcome {base:5.1%}"
    res = {}
    for col, (name, scale) in OUT.items():
        e, se = eff(s, col, arms); res[col] = (e, se)
        txt += f" | {name} {scale*e:7.1f} ± {scale*1.96*se:5.1f}"
    print(txt)
    return res


print(f"Hillstrom, mode {mode}: {n:,} customers | outcomes: {[v[0] for v in OUT.values()]}")
for tname, arms in TREATMENTS.items():
    print(f"\n######## {tname} against no email")
    line("everyone", d, arms)
    for name, fn in (("A", R.rule_a), ("B", R.rule_b)):
        keep = fn(d)
        print(f"== Rule {name}: {fn.__doc__.split(': ', 1)[1]}")
        k = line("kept (emailed)", d[keep], arms); x = line("dropped (not emailed)", d[~keep], arms)
        for col, (oname, scale) in OUT.items():
            gap, se = k[col][0] - x[col][0], np.hypot(k[col][1], x[col][1])
            print(f"     gap kept minus dropped, {oname:28s} {scale*gap:7.1f} ± {scale*1.96*se:5.1f}  -> {reading(gap, se)}")
    if tname == "either email":
        print("== The four cells of recency by past spend")
        rec, hi = d.recency <= R.RECENT_MONTHS, d.history > R.HIGH_SPEND
        for label, mask in (("not recent, low spend", ~rec & ~hi), ("not recent, high spend", ~rec & hi), ("recent, low spend", rec & ~hi), ("recent, high spend", rec & hi)):
            line(label, d[mask], arms)
        print("== By month since last purchase")
        for lo, hi_ in ((1, 1), (2, 3), (4, 6), (7, 9), (10, 12)):
            line(f"last purchase {lo} to {hi_} months ago" if lo != hi_ else f"last purchase {lo} month ago", d[d.recency.between(lo, hi_)], arms)
