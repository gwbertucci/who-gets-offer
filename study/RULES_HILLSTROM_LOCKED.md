# Hillstrom: the X5 rules translated, locked

Locked 9 December 2026, before any Hillstrom outcome was read by recency. Checksums in study/LOCK_HILLSTROM.sha256. Wording tidied for publication on 1 January 2027; no rule or number has changed.

Already seen on Hillstrom before this lock: the overall effect of each email on visits, conversions and spend; conversions by past-spend band, channel, postcode type, new-customer flag and past men's or women's purchase. Not seen: anything by recency, and visits or spend by any segment.

## Translation

Made on pre-treatment columns only. Hillstrom has no days-since-last-purchase and no count of purchases.

- Recency: `recency`, months since last purchase (1 to 12), stands in for days since last purchase.
- Frequency: `history`, dollars spent in the past year, stands in for number of receipts.
- Thresholds match the share of customers each X5 rule drops. X5's rule A drops the most recent 54%: `recency <= 6` covers 57.2% of Hillstrom customers and `recency <= 5` covers 50.0%, so 6 is nearer. X5's "more than 15 receipts" was above the median, so here it is `history` above its median, 158.11 dollars. X5's rule B drops 36%; recent and high-spending is 32.3% here.

Rules (code in study/rules_hillstrom.py):

- **A (primary):** email only customers whose last purchase was more than 6 months ago.
- **B (secondary):** email everyone except customers who bought in the last 6 months and spent more than 158.11 dollars in the past year.

## What is asked

Treatment: either email against no email (primary), then each email on its own.

For each rule, on the kept side and the dropped side: the control visit rate, and the email's effect on visits per 1,000 emails, buyers per 1,000 and dollars per 1,000, each with plus or minus 1.96 standard errors. Then the gap, kept minus dropped, with its interval. Last, for either email only, the four cells of recency by past spend and five bands of months since last purchase.

**Deciding measure: visits, either email.** It is the only outcome with enough volume. Visits are not money, so buyers and dollars are reported beside it; with 578 buyers in the file they are expected to be too noisy to read.

## How the result is read

As on X5. Holds: the gap is positive and its interval excludes zero. Same direction, not settled: positive, interval includes zero. Fails: zero or negative.

## Expectations, written before looking

- Precision: the gap in visits should come with about plus or minus 11 per 1,000, against an overall effect near 60 per 1,000 (from arm sizes and the overall rates already seen).
- X5's rule worked where the dropped clients mostly bought anyway (74% to 84% with no SMS). Hillstrom's control visit rate is about 11%, so there is no ceiling to hit. More likely than not the rule fails here: recent, higher-spending customers may respond to an email as much as the rest, or more.
- If it fails, what carries over from X5 is the procedure (find the group whose return per contact is below its cost), not the rule "drop recent buyers".

## One-way door

`12_score_rules_hillstrom.py score` is run once, after `12_score_rules_hillstrom.py placebo` has shown the code working on pre-treatment columns used as stand-in outcomes.
