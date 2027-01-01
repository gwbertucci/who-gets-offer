"""The study's own scripts on made-up customers whose answer is known, and the edges of every rule."""
import hashlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import made_up

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "study"))
import models_x5  # noqa: E402
import rules_hillstrom  # noqa: E402
import rules_lenta  # noqa: E402
import rules_x5  # noqa: E402


def step(world, script, *arguments):
    done = subprocess.run([sys.executable, str(world / script), *arguments], capture_output=True, env={**os.environ, "PYTHONUTF8": "1"})
    assert done.returncode == 0, done.stderr.decode("utf-8", "replace")
    return done.stdout.decode("utf-8").replace("\r\n", "\n")


def scored(tmp_path, kept, dropped):
    """Summary, split, and the locked rules scored on the held-out half, as the study did it."""
    made_up.write_world(tmp_path, kept, dropped)
    for name in ("eda/x5_purchases_summary.py", "study/01_split_x5.py", "study/06_score_rules_x5.py", "study/07_check_holdout.py",
                 "study/rules_x5.py", "study/RULES_LOCKED.md", "study/LOCK.sha256"):
        (tmp_path / name).parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT / name, tmp_path / name)
    (tmp_path / "splits").mkdir(), (tmp_path / "study/out").mkdir()
    step(tmp_path, "eda/x5_purchases_summary.py")
    step(tmp_path, "study/01_split_x5.py")
    # The scoring script knows the real split by its checksum, and the lock knows the script by its own.
    # In this copy alone both are set to the made-up split.
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    script, lock = tmp_path / "study/06_score_rules_x5.py", tmp_path / "study/LOCK.sha256"
    before = sha(script)
    code, found = re.subn(r'== "[0-9a-f]{64}"', f'== "{sha(tmp_path / "splits/x5_split.csv")}"', script.read_text(encoding="utf-8"))
    assert found == 1
    script.write_text(code, encoding="utf-8", newline="\n")
    lock.write_text(lock.read_text(encoding="utf-8").replace(before, sha(script)), encoding="utf-8", newline="\n")
    step(tmp_path, "study/06_score_rules_x5.py", "holdout")
    table = pd.read_csv(tmp_path / "study/out/06_scores_holdout.csv")
    return table[table.rule == "B"].set_index("group")


@pytest.fixture(scope="module")
def planted(tmp_path_factory):
    world = tmp_path_factory.mktemp("planted")
    return world, scored(world, kept=150, dropped=0)


def test_a_planted_effect_is_found(planted):
    _, b = planted
    for group, buyers in (("kept (SMS sent)", 150), ("dropped (no SMS)", 0)):
        found = b.loc[group]
        assert abs(found.buyers_per_1000 - buyers) < 3 * found.buyers_pm / 1.96
        assert found.rubles_per_sms == pytest.approx(found.buyers_per_1000 / 1000 * made_up.RECEIPT)
    assert b.loc["gap kept minus dropped"].reading == "HOLDS"


def test_the_same_effect_for_everyone_is_not_read_as_a_rule(tmp_path):
    b = scored(tmp_path, kept=60, dropped=60)
    assert b.loc["gap kept minus dropped"].reading != "HOLDS"


def test_the_two_halves(planted):
    world, _ = planted
    split = pd.read_csv(world / "splits/x5_split.csv").merge(pd.read_csv(world / "data/raw/x5/uplift_train.csv.gz"), on="client_id")
    assert len(split) == split.client_id.nunique() == 8000
    assert pd.crosstab(split.part, split.treatment_flg).to_numpy().tolist() == [[2000, 2000], [2000, 2000]]


def test_the_split_is_never_written_twice(planted):
    world, _ = planted
    before = (world / "splits/x5_split.csv").read_bytes()
    again = subprocess.run([sys.executable, str(world / "study/01_split_x5.py")], capture_output=True, text=True)
    assert again.returncode and "frozen" in again.stderr
    assert (world / "splits/x5_split.csv").read_bytes() == before


def test_the_rules_are_not_scored_once_something_locked_has_changed(planted, tmp_path):
    world = shutil.copytree(planted[0], tmp_path / "world")
    with open(world / "study/rules_x5.py", "a", encoding="utf-8") as f:
        f.write("\nRECENT_DAYS = 5\n")
    again = subprocess.run([sys.executable, str(world / "study/06_score_rules_x5.py"), "holdout"], capture_output=True, text=True)
    assert again.returncode and "rules_x5.py changed after the lock" in again.stderr


def test_the_check_by_another_route_agrees(planted):
    world, b = planted
    gap = b.loc["gap kept minus dropped"]
    # The check also covers the learning half, whose scores this world does not need.
    printed = step(world, "study/07_check_holdout.py")
    found = re.findall(r"gap kept minus dropped: \{'buyers per 1,000': ([-\d.]+), 'rubles per SMS': ([-\d.]+)\}", printed)[1]
    assert [float(x) for x in found] == pytest.approx([gap.buyers_per_1000, gap.rubles_per_sms], abs=0.051)


# the edges of the rules: True means the message is sent

def x5(days, receipts):
    return pd.DataFrame({"last": [pd.Timestamp("2019-03-19") - pd.Timedelta(days=d) for d in days], "n_tx": receipts})


def test_rules_at_x5():
    assert rules_x5.rule_a(x5([0, 4, 5, 22], [1, 1, 1, 1])).tolist() == [False, False, True, True]
    # A purchase at any hour of 15 March is 3 whole days before midnight on the 19th; the evening of the 14th is 4.
    late = pd.DataFrame({"last": pd.to_datetime(["2019-03-14 23:59:59", "2019-03-14 00:00:00", "2019-03-13 23:59:59"]), "n_tx": 1})
    assert rules_x5.rule_a(late).tolist() == [False, True, True]
    assert rules_x5.rule_b(x5([4, 4, 5, 5], [15, 16, 15, 16])).tolist() == [True, False, True, True]


def test_rules_at_hillstrom():
    d = pd.DataFrame({"recency": [6, 7, 6, 6, 7], "history": [500, 500, 158.11, 158.12, 158.12]})
    assert rules_hillstrom.rule_a(d).tolist() == [False, True, False, False, True]
    assert rules_hillstrom.rule_b(d).tolist() == [False, True, True, False, True]


def test_rules_at_lenta():
    d = pd.DataFrame({"food_share_15d": [0, 0.1, 0, 0, np.nan], "promo_share_15d": [0, 0, 0.1, 0, np.nan], "mean_discount_depth_15d": [0, 0, 0, 0.1, np.nan],
                      "cheque_count_6m_g1": [40, 10, 10, 10, 40], "cheque_count_6m_g2": [0, 7, 8, np.nan, 0], "cheque_count_3m_g1": 100})
    assert rules_lenta.rule_a(d).tolist() == [True, False, False, False, True]
    assert rules_lenta.rule_b(d).tolist() == [True, True, False, True, True]


# the model's arithmetic

def test_the_lowest_scores():
    assert models_x5.lowest([5, 1, 3, 2, 4], 0.4).tolist() == [False, True, False, True, False]
    assert models_x5.lowest([1, 1, 1, 1], 0.5).tolist() == [True, True, False, False]  # equal scores: in the order they came
    assert models_x5.lowest([1, 2], 0).tolist() == [False, False]


def test_revenue_given_up():
    d = pd.DataFrame({"treatment_flg": [1, 1, 0, 0, 1, 0], "value": [300.0, 100.0, 50.0, 150.0, 999.0, 0.0]})
    lost, error = models_x5.dropped_revenue(d, np.array([True, True, True, True, False, False]))
    # 100 roubles a client (200 with the text, 100 without) over the four of six who are left out
    assert lost == pytest.approx(1000 * 4 / 6 * 100)
    assert error == pytest.approx(1000 * 4 / 6 * np.sqrt(20000 / 2 + 5000 / 2))


def test_the_models_target_averages_to_the_effect():
    rng = np.random.default_rng(0)
    d = pd.DataFrame(rng.normal(size=(20000, len(models_x5.FEATURES))), columns=models_x5.FEATURES)
    d["treatment_flg"] = rng.permutation(np.arange(20000) % 2)
    light = d.n_tx < 0
    d["target"] = (rng.random(20000) < 0.4 + 0.2 * d.treatment_flg * light).astype(float)
    target = models_x5._residual_target(d, "target")
    for group, effect in ((light, 0.2), (~light, 0.0)):
        assert abs(target[group].mean() - effect) < 3 * target[group].std() / np.sqrt(group.sum())
