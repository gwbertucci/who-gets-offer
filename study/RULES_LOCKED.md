# X5 SMS study: locked rules

Locked 8 December 2026, before any held-out outcome was loaded. Chosen on the training half only (study/out/03 to 05). Checksums in study/LOCK.sha256. Wording tidied for publication on 1 January 2027; no rule or number has changed.

## Rules

Inputs are known before the SMS: the date of the client's last purchase and the number of receipts in the purchase history. Days since last purchase are whole days up to 19 March 2019, as in all training-half work. Code: study/rules_x5.py.

- **A (primary):** send the SMS to clients whose last purchase was more than 4 days ago. Drop the rest.
- **B (secondary):** send to everyone except clients who bought in the last 4 days and have more than 15 receipts.

## What the held-out half is asked

For each rule, in the kept group and in the dropped group: extra buyers per 1,000 SMS and rubles per SMS, each with plus or minus 1.96 standard errors. Rubles per SMS assumes a buyer spends their own average past receipt. Then:

1. The gap, kept minus dropped, with its interval. Rubles per SMS is the deciding measure; buyers are reported beside it.
2. Break-even SMS cost for the dropped group at 15%, 25% and 35% margin.
3. Profit against sending to everyone, per 1,000 clients in the base, at an assumed SMS cost of 1, 2 and 3 rubles.
4. The group where A and B disagree: bought in the last 4 days, 15 receipts or fewer.

## How the result is read

- **Holds:** the gap is positive and its interval excludes zero.
- **Same direction, not settled:** the gap is positive but its interval includes zero.
- **Fails:** the gap is zero or negative.

## Expectations, written before looking

Training half, rubles per SMS (study/out/06_scores_train.txt, the dress rehearsal of the scoring script): send to everyone 16.6; A kept 23.0, dropped 12.4; B kept 22.1, dropped 7.8. An earlier figure of 22.5 for B was a weighted average of three groups; 22.1 is the direct estimate.

- A: 4 days was the best of 13 cut-offs and its neighbours gave 20.8. Expect kept near 21, dropped near 12 to 13, a gap of about 8.
- B: the best of several two-variable cuts, so more flattered. Expect kept below 22.1 and dropped above 7.8.
- The gap interval on a half this size is about plus or minus 9 rubles. A true gap of 8 to 10 clears zero only about half the time, so "same direction, not settled" is a likely outcome and is not a failure. Lenta is the next check either way.

## One-way door

`06_score_rules_x5.py holdout` is run once. Nothing in this file or in rules_x5.py changes afterwards. Any later idea is a new rule for a new dataset.
