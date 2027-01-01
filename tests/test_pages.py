"""Every number on the pages is worked out here from a saved result, or has its source named here."""
import csv
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "study"), str(ROOT / "tests")]
import charts  # noqa: E402
import run  # noqa: E402
import rules_x5  # noqa: E402
from test_published import published  # noqa: E402

PAGES = ("README.md", "docs/report.md", "data/README.md")
N = r"([-+]?[\d,]+(?:\.\d+)?)"
PM = N + r" ± +" + N

# Numbers that no result here can prove, with where each comes from.
STATED = {
    "95% range": "the usual interval, 1.96 standard errors either side",
    "95% intervals": "the usual interval, 1.96 standard errors either side",
    "About 5% should": "what 95% intervals leave to chance",
    "cannot, and scores 0.50": "a guess that is no better than chance",
    "per 1,000": "a unit",
    "A text costs 2 to 4": "one part and two, from Beeline's notice",
    "A text costs 2 roubles in one part and 4 in two": "one part and two, from Beeline's notice",
    "One part, 2 roubles": "Beeline's notice, rounded",
    "Two parts, 4 roubles": "Beeline's notice, rounded, twice",
    "1.77 to 1.98 roubles before VAT in March 2019": "Beeline's notice: to MegaFon's clients and to Tele2's",
    "Beeline's notice for March 2019": "the notice",
    "A text in Cyrillic holds 70 characters": "the standard for text messages",
    "worth about 1.5 US cents": "the Bank of Russia's rate, 100 cents over 64.67 roubles",
    "64.67 to the dollar": "the Bank of Russia's rate for 19 March 2019",
    "rate for 19 March 2019": "the Bank of Russia",
    "gross margin of 24.1%": "X5's annual report for 2018",
    "X5's annual report for 2018": "the report",
    "At a margin of 35%, an assumption": "assumed",
    "Python 3.12": "the version used",
    "1.1 GB of downloads": "the sizes of the files that run.py downloads",
    "about 8 GB of free memory": "the largest step of the run of 31 December 2026 held 7.5 GB",
    "7 minutes on a laptop with 11 cores": "the run of 31 December 2026",
    "2,000 random resamples": "study/07_check_holdout.py",
    "AdKDD 2018": "a name",
    "CC BY-NC-SA 4.0": "a name",
    "SHA-256": "a name",
    "version 2.1": "Criteo's name for the file",
    "challenge](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html) of 2008": "the post",
    "BigTarget hackathon of 2020": "the page of the data",
}


def text(name):
    return (ROOT / name).read_text(encoding="utf-8")


def printed(name, pattern, after=""):
    """The numbers of the first place in a printout, after some words of it, that fits the pattern."""
    whole = text(name)
    assert after in whole, f"{name} has no {after!r}"
    hit = re.search(pattern, whole[whole.index(after):])
    assert hit, f"{name}: nothing fits {pattern!r}"
    return [float(x.replace(",", "")) for x in hit.groups()]


def signed(value):
    return f"{value:+,.0f}".replace("-", "−")


def plain(value):
    return f"{value:,.0f}".replace("-", "−")


def facts():
    """The passages with numbers, page by page, as the saved results give them."""
    test, learn = charts.scores(ROOT, "holdout"), charts.scores(ROOT, "train")
    a_kept, a_out, b_kept, b_out, every = (test[k] for k in (("A", "kept"), ("A", "dropped"), ("B", "kept"), ("B", "dropped"), ("all", "everyone")))
    earned = lambda group: charts.MARGIN * group["rubles_per_sms"]  # noqa: E731
    out = "study/out/"

    tenths = {}
    for name in ("x5", "hillstrom", "lenta", "criteo"):
        with open(ROOT / out / f"19_baseline_{name}.csv", encoding="utf-8", newline="") as f:
            tenths[name] = [(float(r["control rate"]), float(r["effect per 1,000"]), int(r["customers"])) for r in csv.DictReader(f)]
    people = {name: sum(r[2] for r in rows) for name, rows in tenths.items()}
    top = {name: printed(f"{out}19_baseline_{name}.txt", r"top half: (\d+)%", "[as reported]")[0] for name in tenths}
    half = {**top, "x5": 100 - top["x5"]}  # at X5 the half worth contacting is the less likely
    span = {name: f"{min(r[0] for r in rows):.0%} to {max(r[0] for r in rows):.0%}" for name, rows in tenths.items()}
    peak, last = max(tenths["x5"], key=lambda r: r[1]), tenths["x5"][-1]
    million = f"{sum(people.values()) / 1e6:.1f} million customers"
    curve = f"53 extra buyers per 1,000 where {peak[0]:.0%} buy anyway"
    assert f"{peak[1]:.0f}" == "53"

    money = {}
    for label, words in ((2, r"one part, list rate \(2\.0\)"), (4, r"two parts, list rate \(4\.0\)")):
        money[label] = printed(out + "15_decision_two_cases.txt", rf"{words} +everyone +{N} \| rule A +{N}, gain[^|]*\| rule B +{N}, gain +{N} \( +{N} to +{N}\)")
    needed = {}
    for label, words in (("Everyone", "everyone"), ("Rule A sends to these", "rule A keeps"), ("Rule A leaves these out", "rule A drops"),
                         ("Rule B sends to these", "rule B keeps"), ("Rule B leaves these out", "rule B drops")):
        needed[label] = printed(out + "15_decision_two_cases.txt", rf"{words}.*? (\d+)% of clients.*?margin above +(\d+)%.*?margin above +(\d+)%")

    emails = out + "14_hillstrom_best_email.txt"
    triple = rf" +\| visits +{PM} \| buyers +{PM} \| dollars +{PM}"
    mens, womens = (printed(emails, f"  {who}{triple}", "== 1.") for who in ("men's email", "women's email"))
    against = printed(emails, f"  men's minus women's{triple}", "== 2.")
    email_row = lambda v: f"{v[0]:.1f} ± {v[1]:.1f} | {v[2]:.1f} ± {v[3]:.1f} | {v[4]:.0f} ± {v[5]:.0f} |"  # noqa: E731
    cents = printed(emails, rf"men's email .*?margin 35%: +{N} \( *{N} to +{N}\)", "== 3.")
    times = printed(emails, rf"either email .*?dollars: {N} \({N} to {N}\)", "== 4.")
    around = f"({times[1]:.2f} to {times[2]:.2f})"
    assert mens[2] > 2 * womens[2]

    model = printed(out + "20_model_scores.txt", rf"model, 36% against rule B: {PM}")
    drops, keeps = (printed(out + "20_model_scores.txt", rf"model {who} +{N} +{N} +{N} +{N}") for who in ("drops", "keeps"))
    over_b, over_a = (printed(out + "22_revenue_curve.txt", rf"model minus rule {r} at the same share: {PM}") for r in "BA")
    features = printed(out + "17_x5_model_cv.txt", r"clients, (\d+) features")[0]

    light = [(float(a), float(b)) for a, b in re.findall(r"^\([\d.]+, [\d.]+\] +([\d.]+) +[\d.]+ +\d+ +\d+ +([\d.]+)", text("eda/x5.txt").split("== Uplift by n_tx")[1].split("==")[0], re.M)]
    assert len(light) == 5
    balance = {name: printed(out + "21_balance_all.txt", rf"{name}.*? (\d+) columns \| beyond a gap of 2: (\d+) \| largest gap ([\d.]+) .*?AUC ([\d.]+)") for name in ("Hillstrom", "X5 ")}
    lenta_gap = printed(out + "10_lenta_balance.txt", r"the (\d+) columns known before the campaign: (\d+)% beyond .*?largest gap ([\d.]+)")
    lenta_guess = printed(out + "11_lenta_propensity.txt", r"all_pre +AUC ([\d.]+)")[0]
    criteo = re.findall(r"^f\d+ .* (-?[\d.]+) +(-?[\d.]+)$", text(out + "18_criteo_check.txt"), re.M)
    criteo_guess = printed(out + "18_criteo_check.txt", r"it did not see: ([\d.]+)")[0]
    beyond = sum(abs(float(z)) > 2 for _, z in criteo) / len(criteo)

    hill = [printed(out + "12_hillstrom_scores.txt", rf"  {side} .*?first outcome +{N}% \| visits per 1,000 +{PM}", "== Rule A") for side in ("kept", "dropped")]
    lenta = [printed(out + "13_lenta_scores.txt", rf"\(primary\) .*?{side}: control rate +{N}%, effect +{PM}", "== Rule A") for side in ("kept", "dropped")]
    raw = {part: printed(out + "07_check_holdout.txt", rf"SMS arm ([\d.]+), control ([\d.]+) .*?\n +buyers/1,000 +raw +{PM} \| reweighted by day since last purchase +{PM}\n"
                         rf" +rubles/SMS +raw +{PM} \| reweighted by day since last purchase +{PM}", f"\n{part} ") for part in ("train", "holdout")}
    now, then = raw["holdout"], raw["train"]
    shortcut = printed("eda/x5_basket_value.txt", r"\(30\.0, 320\.0\] +rubles per SMS: shortcut +([\d.]+) \| buyer by buyer +([\d.]+)")
    bought = printed("eda/x5.txt", r"\n0 +100058 +([\d.]+)\n1 +99981 +([\d.]+)")
    arms = printed(out + "01_split.txt", r"All +(\d+) +(\d+) +(\d+)")
    emailed = printed("eda/hillstrom.txt", r"Womens E-Mail +(\d+)\nMens E-Mail +(\d+)", "== Arms")
    buyers = printed("eda/hillstrom.txt", r"\ncount +(\d+)\.0\nmean")[0]
    lenta_arms = printed(out + "09_lenta_mapping.txt", r"'test': (\d+), 'control': (\d+)")
    lines, clients = printed("eda/x5_purchases.txt", r"lines (\d+) clients (\d+)")
    share = printed(out + "18_criteo_check.txt", r"share assigned to advertising ([\d.]+)")[0]
    results = [x for pattern in ("eda/*.txt", "study/out/*.txt", "study/out/*.csv") for x in ROOT.glob(pattern)]
    recent, often = rules_x5.RECENT_DAYS, rules_x5.FREQUENT_RECEIPTS
    more = lambda kept, dropped: f"{kept['rubles_per_sms'] - dropped['rubles_per_sms']:.1f}"  # noqa: E731
    pm = lambda rule: f"(± {test[rule, 'gap']['rubles_pm']:.1f})"  # noqa: E731

    assert int(arms[2]) == people["x5"] and sum(lenta_arms) == people["lenta"]
    assert (ROOT / "study/15_decision_two_cases.py").read_text(encoding="utf-8").count(f"MARGIN = {charts.MARGIN}") == 1
    assert [learn[r, "gap"]["rubles_per_sms"] > learn[r, "gap"]["rubles_pm"] for r in "AB"] == [True, True]

    return {
        "README.md": [
            f"an experiment on {people['x5']:,} clients",
            f"cuts the texts by {b_out['share']:.0%}",
            f"Among {every['clients']:,.0f} clients the rule had never seen",
            f"earned about {earned(b_out):.0f} rouble of margin, and a text to anyone else about {earned(b_kept):.0f}.",
            f"{earned(b_kept):.1f} roubles for everyone else, {earned(b_out):.1f} for regulars who had just been in",
            f"{b_out['buys_anyway']:.0%} of those regulars (more than {often} receipts in four months, the last one within {recent} days)",
            f"adds {plain(money[4][3])} roubles of profit per 1,000 clients (95% range {plain(money[4][4])} to {plain(money[4][5])})",
            f"the gain may be nothing: {plain(money[2][3])} roubles ({plain(money[2][4])} to {plain(money[2][5])})",
            million, f"peaks at {curve} and falls to {last[1]:.0f} where {last[0]:.0%} do",
            f"keeps {half['x5']:.0f}% of the effect at X5, {half['lenta']:.0f}% at Lenta and {half['criteo']:.0f}% at Criteo. At Hillstrom's retailer, {half['hillstrom']:.0f}%,",
            f"using {features:.0f} facts about each client, kept {plain(model[0])} roubles more of extra sales per 1,000 clients",
            f"runs from {plain(model[0] - model[1])} to {plain(model[0] + model[1])}",
            f"bought in the last {recent} days", f"on all {balance['X5 '][0]:.0f} facts", f"{times[0]:.2f} times {around}", f"the {len(run.STEPS)} steps",
        ],
        "docs/report.md": [
            f"{mens[2]:.1f} extra buyers per 1,000 (± {mens[3]:.1f})",
            f"clients who bought in the last {recent} days and shop often. Those are {b_out['share']:.0%} of clients. They bring in {b_out['rubles_per_sms']:.0f} roubles of extra sales per text, against {b_kept['rubles_per_sms']:.0f} for the rest",
            f"worth {plain(money[4][3])} roubles per 1,000 clients ({plain(money[4][4])} to {plain(money[4][5])})", million,
            *(f"| {people[name]:,} |" for name in people), f"{lines / 1e6:.1f} million lines of receipts", f"only {buyers:.0f} bought",
            f"| Hillstrom | {balance['Hillstrom'][0]:.0f} | {balance['Hillstrom'][1]:.0f} | {balance['Hillstrom'][2]:.2f} | {balance['Hillstrom'][3]:.2f} | Passes |",
            f"| X5 | {balance['X5 '][0]:.0f} | {balance['X5 '][1]:.0f} | {balance['X5 '][2]:.2f} | {balance['X5 '][3]:.2f} | Passes |",
            f"| Lenta | {lenta_gap[0]:.0f} | {lenta_gap[1]:.0f}% | {lenta_gap[2]:.2f} | {lenta_guess:.2f} | Fails |",
            f"| Criteo | {len(criteo)} | {beyond:.0%} | {max(abs(float(g)) for g, _ in criteo):.2f} | {criteo_guess:.2f} | Fails |",
            f"| Men's email, against none | {email_row(mens)}", f"| Women's email, against none | {email_row(womens)}", f"| Men's against women's | {email_row(against)}",
            f"earns {cents[0]:.0f} cents before its cost ({cents[1]:.0f} to {cents[2]:.0f})",
            f"{bought[1]:.2%} of clients bought after the text and {bought[0]:.2%} without it",
            f"**{printed(out + '19_baseline_x5.txt', f'everyone: .*?effect {PM}')[0]:.0f} extra buyers per 1,000 texts** (± {printed(out + '19_baseline_x5.txt', f'everyone: .*?effect {PM}')[1]:.0f})",
            f"{light[0][1]:.0f} and {light[1][1]:.0f} among the two lightest fifths of clients, then {light[2][1]:.0f}, {light[3][1]:.0f} and {light[4][1]:.0f}. The share who buy with no text rises from {light[0][0]:.0%} to {light[4][0]:.0%}",
            f"{light[4][0]:.0%} buy with no text, and it adds only {light[4][1]:.0f} buyers per 1,000. Among those who shop least it adds {light[0][1]:.0f}.",
            f"last bought more than {recent} days ago", f"bought in the last {recent} days *and* have more than {often} receipts",
            f"rule A sends to clients worth {a_kept['rubles_per_sms']:.1f} and leaves out clients worth {a_out['rubles_per_sms']:.1f}. Rule B sends to clients worth {b_kept['rubles_per_sms']:.1f} and leaves out clients worth {b_out['rubles_per_sms']:.1f}",
            f"is {more(a_kept, a_out)} roubles of extra sales per text for rule A {pm('A')} and {more(b_kept, b_out)} for rule B {pm('B')}", f"{times[0]:.2f} times what an ordinary buyer does {around}",
            *(f"{words} | {signed(money[c][0])} | {'**' * (c == 4)}{signed(money[c][1])}{'**' * (c == 4)} | {'**' * (c == 2)}{signed(money[c][2])}{'**' * (c == 2)} | {signed(money[c][3])} ({signed(money[c][4])} to {signed(money[c][5])}) |"
              for c, words in ((2, "One part, 2 roubles"), (4, "Two parts, 4 roubles"))),
            *(f"| {label} | {v[0]:.0f}% | {v[1]:.0f}% | {v[2]:.0f}% |" for label, v in needed.items()),
            f"{now[0]:.2%} of the clients who got the text had bought in the last {recent} days, against {now[1]:.2%} of the others", f"from {now[6]:.1f} roubles per text to {now[8]:.1f}",
            f"weighs {features:.0f} facts about each client kept {plain(model[0])} roubles more of extra sales per 1,000 clients", f"The range is ± {plain(model[1])}",
            f"sending to {b_kept['share']:.0%}, sits just under", f"sending to {a_kept['share']:.0%}, sits further below",
            f"about {charts.MARGIN * model[0]:.0f} roubles of profit per 1,000 clients if it is real, and about {round(charts.MARGIN * sum(model), -1):.0f} at the very top",
            f"a median of {drops[0]:.0f} receipts and bought {drops[1]:.0f} days ago, against {keeps[0]:.0f} receipts and {keeps[1]:.0f} days", f"{drops[3]:.0f} roubles against {keeps[3]:.0f}",
            f"{plain(over_b[0])} ± {plain(over_b[1])} over rule B, and {plain(over_a[0])} ± {plain(over_a[1])} over rule A",
            "| the last 4 days | the last 6 months | the last 15 days |",
            f"| {a_kept['buyers_per_1000']:.0f} ± {a_kept['buyers_pm']:.0f} | {hill[0][1]:.0f} ± {hill[0][2]:.0f} | {lenta[0][1]:.1f} ± {lenta[0][2]:.1f} |",
            f"| {a_out['buyers_per_1000']:.0f} ± {a_out['buyers_pm']:.0f} | {hill[1][1]:.0f} ± {hill[1][2]:.0f} | {lenta[1][1]:.1f} ± {lenta[1][2]:.1f} |",
            f"| {a_out['buys_anyway']:.1%} | {hill[1][0]:.1f}% | {lenta[1][0]:.1f}% |",
            f"peaks where {peak[0]:.0%} buy anyway and falls to {last[1]:.0f} per 1,000 where {last[0]:.0%} do", f"peaks at {curve}, and falls to {last[1]:.0f} where {last[0]:.0%} do",
            *(f"| {span[name]} | {which} | {half[name]:.0f}% |" for name, which in (("x5", "The less likely"), ("lenta", "The likelier"), ("criteo", "The likelier"), ("hillstrom", "Hardly matters"))),
            f"the same {len(results)} result files",
            f"One half showed {then[2]:.0f} extra buyers per 1,000 and the other {now[2]:.0f}. Corrected for days since the last purchase, both show {then[4]:.0f}",
            f"{shortcut[0]:.1f} roubles per text. The right figure is {shortcut[1]:.1f}.",
            f"to about {printed('study/RULES_LOCKED.md', 'a gap of about ([0-9]+)')[0]:.0f} roubles and came out at {more(a_kept, a_out)}",
            f"expected near {printed('study/RULES_LENTA_LOCKED.md', 'should be near ([0-9]+) per 1,000')[0]:.0f} per 1,000 and came out at {printed(out + '13_lenta_scores.txt', f'everyone, plain .*?effect +{PM}')[0]:.1f}",
        ],
        "data/README.md": [
            f"| {people['x5']:,} | {arms[1]:,.0f} |", f"| {people['hillstrom']:,} | {sum(emailed):,.0f} |", f"| {people['lenta']:,} | {lenta_arms[0]:,.0f} |", f"| {people['criteo']:,} | {share:.0%} |",
            f"{clients:,.0f} clients", f"{lines:,.0f} lines of receipts from 21 November 2018 to 18 March 2019", f"{lenta_gap[0]:.0f} columns known before the campaign",
        ],
    }


def words_of(name):
    """What a reader sees: no code, no tags, no addresses. The words that stand in for a picture stay."""
    page = re.sub(r"```.*?```", " ", text(name), flags=re.S)
    page = re.sub(r"\[!\[.*?\)\]\(.*?\)", " ", page)
    page = re.sub(r'<img [^>]*alt="([^"]*)"[^>]*>', r"\1", page)
    return re.sub(r"<[^>]*>|`[^`]*`", " ", page)


@pytest.mark.parametrize("name", PAGES)
def test_every_number_has_a_source(name):
    page, known = words_of(name), facts()[name]
    assert [x for x in known if x not in page] == []
    for passage in sorted([*known, *STATED], key=len, reverse=True):
        page = page.replace(passage, " ")
    page = re.sub(r"\]\([^)]*\)", "]", page)     # addresses
    page = re.sub(r"^\d\. ", "", page, flags=re.M)  # the numbers of a list
    page = page.replace("X5", "")
    assert [line.strip() for line in page.splitlines() if re.search(r"\d", line)] == []


def test_every_stated_number_is_on_a_page():
    pages = " ".join(words_of(name) for name in PAGES)
    assert [x for x in STATED if x not in pages] == []


def test_the_words_that_carry_no_number():
    assert "dates 2018-11-21" in text("eda/x5_purchases.txt") and "to 2019-03-18" in text("eda/x5_purchases.txt")
    assert "HOLDS" not in text("study/out/12_hillstrom_placebo.txt") + text("study/out/13_lenta_placebo.txt")
    assert "2,000 resamples" in text("study/out/07_check_holdout.txt")


@pytest.mark.parametrize("name", PAGES)
def test_every_link_inside_the_repository_leads_somewhere(name):
    page, files = text(name), {x.relative_to(ROOT).as_posix() for x in published()}
    folders = {parent.as_posix() for x in files for parent in Path(x).parents}
    links = re.findall(r"\]\((?!http)([^)]+)\)", page) + re.findall(r'(?:src|srcset)="([^"]+)"', page)
    assert links
    for link in links:
        where, _, part = link.partition("#")
        target = (ROOT / Path(name).parent / where).resolve().relative_to(ROOT.resolve()).as_posix() if where else name
        assert target in files | folders, link
        if part:
            headings = [re.sub(r"[^\w\- ]", "", x.lower()).replace(" ", "-") for x in re.findall(r"^#+ (.+)$", text(target), re.M)]
            assert part in headings, link
