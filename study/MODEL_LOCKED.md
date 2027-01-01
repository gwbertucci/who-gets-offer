# X5: one model against the two locked rules

Locked 29 December 2026, before the model scored any held-out client. Checksums in study/LOCK_MODEL.sha256. Wording tidied for publication on 1 January 2027; no rule or number has changed.

## A departure, stated first

RULES_LOCKED.md said that any later idea would be a new rule for a new dataset. There is no other dataset to use: Hillstrom has too few buyers, Lenta and Criteo failed their balance checks and have no basket, and MT-LIFT cannot be had. So the X5 held-out half is used a second time, for one question only. The model and its settings were chosen on the training half by cross-validation (study/out/17_x5_model_cv.txt), without going back to the held-out scores of rules A and B. Those scores had been seen, so this result is secondary evidence.

## The model

"Trees on the uplift" in study/models_x5.py: boosted trees fitted to the uplift in purchases on 25 pre-campaign features, times the client's own average receipt. It had the best average of five candidates over four repeats of five-fold cross-validation. The gap to the runner-up was smaller than the spread between repeats.

It drops the 36% of clients with the lowest scores, the share rule B drops. A second cut drops 54%, the share rule A drops.

## What is asked

1. **Deciding comparison:** at 36% dropped, the difference between the model and rule B in extra revenue kept, rubles per 1,000 clients, with its interval. Only the clients on whom the two disagree count, so the interval is computed on them.
2. The same against rule A at 54%.
3. Kept and dropped sides of the model, as for the rules.
4. Profit per 1,000 clients at a 24.1% margin with an SMS at 2 and at 4 rubles.

## How it is read

- **Model better:** the difference is positive and its interval excludes zero.
- **No clear difference:** the interval includes zero.
- **Model worse:** negative, interval excludes zero.

## Expectations

In cross-validation the model lost about 2,500 rubles per 1,000 clients at 36% dropped; rule B lost 2,800 on the half it was chosen on. Expect no clear difference, with an interval of roughly plus or minus 2,500.
