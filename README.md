# Who should get the offer?

[![tests](https://github.com/gwbertucci/who-gets-offer/actions/workflows/tests.yml/badge.svg)](https://github.com/gwbertucci/who-gets-offer/actions/workflows/tests.yml)

A shop pays for every text it sends, so the useful question is not who will buy, but who will buy *because of* the text. X5, a Russian grocer, published an experiment on 200,039 clients: half got a text, half did not. This study uses it, and three others, to decide who should get the next one.

**The answer: everyone except the regulars who had just been in.** Leaving them out cuts the texts by 36%. Among 100,020 clients the rule had never seen, a text to one of those regulars earned about 1 rouble of margin, and a text to anyone else about 5. A text costs 2 to 4. (A rouble was worth about 1.5 US cents.)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/worth-dark.svg">
  <img src="docs/images/worth-light.svg" alt="Margin earned by one text: 4.9 roubles for everyone else, 1.0 for regulars who had just been in. A text costs 2 roubles in one part and 4 in two.">
</picture>

- **Why it works.** 84% of those regulars (more than 15 receipts in four months, the last one within 4 days) buy with no text at all. There is little left for a text to change.
- **What it is worth.** With a long text, billed as two, leaving them out adds 1,087 roubles of profit per 1,000 clients (95% range 489 to 1,685) and probably turns a loss into a profit. With a short one, texting everyone already pays, and the gain may be nothing: 361 roubles (−237 to 959).
- **What does not carry over: the rule.** Translated to two other retailers, it failed at both.
- **What does: the reason.** An offer moves people who are undecided. What that predicts was written down first, and held in all four experiments, 14.9 million customers in total.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/four-datasets-dark.svg">
  <img src="docs/images/four-datasets-light.svg" alt="Effect of a contact in four experiments, by the share of people who act with no contact. At X5 it peaks at 53 extra buyers per 1,000 where 48% buy anyway and falls to 10 where 95% do. At Lenta and Criteo nearly everyone sits below half, and the effect grows with that share. At Hillstrom's retailer it is close to flat.">
</picture>

So the first thing to find out about any customer base is how many would have bought anyway. Where most would, leave out the likeliest buyers. Where few would, leave out the least likely. With half the messages, that keeps 69% of the effect at X5, 74% at Lenta and 98% at Criteo. At Hillstrom's retailer, 54%, it hardly matters whom you pick. Only X5 has many customers past one half, so the fall there rests on one experiment.

**Would a model do better?** Not clearly. The best of five, using 25 facts about each client, kept 561 roubles more of extra sales per 1,000 clients than the rule, which uses two. Its range runs from −1,573 to 2,695.

The [full report](docs/report.md) has the method, the money, the tests that failed and the mistakes.

## How it was tested

1. X5's clients were split at random into two halves.
2. Two rules were chosen on the first half. The one above is rule B. Rule A leaves out everyone who bought in the last 4 days. The scripts that led to them, [by days since the last purchase](study/04_rule_recency_train.py) and then [by spend and receipts](study/05_recency_x_spend_train.py), use only that half.
3. The rules and the pass mark were [written down](study/RULES_LOCKED.md), and then each rule was scored once on the second half. Both passed.
4. For the other two retailers, the rules were translated and written down ([Hillstrom](study/RULES_HILLSTROM_LOCKED.md), [Lenta](study/RULES_LENTA_LOCKED.md)), and then scored once. Both failed at both.
5. The predictions for the four experiments were [written down](study/PREDICTIONS_BASELINE.md) before the effect was measured.

## What to be careful with

- **X5 was looked at as a whole before it was split.** The pattern by days since the last purchase was already visible then, so the second half is not a perfectly clean test of it.
- **X5 does not say how it picked who got the text.** The two halves were alike on all 25 facts known beforehand, which is what a random pick looks like.
- **Sales are estimated.** X5 recorded whether a client bought, not how much, so each buyer is assumed to spend their usual receipt. Hillstrom's data has both, and there extra buyers spent about as much as ordinary ones: 1.05 times (0.79 to 1.34).
- **What the text cost and offered is not known.** The price and the margin are public figures, from an operator's price list and X5's annual report. If the text carried a discount, every regular who would have bought anyway costs more, and leaving them out is worth more.
- **Lenta and Criteo are supporting evidence only.** The people they contacted were not quite like the people they left alone, so their figures are adjusted. Criteo also thinned its data on purpose, so its figures show a pattern and not the true size of the effect.

## Run it

It needs Python 3.12, and for the whole study 1.1 GB of downloads and about 8 GB of free memory.

```
git clone https://github.com/gwbertucci/who-gets-offer.git
cd who-gets-offer
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py download
python run.py all
```

`download` fetches the public files and checks what is inside each one. `all` runs the 34 steps from the raw data in a copy, `build/`, and compares every result with the published one. It took 7 minutes on a laptop with 11 cores.

On Windows, make the environment with `py -3.12 -m venv .venv` and activate it with `.venv\Scripts\activate`. On a Mac, LightGBM may ask for `brew install libomp`.

The tests need no download: `python -m pytest tests`. They plant a known effect in made-up customers and check that the study's own scripts find it. They also check the edges of every rule, and that every number on this page and in the report comes from a saved result or a named source.

## What is here

- [docs/report.md](docs/report.md): the whole study
- [study](study): the scripts in the order they ran, the rules and predictions as written down, and the results in [study/out](study/out)
- [eda](eda): the first look at the data, before any rule
- [data](data/README.md): where the data comes from, and what is in it
- `run.py`, `charts.py` and [tests](tests)

## How it was made

I did this with Claude. I decided what to ask and how to test it, and rule A was my pick. Claude wrote the code and ran the numbers, and I checked the results. Rule B came out of the back-and-forth: it started as an idea of mine, and Claude took it further.

## Data and licences

The code is under the [MIT licence](LICENSE). No customer's record is in this repository, only code and totals.

X5, Lenta and Hillstrom published their data without stating a licence. Criteo's is under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), and so are the results made from it here (`18_criteo_check.txt` and the two `19_baseline_criteo` files in `study/out`, and their figures in the pages and charts). It was published with Diemert, Betlei, Renaudin and Amini, *A Large Scale Benchmark for Uplift Modeling*, AdKDD 2018. The companies that published the data have nothing to do with this study.
