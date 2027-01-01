# The full report

The [front page](../README.md) has the short version. This is the whole study: the question, the data, the tests, the money, and what went wrong.

- [The answer](#the-answer)
- [The question](#the-question)
- [The process](#the-process)
- [The data](#the-data)
- [Checks before any result](#checks-before-any-result)
- [Does the offer work?](#does-the-offer-work)
- [Who responds?](#who-responds)
- [Choosing a rule and testing it](#choosing-a-rule-and-testing-it)
- [Is it worth it?](#is-it-worth-it)
- [Does a model beat the rule?](#does-a-model-beat-the-rule)
- [Does the rule travel?](#does-the-rule-travel)
- [How it was checked](#how-it-was-checked)
- [Limits, and what went wrong](#limits-and-what-went-wrong)
- [Sources](#sources)

## The answer

**Send the offer to people who are undecided.** The customers most likely to buy often buy anyway, and paying to contact them returns little.

- **What to send.** In the email experiment, the men's email. It brings 6.8 extra buyers per 1,000 (± 1.8), more than twice the women's.
- **Whom to contact.** At X5, everyone except clients who bought in the last 4 days and shop often. Those are 36% of clients. They bring in 4 roubles of extra sales per text, against 20 for the rest.
- **When that pays.** When the text is billed as two. Leaving that group out is then worth 1,087 roubles per 1,000 clients (489 to 1,685), enough to turn a likely loss into a likely profit. When it is billed as one, sending to everyone already pays and the gain may be nothing.
- **What carries over.** The reason, not the rule. The rule failed at two other retailers. What the reason predicts held in all four experiments, 14.9 million customers in total.

## The question

A retailer pays for every offer it sends, so the useful question is "who buys *because of* it?", not "who buys?". The two have different answers, and it is easy to answer the second while meaning the first.

| | Buys with the offer | Does not buy with the offer |
| --- | --- | --- |
| **Buys without it** | Would have bought anyway. The offer is wasted | Put off by it. The offer loses a sale |
| **Does not buy without it** | Persuaded. The only one worth paying for | Never buys. The offer is wasted |

Nobody can be seen both with and without the offer, so no single customer can be put in one of these boxes. Groups can be compared. Send the offer to half, picked at random, hold it back from the other half, and the difference in buying is the effect. That difference is called *uplift*.

A model that predicts who will buy finds the people who would have bought anyway. It spends the budget where it changes least.

## The process

Seven steps, with one line that nobody crosses backwards. Everything above it is exploration. Everything below it is a test.

1. Look at the data.
2. Check that the people contacted and the people left alone were alike beforehand.
3. Split X5's clients at random into two halves.
4. Choose the rules on the first half.
5. Lock the rules, the pass mark and the scoring script.

---

6. Score each rule once, on the second half.
7. Take the rules to other retailers, and find out why they work or fail there.

The lock matters because a rule picked for looking good on some customers will, on average, look worse on others. Some of what made it look good was luck. Scoring it once, on customers it has never seen, takes the luck out.

Two conventions hold throughout. "±" and ranges in brackets are 95% intervals. The effect of a contact is given per 1,000 people contacted: buyers among them, minus buyers among the same number of people left alone.

## The data

Four public experiments, each with people who were contacted and people who were not. No single one can answer the whole question, which is why there are four.

| | Contact | Customers | Recorded afterwards | Used here for |
| --- | --- | --- | --- | --- |
| [X5](https://ods.ai/competitions/x5-retailhero-uplift-modeling/data), Russian grocer | A text, or none | 200,039 | Purchase, yes or no | Whom to contact |
| [Hillstrom](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html), an unnamed retailer | One of two emails, or none | 64,000 | Visit, purchase and spend over two weeks | Which offer is best, and what an extra buyer spends |
| [Lenta](https://www.uplift-modeling.com/en/latest/api/datasets/fetch_lenta.html), Russian grocer | A message, or none. The release does not say which kind | 687,029 | Store visit, yes or no | Whether the rule travels |
| [Criteo](https://huggingface.co/datasets/criteo/criteo-uplift), online advertising | Adverts, or none | 13,979,592 | Site visit, yes or no | Why it does or does not |

X5 is the core of the study. It comes with 45.8 million lines of receipts from before the text, so each client's last visit, number of receipts and usual receipt are known. It does not record what clients spent afterwards, or say what the text offered.

Hillstrom's is the reverse. It records what customers spent, but only 578 bought, too few to say who responds.

## Checks before any result

Two of the four fail the first check: the people contacted were not quite like the people left alone. If two groups differ before the offer, the gap after it is no longer the effect of the offer.

The check counts how many facts known beforehand differ between the groups by more than chance allows. About 5% should. It also asks whether a model can guess who was contacted. If the pick was random it cannot, and scores 0.50.

| | Facts compared | Differ by more than chance | Largest gap, in standard deviations | Model guessing who was contacted | Verdict |
| --- | --- | --- | --- | --- | --- |
| Hillstrom | 11 | 0 | 0.01 | 0.50 | Passes |
| X5 | 25 | 0 | 0.01 | 0.50 | Passes |
| Lenta | 190 | 80% | 0.03 | 0.51 | Fails |
| Criteo | 12 | 100% | 0.05 | 0.51 | Fails |

The gaps in Lenta and Criteo are small, but so are the effects being measured. Both are kept as supporting evidence only. The people they left alone are reweighted to look like the people they contacted, and every figure from them is labelled as adjusted. What to do with a dataset that fails was settled before any of its results was opened.

X5 calls its data an experiment with a control group, but does not say how it picked who got the text. Passing this check is what a random pick looks like.

## Does the offer work?

Yes, in both experiments that pass. In the email experiment, the men's email is the better of the two.

| Extra per 1,000 emails | Visits | Buyers | Dollars |
| --- | --- | --- | --- |
| Men's email, against none | 76.6 ± 6.6 | 6.8 ± 1.8 | 770 ± 285 |
| Women's email, against none | 45.2 ± 6.3 | 3.1 ± 1.6 | 424 ± 255 |
| Men's against women's | 31.4 ± 7.1 | 3.7 ± 2.0 | 345 ± 313 |

The dollar ranges of the two emails overlap, yet the direct comparison in the last row is clear of zero. Both emails were measured against the same customers without one, and in the direct comparison that shared noise drops out.

At a margin of 35%, an assumption, the men's email earns 27 cents before its cost (17 to 37). An email costs far less than that to send, so the only real decision is which one. The men's also ties with the women's among customers who had only ever bought women's goods, so matching the email to past purchases would not beat sending the men's to everyone.

At X5, 63.65% of clients bought after the text and 60.33% without it: **33 extra buyers per 1,000 texts** (± 4).

## Who responds?

Light shoppers do.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/who-responds-dark.svg">
  <img src="images/who-responds-light.svg" alt="Extra buyers per 1,000 texts at X5, by number of receipts: 45 and 46 among the two lightest fifths of clients, then 31, 23 and 13. The share who buy with no text rises from 31% to 89%.">
</picture>

Among the clients who shop most, 89% buy with no text, and it adds only 13 buyers per 1,000. Among those who shop least it adds 45.

Eight facts known before the text were screened on the first half, by comparing the effect in the lower and upper half of each. Number of receipts, days since the last purchase, average receipt and age sorted clients in both buyers and sales. Past spend and age of the loyalty card sorted buyers only. Stores visited and gender sorted neither.

Two traps turned up on the way:

- **A group can look different only because of who is in it.** Clients of unknown gender seemed less engaged. Compared with clients who shop as often, they are not.
- **Buyers and money can disagree.** Low spenders respond more often, but their receipts are small, so extra sales per text are not clearly different at any level of past spend.

## Choosing a rule and testing it

Two rules were chosen on one half of X5's clients, locked, and then scored once on the other half. Both held: the clients they leave out bring in clearly less per text than the clients they send to.

- **Rule A:** send only to clients who last bought more than 4 days ago.
- **Rule B:** send to everyone except clients who bought in the last 4 days *and* have more than 15 receipts.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/both-halves-dark.svg">
  <img src="images/both-halves-light.svg" alt="Extra sales per text at X5, in roubles. On the half they had never seen, rule A sends to clients worth 22.6 and leaves out clients worth 7.9. Rule B sends to clients worth 20.3 and leaves out clients worth 4.2. The half they were chosen on shows the same order.">
</picture>

On the second half, the gap between the two groups is 14.7 roubles of extra sales per text for rule A (± 8.7) and 16.1 for rule B (± 8.9). The pass mark, written beforehand, was a gap above zero with a range that excludes zero.

Sales per text assume that a client who buys spends their usual receipt. The email experiment supports that: there, an extra buyer spends 1.05 times what an ordinary buyer does (0.79 to 1.34).

The group left out is the one to look at. A rule always looks good on the customers it keeps. Whether it is right depends on what it leaves behind.

## Is it worth it?

That depends on the length of the text. With one part, sending to everyone pays. With two it probably loses money, and either rule earns it back.

A text in Cyrillic holds 70 characters. Anything longer is billed as two parts or more. One operator's price list put a part at [1.77 to 1.98 roubles before VAT in March 2019](https://moskva.beeline.ru/business/news/izmenenie-stoimosti-rassilki-sms-na-tele2-i-megafon/). X5's own price is not public. A rouble was then worth about 1.5 US cents, at [64.67 to the dollar](https://www.cbr.ru/eng/currency_base/daily/?UniDbQuery.Posted=True&UniDbQuery.To=19.03.2019).

Profit per 1,000 clients, in roubles, at X5's [gross margin of 24.1%](https://ar2018.x5.ru/en/strategic-report/financial-review):

| | Send to everyone | Rule A | Rule B | Rule B's gain over everyone |
| --- | --- | --- | --- | --- |
| One part, 2 roubles | +1,518 | +1,573 | **+1,879** | +361 (−237 to +959) |
| Two parts, 4 roubles | −482 | **+654** | +605 | +1,087 (+489 to +1,685) |

Rule B is the one to use. It wins or nearly ties at both prices, and it leaves out fewer clients. With two parts its gain is clear, although the loss and the profit on either side of it are best estimates that could each cross zero. With one part the gain itself could be zero.

The same result as the margin a retailer needs before a text pays for itself:

| | Share of clients | One part, 2 roubles | Two parts, 4 roubles |
| --- | --- | --- | --- |
| Everyone | 100% | 14% | 27% |
| Rule A sends to these | 46% | 9% | 18% |
| Rule A leaves these out | 54% | 25% | 51% |
| Rule B sends to these | 64% | 10% | 20% |
| Rule B leaves these out | 36% | 48% | 96% |

The figure for everyone is adjusted. In the second half, 54.25% of the clients who got the text had bought in the last 4 days, against 53.78% of the others, an accident of the split. Weighting the two to match moves extra sales from 15.2 roubles per text to 14.6. A rule's profit is that of everyone plus the rule's gain.

One thing could change this. If the text carried a discount, every client who would have bought anyway and used it is a cost, and leaving out the near-certain buyers is worth far more.

## Does a model beat the rule?

Not clearly. A model that weighs 25 facts about each client kept 561 roubles more of extra sales per 1,000 clients than rule B, with both sending to the same share. The range is ± 2,134, so the true edge may be nothing.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/model-curve-dark.svg">
  <img src="images/model-curve-light.svg" alt="Extra sales per 1,000 clients at X5 by share of clients sent a text. The model's choice rises above a random choice at every share. Rule B, sending to 64%, sits just under the model's line. Rule A, sending to 46%, sits further below.">
</picture>

Five kinds of model were compared on the first half. The best was locked and scored once on the second. At X5's margin its edge over rule B is worth about 135 roubles of profit per 1,000 clients if it is real, and about 650 at the very top of the range. Rule B needs two fields and fits in a sentence.

What the model learned supports the rule. The clients it leaves out have a median of 28 receipts and bought 2 days ago, against 11 receipts and 7 days for those it sends to. It adds one thing the rule ignores, the usual receipt: 284 roubles against 483.

This is weaker evidence than the rules' own test, because the second half had already been used once. The chart uses adjusted figures, in which the clients kept and left out add up to the whole. They are kinder to the model: 1,011 ± 1,476 over rule B, and 2,368 ± 2,150 over rule A, which does clear zero.

## Does the rule travel?

No, but the reason it works does. Both rules were translated to Hillstrom's and Lenta's customers before any result there had been read by time since the last purchase, locked, and scored once on each. Both failed at both. The table shows rule A.

| | X5 | Hillstrom | Lenta (adjusted) |
| --- | --- | --- | --- |
| "Recently" means | the last 4 days | the last 6 months | the last 15 days |
| Sends to: had not bought recently | 41 ± 9 | 60 ± 8 | 4.3 ± 1.5 |
| Leaves out: had bought recently | 28 ± 7 | 62 ± 8 | 7.2 ± 3.1 |
| Of those left out, would act anyway | 74.1% | 12.5% | 17.6% |
| Verdict | Holds | Fails | Fails |

The middle rows are extra purchases (X5) or visits (the other two) per 1,000 people contacted.

### Why it fails

The rule was never really about recent purchases. It works by leaving out people who are nearly certain to buy, and only X5 has many of those.

To test that, every customer in the four experiments was scored on how likely they were to act with no contact at all, and the effect was measured group by group. What each experiment should show was written down first, and it held in all four.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/four-datasets-dark.svg">
  <img src="images/four-datasets-light.svg" alt="Effect of a contact in four experiments, by the share of people who act with no contact. At X5 it peaks where 48% buy anyway and falls to 10 per 1,000 where 95% do. At Lenta and Criteo nearly everyone sits below half, and the effect grows with that share. At Hillstrom's retailer it is close to flat.">
</picture>

At X5 the effect peaks at 53 extra buyers per 1,000 where 48% buy anyway, and falls to 10 where 95% do. Lenta and Criteo sit almost entirely below half, so there the likelier customers respond *more*. Lenta's likeliest tenth breaks that pattern, but its range is too wide to say. Hillstrom's is close to flat. An email brings visits by being clicked, which may be why (a reading, not tested).

Only X5 has customers on both sides of half, so the fall beyond it rests on one experiment.

### The version that travels

Find out where your customers sit against one half. Above it, leave out the likeliest. Below it, leave out the least likely.

| | Would act anyway | Half worth contacting | Share of the effect kept with half the messages |
| --- | --- | --- | --- |
| X5 | 21% to 95% | The less likely | 69% |
| Lenta | 1% to 40% | The likelier | 74% |
| Criteo | 0% to 32% | The likelier | 98% |
| Hillstrom | 2% to 20% | Hardly matters | 54% |

The usual advice, to target the customers most likely to buy, is right at Criteo and wrong at X5.

## How it was checked

- **Dry runs.** The scoring scripts for Hillstrom and Lenta were first run on facts from before the campaign in place of the result, where no contact can have had an effect. No rule passed.
- **A second route.** X5's scores were worked out again by another script, with ranges from 2,000 random resamples instead of a formula. Both rules held there too ([the printout](../study/out/07_check_holdout.txt)).
- **A planted effect.** The tests make up customers with a known effect, larger among light shoppers, and run the study's own scripts on them. The scripts find it. With the same effect for everyone, no rule passes.
- **From the raw files.** Running everything again in a clean copy gave the same 43 result files, digit for digit.

## Limits, and what went wrong

The money figures for X5 rest on assumptions, and the study made mistakes that are worth showing.

### What it cannot say

- **What clients spent after the text.** X5 records only whether they bought. Their usual receipt stands in.
- **What the text offered.** A discount would raise the cost of contacting clients who buy anyway.
- **What X5 paid.** The price comes from a public price list. The margin comes from the annual report, and is a little high for this use because receipts include VAT.
- **Whether purchases were only brought forward.** The periods are too short to tell.
- **Anything cleanly causal from Lenta or Criteo.** Their groups differed before the contact, so those figures are adjusted. Criteo also thinned its data unevenly, on purpose, so its figures show a pattern and not the true size of the effect.

### What went wrong

- **X5 was explored before it was split.** The pattern by days since the last purchase was first seen on all clients, so the second half is not a fully clean test of it.
- **The split ignored that pattern.** One half showed 31 extra buyers per 1,000 and the other 35. Corrected for days since the last purchase, both show 33.
- **Sales by group were first computed with a shortcut,** multiplying two averages. It gave the clients who shop most 4.7 roubles per text. The right figure is 1.5. No rule or score used it.
- **The second half was used twice,** for the rules and later for the model. The first lock file said it would not be.
- **Three written expectations were wrong.** Rule A's gap was expected to shrink to about 8 roubles and came out at 14.7. Lenta's overall effect was expected near 16 per 1,000 and came out at 7.5. One equal shift in everyone's odds was expected not to fit X5, and it does.
- **Not every prediction that held was blind.** X5 had already been cut by number of receipts, and published work points the same way on Criteo.
- **It was not preregistered.** The rules and the pass marks were written down before the scoring, but not in a public registry.

## Sources

- Data: [X5 RetailHero](https://ods.ai/competitions/x5-retailhero-uplift-modeling/data), [Hillstrom](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html), [Lenta](https://www.uplift-modeling.com/en/latest/api/datasets/fetch_lenta.html) and [Criteo](https://huggingface.co/datasets/criteo/criteo-uplift). [data/README.md](../data/README.md) has what is in each, and the licences.
- Price of a text: [Beeline's notice for March 2019](https://moskva.beeline.ru/business/news/izmenenie-stoimosti-rassilki-sms-na-tele2-i-megafon/)
- Margin: [X5's annual report for 2018, financial review](https://ar2018.x5.ru/en/strategic-report/financial-review)
- Value of a rouble: [the Bank of Russia's rate for 19 March 2019](https://www.cbr.ru/eng/currency_base/daily/?UniDbQuery.Posted=True&UniDbQuery.To=19.03.2019)
- Every figure here comes from a printout or a table in [study/out](../study/out) or [eda](../eda).
