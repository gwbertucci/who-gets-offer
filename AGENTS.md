# Who should get the offer?

Which customers a retailer should text, on four public experiments. `README.md` is the front page and `docs/report.md` the whole study.

## Commands

Python 3.12, with the packages in `requirements.txt`.

    python run.py download    the public files, into data/raw
    python run.py all         every step from the raw data in a copy, build/, then a comparison with the published results
    python run.py compare     the comparison again
    python run.py charts      the charts and the preview image, from study/out
    python -m pytest tests    needs no data

## Rules

- Never edit a file listed in `study/*.sha256`. The rules, pass marks and predictions in them were fixed before the scoring, and the scoring scripts stop if one has changed.
- No row about a single customer goes into Git. `.gitignore` names the files that hold them.
- Results in `eda` and `study/out` are written by the scripts, never by hand.
- Every number on a page comes from one of those results, or has its source named in `tests/test_pages.py`.
- The rule works at one retailer of the three it was tried on. Only the reason behind it held in all four experiments. Never say more than that.
- `PRIVATE_WORDS` can point to a file outside the repository with words that must not be published, one to a line. Set it when running the tests before a push.
