# Why did the rule not travel? A test, with predictions written first

Written 29 December 2026, before the effect was cut by baseline likelihood in any dataset and before any Criteo outcome was loaded. Checksum in study/PREDICTIONS.sha256. Wording tidied for publication on 1 January 2027, and Lenta's contact corrected from "SMS" to "message", because its data does not say which kind was sent; no prediction has changed.

## The claim to test

Written on 9 December and never tested on its own: X5's rule worked because it drops clients who are close to certain to buy anyway. Where nobody is close to certain, dropping the likeliest customers gains nothing.

## How it is tested

For each dataset, a model fitted on control customers only predicts how likely each customer is to act with no contact ("baseline"). Predictions are cross-fitted: nobody is scored by a model that saw their own outcome. Customers are sorted by predicted baseline into ten equal groups, and in each group the actual control rate and the effect of the contact are measured.

| Dataset | Outcome | Contact |
| --- | --- | --- |
| X5 | purchase | SMS |
| Hillstrom | visit | either email |
| Lenta | visit | message, control reweighted as locked on 9 December |
| Criteo | visit | assigned to the advertising group |

## Predictions

1. **X5:** the effect is smaller in the top half by baseline than in the bottom half.
2. **Hillstrom, Lenta, Criteo:** the effect is not smaller in the top half. On Criteo it is clearly larger.
3. **Shape:** the effect rises with baseline while baseline is low and falls once it passes roughly one half.

**Supported** if 1 and 2 hold in all four. **Weakened** if any of the three low-baseline datasets shows a clearly smaller effect in the top half (interval excludes zero).

A second, stricter version is also checked: that each contact shifts everyone's odds by the same factor. If that were so, one number per dataset would give the effect in all ten groups. Expected to fail in detail: on X5 the lightest shoppers already looked more responsive than it allows.

## What had been seen already

X5 by receipts, spend, recency and age; Hillstrom by recency, past spend and past purchases; Lenta in the four cells of recency by receipts. Criteo: no outcome has been loaded, but published work on it reports that the effect is concentrated among likely visitors (from memory, not checked), so prediction 2 for Criteo is not blind.
