# Lenta: the X5 rules translated, with an adjusted estimate, locked

Locked 9 December 2026, before Lenta's outcome column (`response_att`, a store visit) was loaded. Checksums in study/LOCK_LENTA.sha256. Wording tidied for publication on 1 January 2027, and "SMS" corrected to "message" here and in the label that `13_score_rules_lenta.py` prints, because Lenta's data does not say which kind was sent; no rule or number has changed.

**This is not a randomised comparison.** Lenta failed its randomisation check (study/out/10_lenta_balance.txt): 80% of pre-campaign columns differ between arms. Whatever comes out is a labelled, adjusted estimate, weaker evidence than X5's held-out half.

## What was established blind (study/out/11_lenta_propensity.txt)

- The arm can barely be predicted from pre-campaign columns (out-of-fold AUC 0.512) and clearly once `response_sms` and `response_viber` are added (0.561). Those two columns carry the arm and are left out of everything.
- Placebo: reweighting control clients to match the test arm on long-run history alone (3 to 12 month columns and static attributes) removes the tilt in the 45 recent-activity columns that the weights never saw (beyond a standardised gap of 2: 80% of columns before, 2% after). So recent activity is treated as pre-campaign, and the rule cells are usable once history is adjusted for.

## Rules (code in study/rules_lenta.py)

- **A (primary):** send only to clients with no purchase in the last 15 days. Drops 48% (X5's rule A drops 54%).
- **B (secondary):** send to everyone except clients who bought in the last 15 days and have more than 17 receipts over six months. Drops 34% (X5's rule B drops 36%).

## Estimates

Extra visitors per 1,000 messages on each side of each rule, three ways:

1. **Primary:** control clients reweighted to the test arm with weights p/(1-p), p being the out-of-fold predicted share of test from all pre-campaign columns except the two response columns (saved in study/out/11_lenta_propensity.npz before the outcome was loaded).
2. Plain difference in means, for comparison.
3. Reweighted on long-run history only.

Standard errors treat the weights as known. Then the gap, kept minus dropped, with its interval, the four cells of recency by frequency, and the balance of pre-campaign columns inside each side after weighting.

**Deciding measure: visitors per 1,000 messages, primary estimate.** Lenta has no basket size, so there is no money measure.

## How the result is read

As on X5. Holds: the gap is positive and its interval excludes zero. Same direction, not settled: positive, interval includes zero. Fails: zero or negative.

## Expectations, written before looking

- Written after Hillstrom was scored at 05:30 the same morning: there the rule failed, with the email's effect on visits flat across recency and spend.
- A paper found while searching gave Lenta's overall response as about 11.9% in the test arm and 10.3% in control, so the plain overall effect should be near 16 per 1,000. The adjusted figure should be lower, because the test arm is the more active one.
- As on Hillstrom, the base rate is low, so there is no ceiling. Expect the rule to fail or reverse: clients who bought recently and often probably visit more with or without a message and have at least as much room to respond.
- Precision: with 687,000 clients the gap should come with about plus or minus 4 per 1,000.

## One-way door

`13_score_rules_lenta.py score` is run once, after `13_score_rules_lenta.py placebo` has shown the code working on pre-campaign columns used as stand-in outcomes.
