# The data

Four public experiments. In each, some customers were contacted and some were left alone. `python run.py download` puts the files in `data/raw`, which stays out of the repository.

| | Who was contacted, and how | Customers | Contacted | Recorded afterwards |
| --- | --- | --- | --- | --- |
| X5, Russian grocer | loyalty-card clients, by text | 200,039 | 99,981 | a purchase, yes or no |
| Hillstrom, an unnamed retailer | customers who had bought in the past year, by one of two emails | 64,000 | 42,694 | visit, purchase and dollars spent over two weeks |
| Lenta, Russian grocer | clients, by a message (the release does not say which kind) | 687,029 | 515,892 | a store visit, yes or no |
| Criteo, online advertising | web users, by adverts | 13,979,592 | 85% | a site visit and a conversion |

The files come from the copies kept by the [scikit-uplift](https://github.com/maks-sh/scikit-uplift-data) project. `run.py` checks each one by the SHA-256 of its unpacked contents.

- **X5**, from the [RetailHero competition](https://ods.ai/competitions/x5-retailhero-uplift-modeling/data): `uplift_train.csv.gz` (the experiment), `clients.csv.gz` (400,162 clients: card dates, age, gender) and `purchases.csv.gz` (45,786,568 lines of receipts from 21 November 2018 to 18 March 2019, before the text). It does not say how the half that got the text was picked, what the text offered, or what clients spent after it.
- **Hillstrom**, from [Kevin Hillstrom's MineThatData challenge](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html) of 2008: `hillstorm_no_indices.csv.gz`. The misspelling is the file's own.
- **Lenta**, from the [BigTarget hackathon of 2020](https://www.uplift-modeling.com/en/latest/api/datasets/fetch_lenta.html): `lenta_dataset.csv.gz`, with 190 columns known before the campaign.
- **Criteo**, from [Criteo AI Lab](https://huggingface.co/datasets/criteo/criteo-uplift), version 2.1: `criteo-research-uplift-v2.1.csv.gz`, with twelve anonymous columns. Criteo thinned the data unevenly, so that the true size of the effect cannot be worked out from it. The results here are changed material under its licence, [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): totals and averages, no records.

X5 and Hillstrom pass a check of whether the contacted and the others were alike beforehand. Lenta and Criteo fail it, and are used only with an adjustment. The [report](../docs/report.md#checks-before-any-result) has the figures.
