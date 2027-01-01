"""The charts of README.md and docs/report.md, drawn from the published results, once for each GitHub theme.

preview() draws docs/images/preview.png, the picture that a link to the repository shows when it is shared."""
import csv
import re
from pathlib import Path
from xml.sax.saxutils import escape

MARGIN = 0.241  # X5's gross margin in 2018, from its annual report
COSTS = {"a one-part text costs 2": (2, "end"), "a two-part text costs 4": (4, "start")}  # roubles, from public price lists; and the side its label goes
FONT = '-apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif'
THEMES = {
    "light": {"ink": "#191919", "second": "#59636e", "accent": "#257de0", "rest": "#a3abb5", "grid": "#dfe3e8", "surface": "#ffffff"},
    "dark": {"ink": "#efefef", "second": "#9198a1", "accent": "#338ced", "rest": "#6b747e", "grid": "#30363d", "surface": "#0d1117"},
}
WIDTH = 760


class Picture:
    def __init__(self, colours, title, subtitle):
        self.colours, self.title, self.parts = colours, title, []
        self.text(0, 20, title, 16, weight=600)
        self.text(0, 41, subtitle, colour="second")

    def text(self, x, y, words, size=13, colour="ink", weight=400, anchor="start"):
        self.parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{self.colours[colour]}" text-anchor="{anchor}">{escape(words)}</text>')

    def line(self, x1, y1, x2, y2, colour, width=1.0, dashed=False):
        dashes = ' stroke-dasharray="6 4"' if dashed else ""
        self.parts.append(f'<path d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}" stroke="{self.colours[colour]}" stroke-width="{width}" stroke-linecap="{"butt" if dashed else "round"}"{dashes}/>')

    def path(self, points, colour):
        self.parts.append(f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in points)}" fill="none" stroke="{self.colours[colour]}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')

    def dot(self, x, y, colour, r=5.0):
        self.parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r + 1}" fill="{self.colours[colour]}" stroke="{self.colours["surface"]}" stroke-width="2"/>')

    def bar(self, x, y, width, height, colour):
        r = min(4.0, width)
        self.parts.append(f'<path d="M{x:.1f} {y:.1f}h{width - r:.1f}a{r} {r} 0 0 1 {r} {r}v{height - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{width - r:.1f}z" fill="{self.colours[colour]}"/>')

    def svg(self, height, words):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" role="img" font-family=\'{FONT}\'>\n'
                f"<title>{escape(self.title)}</title>\n<desc>{escape(words)}</desc>\n" + "\n".join(self.parts) + "\n</svg>\n")


def scale(low, high, start, end):
    return lambda value: start + (value - low) / (high - low) * (end - start)


def rows(root, name):
    with open(root / "study/out" / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def scores(root, half):
    """(rule, "kept" or "dropped") -> the row of that group in the scores of one half."""
    return {(r["rule"], r["group"].split()[0]): {k: float(v) for k, v in r.items() if k not in ("part", "rule", "group", "reading") and v} for r in rows(root, f"06_scores_{half}.csv")}


def worth(root, colours):
    b = scores(root, "holdout")
    kept, dropped = b["B", "kept"], b["B", "dropped"]
    earns = lambda g: MARGIN * g["rubles_per_sms"]
    p = Picture(colours, f"A text to regulars who had just been in earned about {earns(dropped):.0f} rouble, and costs 2 to 4",
                f"Margin earned by one text, in roubles, with 95% ranges. {b['all', 'everyone']['clients']:,.0f} clients the rule had never seen")
    x = scale(-1, 7, 262, 740)
    for value in range(-1, 8):
        p.line(x(value), 84, x(value), 200, "grid")
        p.text(x(value), 219, f"{value}".replace("-", "−"), colour="second", anchor="middle")
    for words, (cost, side) in COSTS.items():
        p.line(x(cost), 68, x(cost), 200, "second", 1.5, dashed=True)
        p.text(x(cost) + (-7 if side == "end" else 7), 76, words, colour="second", anchor=side)
    for y, name, g, colour in ((118, "Everyone else", kept, "accent"), (170, "Regulars who had just been in", dropped, "rest")):
        p.text(0, y - 2, name, 14, weight=600)
        p.text(0, y + 16, f"{g['share']:.0%} of clients, {g['buys_anyway']:.0%} buy anyway", colour="second")
        half = MARGIN * g["rubles_pm"]
        p.line(x(earns(g) - half), y, x(earns(g) + half), y, colour, 2)
        p.dot(x(earns(g)), y, colour)
        p.text(x(earns(g)), y - 13, f"{earns(g):.1f}", 14, weight=600, anchor="middle")
    return p.svg(226, f"Everyone else: {earns(kept):.1f} roubles a text. Regulars who had just been in: {earns(dropped):.1f}.")


def four_datasets(root, colours):
    p = Picture(colours, "The effect grows while few would act anyway, and shrinks once most would",
                "Extra purchases or visits per 1,000 people contacted, with 95% ranges. Each dot is a tenth of the customers")
    panels = (("x5", "X5, grocer", "purchases", 80), ("lenta", "Lenta, grocer", "visits", 20), ("criteo", "Criteo, online adverts", "visits", 60), ("hillstrom", "Hillstrom's retailer", "visits", 100))
    words = []
    for i, (name, title, what, top) in enumerate(panels):
        left = 24 + i * 190
        x, y = scale(0, 1, left, left + 146), scale(0, top, 236, 104)
        table = rows(root, f"19_baseline_{name}.csv")
        customers = sum(int(r["customers"]) for r in table)
        p.text(left - 24, 72, title, 14, weight=600)
        p.text(left - 24, 89, f"{customers / 1e6:.1f} million, {what}" if customers >= 1e6 else f"{customers:,}, {what}", colour="second")
        for part in range(0, 5):
            p.line(left, y(top * part / 4), left + 146, y(top * part / 4), "second" if part == 0 else "grid")
            if part % 2 == 0:
                p.text(left - 6, y(top * part / 4) + 4, f"{top * part // 4}", 12, "second", anchor="end")
        p.line(x(0.5), 100, x(0.5), 248, "second", 1.5, dashed=True)
        for value in (0, 0.5, 1):
            p.text(x(value), 266, f"{value:.0%}", 12, "second", anchor="middle")
        for r in table:
            at, effect, half = float(r["control rate"]), float(r["effect per 1,000"]), 1.96 * float(r["se"])
            p.line(x(at), y(effect - half), x(at), y(effect + half), "accent", 1.5)
        for r in table:
            p.dot(x(float(r["control rate"])), y(float(r["effect per 1,000"])), "accent", 3)
        first, last = table[0], table[-1]
        words.append(f"{title}: from {float(first['effect per 1,000']):.0f} where {float(first['control rate']):.0%} act anyway to {float(last['effect per 1,000']):.0f} where {float(last['control rate']):.0%} do.")
    p.text(0, 291, "Share who act with no contact. Lenta and Criteo are adjusted: their two groups were not quite alike.", colour="second")
    return p.svg(299, " ".join(words))


def who_responds(root, colours):
    block = (root / "eda/x5.txt").read_text(encoding="utf-8").split("== Uplift by n_tx")[1].split("==")[0]
    found = re.findall(r"^\(([\d.]+), ([\d.]+)\] +([\d.]+) +[\d.]+ +\d+ +\d+ +([\d.]+) +([\d.]+)$", block, re.M)
    p = Picture(colours, "The clients who shop most respond least: most of them buy anyway",
                "X5: extra buyers per 1,000 texts, with 95% ranges, by receipts in the four months before the text")
    x = scale(0, 60, 150, 610)
    p.text(740, 74, "buy with no text", colour="second", anchor="end")
    words = []
    for i, (low, high, anyway, extra, half) in enumerate(found):
        low, high, anyway, extra, half = int(float(low)) + 1, int(float(high)), float(anyway), float(extra), float(half)
        top = 88 + i * 31
        name = f"{low} or more receipts" if i == len(found) - 1 else f"{low} to {high} receipts"
        p.text(140, top + 14, name, 14, anchor="end")
        p.bar(x(0), top, x(extra) - x(0), 18, "accent")
        p.line(x(extra - half), top + 9, x(extra + half), top + 9, "ink", 1.5)
        p.text(x(extra + half) + 8, top + 14, f"{extra:.0f}", 14)
        p.text(740, top + 14, f"{anyway:.0%}", 14, anchor="end")
        words.append(f"{name}: {extra:.0f} extra buyers, {anyway:.0%} buy with no text.")
    p.line(x(0), 84, x(0), 88 + 31 * len(found) - 9, "second")
    return p.svg(88 + 31 * len(found), " ".join(words))


def both_halves(root, colours):
    halves = {"train": ("the half they were chosen on", "rest", -8), "holdout": ("the half they had never seen", "accent", 8)}
    p = Picture(colours, "Both rules held on clients they had never seen: those left out bring in less",
                "X5: extra sales per text, in roubles, with 95% ranges")
    x = scale(-5, 30, 262, 740)
    for i, (words, colour, _) in enumerate(halves.values()):
        p.dot(268 + i * 230, 68, colour, 4)
        p.text(281 + i * 230, 72.5, words)
    for value in range(-5, 31, 5):
        p.line(x(value), 88, x(value), 304, "second" if value == 0 else "grid")
        p.text(x(value), 323, f"{value}".replace("-", "−"), colour="second", anchor="middle")
    tables = {half: scores(root, half) for half in halves}
    words = []
    names = (("A", "kept", "Rule A sends to these", "last bought more than 4 days ago"), ("A", "dropped", "Rule A leaves these out", "bought in the last 4 days"),
             ("B", "kept", "Rule B sends to these", "everyone else"), ("B", "dropped", "Rule B leaves these out", "bought in the last 4 days, over 15 receipts"))
    for i, (rule, group, name, who) in enumerate(names):
        y = 116 + i * 52
        p.text(0, y - 2, name, 14, weight=600)
        p.text(0, y + 15, who, 12.5, "second")
        for half, (_, colour, down) in halves.items():
            g = tables[half][rule, group]
            p.line(x(g["rubles_per_sms"] - g["rubles_pm"]), y + down, x(g["rubles_per_sms"] + g["rubles_pm"]), y + down, colour, 2)
            p.dot(x(g["rubles_per_sms"]), y + down, colour, 4)
        words.append(f"{name}: {tables['train'][rule, group]['rubles_per_sms']:.1f} on the first half, {tables['holdout'][rule, group]['rubles_per_sms']:.1f} on the second.")
    return p.svg(330, " ".join(words))


def model_curve(root, colours):
    table = [{**r, **{k: float(r[k]) for k in ("share", "revenue", "pm")}} for r in rows(root, "22_revenue_curve.csv")]
    model, rules = [r for r in table if r["what"] == "model"], [r for r in table if r["what"] != "model"]
    p = Picture(colours, "A model with 25 facts about each client does little better than a rule with two",
                "X5, second half: extra sales per 1,000 clients, in thousands of roubles, by share of clients sent a text")
    x, y = scale(0, 1, 34, 736), scale(0, 16000, 300, 72)
    for value in range(0, 16001, 4000):
        p.line(34, y(value), 736, y(value), "grid")
        p.text(26, y(value) + 4.5, f"{value // 1000}", colour="second", anchor="end")
    for value in (0, 0.25, 0.5, 0.75, 1):
        p.text(x(value), 320, f"{value:.0%}", colour="second", anchor="middle")
    p.path([(x(0), y(0)), (x(1), y(model[-1]["revenue"]))], "rest")
    p.path([(x(r["share"]), y(r["revenue"])) for r in model], "accent")
    p.text(x(0.3) - 10, y(next(r["revenue"] for r in model if r["share"] == 0.3)) - 10, "the model's choice", anchor="end")
    p.text(x(0.36) + 10, y(0.36 * model[-1]["revenue"]) + 12, "a random choice")
    for r in rules:
        p.dot(x(r["share"]), y(r["revenue"]), "ink")
        p.text(x(r["share"]) + 12, y(r["revenue"]) + 16, r["what"], 14, weight=600)
    return p.svg(328, f"Sending to everyone brings {model[-1]['revenue']:,.0f} roubles. " + " ".join(f"{r['what'].capitalize()}: {r['revenue']:,.0f} from {r['share']:.0%} of clients." for r in rules))


CHARTS = {"worth": worth, "four-datasets": four_datasets, "who-responds": who_responds, "both-halves": both_halves, "model-curve": model_curve}


def draw(root, folder=None):
    folder = folder or root / "docs/images"
    for name, chart in CHARTS.items():
        for theme, colours in THEMES.items():
            (folder / f"{name}-{theme}.svg").write_text(chart(Path(root), colours), encoding="utf-8", newline="\n")


def preview(root):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colours, b = THEMES["light"], scores(root, "holdout")
    with plt.rc_context({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 24}):
        figure = plt.figure(figsize=(12.8, 6.4), dpi=100, facecolor=colours["surface"])
        page = figure.add_axes((0, 0, 1, 1), xlim=(0, 1280), ylim=(640, 0))
        page.axis("off")
        page.text(80, 118, "Who should get the offer?", size=44, weight="bold", color=colours["ink"])
        page.text(80, 172, "Everyone except the regulars who had just been in", size=25, color=colours["ink"])
        page.text(80, 222, "What one text earned, in roubles of margin, with 95% ranges", size=17, color=colours["second"])
        x = scale(-1, 7, 520, 1200)
        page.axvspan(x(2), x(4), ymin=1 - 530 / 640, ymax=1 - 296 / 640, color=colours["grid"], linewidth=0)
        page.text(x(3), 282, "a text costs 2 to 4", size=17, color=colours["second"], ha="center")
        for y, name, who, group, colour in ((360, "Everyone else", "64% of clients", b["B", "kept"], "accent"), (470, "Regulars who had just been in", "84% of them buy anyway", b["B", "dropped"], "rest")):
            mean, half = MARGIN * group["rubles_per_sms"], MARGIN * group["rubles_pm"]
            page.text(80, y, name, size=22, weight="bold", color=colours["ink"])
            page.text(80, y + 34, who, size=17, color=colours["second"])
            page.plot([x(mean - half), x(mean + half)], [y, y], color=colours[colour], linewidth=4, solid_capstyle="round")
            page.plot([x(mean)], [y], "o", markersize=19, color=colours[colour], markeredgecolor=colours["surface"], markeredgewidth=3)
            page.text(x(mean), y - 26, f"{mean:.1f}", size=24, weight="bold", color=colours["ink"], ha="center")
        page.text(80, 582, "A study of four public experiments. Rules chosen on one half of the clients, locked, and scored once on the other", size=16, color=colours["second"])
        figure.savefig(root / "docs/images/preview.png", facecolor=colours["surface"])
        plt.close(figure)


if __name__ == "__main__":
    draw(Path(__file__).resolve().parent)
    preview(Path(__file__).resolve().parent)
