"""Training half only: does past spend add to the recency rule, and are the clients away more than 4 days batch shoppers?

Batching shows up as few, large receipts and a long usual gap between purchases, so the rule is crossed with
past spend, with average receipt, and with whether the client is away longer than their own usual gap.
"""
import pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
pd.set_option("display.width", 220)
sp = pd.read_csv(ROOT / "splits/x5_split.csv")
d = pd.read_csv(ROOT / "data/raw/x5/uplift_train.csv.gz").merge(sp[sp.part == "train"], on="client_id")   # held-out half never loaded
d = d.merge(pd.read_csv(ROOT / "eda/x5_purchase_summary.csv", parse_dates=["first", "last"]), on="client_id")
d["basket"] = d.spend / d.n_tx; d["value"] = d.target * d.basket
d["days"] = (pd.Timestamp("2019-03-19") - d["last"]).dt.days
d["gap"] = ((d["last"] - d["first"]).dt.total_seconds() / 86400) / (d.n_tx - 1).where(d.n_tx > 1)   # usual days between receipts
d["rule"] = np.where(d.days > 4, "away > 4 days", "away <= 4 days")

def eff(s, col):
    t, c = s.loc[s.treatment_flg == 1, col], s.loc[s.treatment_flg == 0, col]
    return t.mean() - c.mean(), 1.96 * np.sqrt(t.var() / len(t) + c.var() / len(c))
def cell(label, s):
    u, pu = eff(s, "target"); r, pr = eff(s, "value")
    return {"group": label, "share of all": len(s) / len(d), "buys anyway": s[s.treatment_flg == 0].target.mean(), "avg receipt": s.basket.mean(),
            "buyers/1k": 1000 * u, "+/-": 1000 * pu, "rub/SMS": r, "+/- ": pr}
fmt = {"share of all": 2, "buys anyway": 2, "avg receipt": 0, "buyers/1k": 0, "+/-": 0, "rub/SMS": 1, "+/- ": 1}

print("== Who is inside the rule? Medians")
print(d.groupby("rule")[["n_tx", "spend", "basket", "gap", "days"]].median().round(1).rename(columns={"n_tx": "receipts", "spend": "past spend", "basket": "avg receipt", "gap": "usual gap (days)", "days": "days away"}).to_string())

for var, cut, lo, hi in (("spend", d.spend.median(), "low past spend", "high past spend"), ("basket", d.basket.median(), "small receipts", "large receipts"), ("n_tx", d.n_tx.median(), "few receipts", "many receipts")):
    rows = [cell(f"{r}, {lo if low else hi}", d[(d.rule == r) & ((d[var] <= cut) == low)]) for r in ("away > 4 days", "away <= 4 days") for low in (True, False)]
    print(f"\n== Rule crossed with {var} (cut at the median, {cut:,.0f})"); print(pd.DataFrame(rows).round(fmt).to_string(index=False))

ins = d[(d.days > 4) & d.gap.notna()].copy()
ins["overdue"] = np.where(ins.days > ins.gap, "away longer than usual gap", "within usual gap")
print(f"\n== Inside the rule: is the absence unusual for that client? ({len(ins):,} clients with two or more receipts)")
print(pd.DataFrame([cell(k, s) for k, s in ins.groupby("overdue")]).round(fmt).to_string(index=False))
ins["type"] = np.where(ins.gap > ins.gap.median(), "long usual gap (batch-like)", "short usual gap (frequent)")
print(f"\n== Inside the rule, by usual gap (median {ins.gap.median():.1f} days)")
print(pd.DataFrame([cell(k, s) for k, s in ins.groupby("type")]).round(fmt).to_string(index=False))
print("\ninside the rule, median usual gap by past-spend half:", ins.groupby(ins.spend <= d.spend.median()).gap.median().round(1).rename({True: "low spend", False: "high spend"}).to_dict(),
      "| median avg receipt:", ins.groupby(ins.spend <= d.spend.median()).basket.median().round(0).rename({True: "low spend", False: "high spend"}).to_dict())
