"""Hillstrom: which single email is best to send to everyone, and how much is it worth per email?

Three options were randomised: the men's email, the women's email, no email. All 64,000 customers are used: with only
two emails to choose between there is no search to protect against. Section 5 is a description, not a tested rule.
"""
import pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
pd.set_option("display.width", 220)
h = pd.read_csv(ROOT / "data/raw/hillstrom/hillstorm_no_indices.csv.gz")
ARM, NONE, MEN, WOMEN = "segment", "No E-Mail", "Mens E-Mail", "Womens E-Mail"
OUT = {"visit": ("visits", 1000, ".1f"), "conversion": ("buyers", 1000, ".1f"), "spend": ("dollars", 1000, ".0f")}
MARGINS = (0.20, 0.35, 0.50)          # assumed: the retailer's margin is not in the data


def diff(a, b, col, s=h):
    x, y = s.loc[s[ARM] == a, col], s.loc[s[ARM] == b, col]
    return x.mean() - y.mean(), np.sqrt(x.var() / len(x) + y.var() / len(y))


def row(label, a, b, s=h):
    txt = f"  {label:28s}"
    for col, (name, scale, f) in OUT.items():
        e, se = diff(a, b, col, s); txt += f" | {name} {format(scale * e, f):>6s} ± {format(scale * 1.96 * se, f):>5s}"
    return txt


def bootstrap_arm_means(df, cols, n_boot=4000, seed=20261209):
    """Resample customers inside each arm. Returns {arm: array of resampled means, one row per resample, one column per outcome}."""
    rng = np.random.default_rng(seed); out = {}
    for arm, s in df.groupby(ARM):
        v = s[cols].to_numpy(float); n = len(v)
        out[arm] = np.stack([v[rng.integers(0, n, n)].mean(axis=0) for _ in range(n_boot)])
    return out


print(f"{len(h):,} customers | arms: {h[ARM].value_counts().to_dict()}")
print("\n== 1. Each email against no email, per 1,000 emails")
print(row("men's email", MEN, NONE)); print(row("women's email", WOMEN, NONE))

print("\n== 2. Head to head: men's email minus women's email, per 1,000 emails (the two email arms compared directly)")
print(row("men's minus women's", MEN, WOMEN))
B = bootstrap_arm_means(h, ["visit", "conversion", "spend"])
ahead = (B[MEN] > B[WOMEN]).mean(axis=0)
print(f"  share of 4,000 resamples in which the men's email is ahead: visits {ahead[0]:.1%}, buyers {ahead[1]:.1%}, dollars {ahead[2]:.1%}")
print(f"  share in which each option is the best of the three on dollars: men's {((B[MEN][:, 2] > B[WOMEN][:, 2]) & (B[MEN][:, 2] > B[NONE][:, 2])).mean():.1%},"
      f" women's {((B[WOMEN][:, 2] > B[MEN][:, 2]) & (B[WOMEN][:, 2] > B[NONE][:, 2])).mean():.1%}, no email {((B[NONE][:, 2] > B[MEN][:, 2]) & (B[NONE][:, 2] > B[WOMEN][:, 2])).mean():.1%}")

print("\n== 3. Money: margin earned per email before its cost, in cents. This is the most worth spending on one email.")
for label, a, b in (("men's email", MEN, NONE), ("women's email", WOMEN, NONE), ("men's instead of women's", MEN, WOMEN)):
    e, se = diff(a, b, "spend")
    print(f"  {label:26s} " + " | ".join(f"margin {m:.0%}: {100*m*e:5.1f} ({100*m*(e-1.96*se):5.1f} to {100*m*(e+1.96*se):5.1f})" for m in MARGINS))

print("\n== 4. What the lead is made of: value per extra buyer, and how it compares with an ordinary buyer's spend")
ordinary = h[(h[ARM] == NONE) & (h.conversion == 1)].spend.mean()
either = (B[MEN] + B[WOMEN]) / 2            # the two email arms are the same size to within 0.4%
for label, arr in (("men's email", B[MEN]), ("women's email", B[WOMEN]), ("either email", either)):
    vpb = (arr[:, 2] - B[NONE][:, 2]) / (arr[:, 1] - B[NONE][:, 1])
    lo, mid, hi = np.percentile(vpb, [2.5, 50, 97.5])
    print(f"  {label:14s} {mid:5.0f} dollars per extra buyer (95% interval {lo:.0f} to {hi:.0f}) | as a multiple of an ordinary buyer's {ordinary:.0f} dollars: {mid/ordinary:.2f} ({lo/ordinary:.2f} to {hi/ordinary:.2f})")

print("\n== 5. Does the men's email lead for every kind of past buyer? Description only: conversions by these groups were already seen in November.")
kind = np.select([(h.mens == 1) & (h.womens == 1), h.mens == 1, h.womens == 1], ["bought both", "bought men's only", "bought women's only"], "neither")
for k in ("bought men's only", "bought women's only", "bought both"):
    s = h[kind == k]
    print(f" {k} ({len(s):,} customers, {len(s)/len(h):.0%}); control visit rate {s[s[ARM] == NONE].visit.mean():.1%}")
    print(row("men's email", MEN, NONE, s)); print(row("women's email", WOMEN, NONE, s)); print(row("men's minus women's", MEN, WOMEN, s))

print("\n== 6. Valuing X5 the second way: if an extra buyer is worth this multiple of an ordinary basket")
x5 = pd.read_csv(ROOT / "study/out/06_scores_holdout.csv")
vpb = (either[:, 2] - B[NONE][:, 2]) / (either[:, 1] - B[NONE][:, 1]) / ordinary
lo, mid, hi = np.percentile(vpb, [2.5, 50, 97.5])
print(f"  multiple measured on Hillstrom, either email: {mid:.2f} ({lo:.2f} to {hi:.2f}). X5 assumed 1.00.")
for _, r in x5[x5.group.isin(["everyone", "kept (SMS sent)", "dropped (no SMS)"])].iterrows():
    print(f"  X5 held-out, rule {r['rule']:3s} {r['group']:18s} rubles per SMS as assumed {r.rubles_per_sms:5.1f} | at the Hillstrom multiple {mid*r.rubles_per_sms:5.1f} (from {lo*r.rubles_per_sms:5.1f} to {hi*r.rubles_per_sms:5.1f})")
