"""The charts are the ones the saved results give, and what a reader takes off them is what the results say."""
import csv
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import charts  # noqa: E402

NAMES = sorted(charts.CHARTS)


def picture(name, theme="light"):
    return (ROOT / f"docs/images/{name}-{theme}.svg").read_text(encoding="utf-8")


def table(name):
    with open(ROOT / "study/out" / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_the_published_charts_are_the_ones_the_results_give(tmp_path):
    charts.draw(ROOT, tmp_path)
    made = {x.name: x.read_text(encoding="utf-8") for x in tmp_path.glob("*.svg")}
    assert made == {x.name: x.read_text(encoding="utf-8") for x in (ROOT / "docs/images").glob("*.svg")}
    assert len(made) == 2 * len(NAMES)


@pytest.mark.parametrize("name", NAMES)
def test_light_and_dark_differ_only_in_colour(name):
    drawn = []
    for theme, colours in charts.THEMES.items():
        drawing = picture(name, theme)
        for role, colour in colours.items():
            drawing = drawing.replace(colour, role)
        assert not re.search(r"#[0-9a-f]{6}", drawing)
        drawn.append(drawing)
    assert drawn[0] == drawn[1]


@pytest.mark.parametrize("name", NAMES)
def test_nothing_is_drawn_outside_the_picture(name):
    height = float(re.search(r'viewBox="0 0 760 (\d+)"', picture(name))[1])
    for x, y, words, anchor in texts(name):
        wide = (8.6 if y == 20 else 6.9) * len(words) + 4  # more than the letters took on screen, 7.7 and 6.1 pixels each
        left = x - {"start": 0, "middle": wide / 2, "end": wide}[anchor]
        assert left >= -4 and left + wide <= 760 and 0 < y <= height, words


# Reading a chart as a person would: the numbers printed along an axis give its scale, and the scale gives each mark.

def texts(name):
    found = re.findall(r'<text x="([-\d.]+)" y="([-\d.]+)" [^>]*text-anchor="(\w+)">([^<]*)</text>', picture(name))
    return [(float(x), float(y), words, anchor) for x, y, anchor, words in found]


def reader(ticks):
    """From places on the page to values, by the first and the last number of an axis."""
    (a, low), (b, high) = ticks[0], ticks[-1]
    return lambda place: low + (place - a) / (b - a) * (high - low)


def number(words):
    return float(words.replace("−", "-").rstrip("%"))


def dots(name, r):
    return [(float(x), float(y)) for x, y in re.findall(rf'<circle cx="([\d.]+)" cy="([\d.]+)" r="{r}"', picture(name))]


def ranges(name):
    """The lines between two points of the same height, two pixels wide."""
    return [(float(a), float(b)) for a, y, b, z in re.findall(r'<path d="M([\d.]+) ([\d.]+)L([\d.]+) ([\d.]+)" stroke="#\w+" stroke-width="2"', picture(name)) if y == z]


def close(a, b, within):
    return len(a) == len(b) and all(abs(x - y) <= within for p, q in zip(a, b) for x, y in zip(p, q))


def rule_rows(half, *wanted):
    rows = {(r["rule"], r["group"].split()[0]): (float(r["rubles_per_sms"] or 0), float(r["rubles_pm"] or 0)) for r in table(f"06_scores_{half}.csv")}
    return [rows[k] for k in wanted]


def test_margin_of_a_text():
    value = reader([(x, number(w)) for x, y, w, _ in texts("worth") if y == 219])
    truth = [(0.241 * mean, 0.241 * half) for mean, half in rule_rows("holdout", ("B", "kept"), ("B", "dropped"))]
    assert close([(value(x),) for x, _ in dots("worth", 6.0)], [(m,) for m, _ in truth], 0.01)
    assert close([(value(a), value(b)) for a, b in ranges("worth")], [(m - h, m + h) for m, h in truth], 0.01)
    at = [value(float(x)) for x in re.findall(r'<path d="M([\d.]+) 68\.0L[^>]*stroke-dasharray', picture("worth"))]
    assert close([at], [(2, 4)], 0.01)


def test_both_halves():
    value = reader([(x, number(w)) for x, y, w, _ in texts("both-halves") if y == 323])
    groups = (("A", "kept"), ("A", "dropped"), ("B", "kept"), ("B", "dropped"))
    truth = [pair for both in zip(rule_rows("train", *groups), rule_rows("holdout", *groups)) for pair in both]
    drawn = [(value(x),) for x, y in dots("both-halves", 5) if y > 88]
    assert close(drawn, [(m,) for m, _ in truth], 0.05)
    assert close([(value(a), value(b)) for a, b in ranges("both-halves")], [(m - h, m + h) for m, h in truth], 0.05)


def test_who_responds():
    bars = [float(w) + 4 for w in re.findall(r'<path d="M150\.0 [\d.]+h([\d.]+)a', picture("who-responds"))]
    block = (ROOT / "eda/x5.txt").read_text(encoding="utf-8").split("== Uplift by n_tx")[1].split("==")[0]
    truth = [float(x) for x in re.findall(r"^\([\d.]+, [\d.]+\] .* ([\d.]+) +[\d.]+$", block, re.M)]
    assert len(truth) == 5 and close([[b / bars[0] for b in bars]], [[t / truth[0] for t in truth]], 0.005)


@pytest.mark.parametrize("i, name", [*enumerate(("x5", "lenta", "criteo", "hillstrom"))])
def test_the_four_datasets(i, name):
    words = [t for t in texts("four-datasets")]
    across = sorted((x, number(w) / 100) for x, y, w, _ in words if y == 266)[3 * i: 3 * i + 3]
    up = sorted((x, y, number(w)) for x, y, w, anchor in words if anchor == "end")[3 * i: 3 * i + 3]
    share, effect = reader(across), reader(sorted((y - 4, v) for _, y, v in up))
    drawn = [(share(x), effect(y)) for x, y in dots("four-datasets", 4)][10 * i: 10 * i + 10]
    truth = [(float(r["control rate"]), float(r["effect per 1,000"])) for r in table(f"19_baseline_{name}.csv")]
    assert close([(s,) for s, _ in drawn], [(s,) for s, _ in truth], 0.001)
    assert close([(e,) for _, e in drawn], [(e,) for _, e in truth], up[-1][2] / 500 + 0.1)


def test_the_models_curve():
    words = texts("model-curve")
    share = reader(sorted((x, number(w) / 100) for x, y, w, _ in words if y == 320))
    sales = reader(sorted((y - 4.5, 1000 * number(w)) for x, y, w, _ in words if x == 26))
    accent = charts.THEMES["light"]["accent"]
    line = re.search(rf'<path d="M([^"]+)" fill="none" stroke="{accent}"', picture("model-curve"))[1]
    drawn = [tuple(float(v) for v in point.split()) for point in line.split("L")]
    rows = table("22_revenue_curve.csv")
    model, rules = ([(float(r["share"]), float(r["revenue"])) for r in rows if (r["what"] == "model") is wanted] for wanted in (True, False))
    for places, truth in ((drawn, model), (dots("model-curve", 6.0), rules)):
        assert close([(share(x),) for x, _ in places], [(s,) for s, _ in truth], 0.001)
        assert close([(sales(y),) for _, y in places], [(v,) for _, v in truth], 10)
