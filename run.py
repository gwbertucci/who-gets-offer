"""Rebuild the study from the public data, and compare it with the published results.

  python run.py download   fetch the six public files (1.1 GB) into data/raw and check each one
  python run.py all        run every step in a copy, build/, then compare it with the published results
  python run.py compare    compare build/ with the published results again
  python run.py charts     draw the charts of the pages, and the preview image, again from study/out
"""
import argparse
import gzip
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RELEASES = "https://github.com/maks-sh/scikit-uplift-data/releases/download/"

# Where each file is, and the SHA-256 of what is inside it. The source has packed two of the X5 files again since
# this study fetched them, so a checksum of the packed file would refuse a good copy.
RAW = {
    "x5/clients.csv.gz": (RELEASES + "x5-v1/clients.csv.gz", "0135e7a3dfb2174c0fff4033cc895c070794e3c19bf5a6b2a685f4acde32e7ba"),
    "x5/uplift_train.csv.gz": (RELEASES + "x5-v1/uplift_train.csv.gz", "ae3dc4c17e98426fa4233fa03421328d259b8720e56ad0380b260ca2edd19bd4"),
    "x5/purchases.csv.gz": (RELEASES + "x5-v1/purchases.csv.gz", "a9e132e3dde95655a0074622bb93af0616b7c4f047e71c4ce7322e2fe6d262c1"),
    "hillstrom/hillstorm_no_indices.csv.gz": (RELEASES + "hillstrom-v1/hillstorm_no_indices.csv.gz", "00a6a868e05a9ffe7382da51629f6d6dce88c5acfc945e79d314ebc78fd3a2c0"),
    "lenta/lenta_dataset.csv.gz": (RELEASES + "lenta-v1/lenta_dataset.csv.gz", "99712398986a9ac47286aed82639952ed9058f68303534da7698d30477ff6d43"),
    "criteo/criteo-research-uplift-v2.1.csv.gz": (RELEASES + "criteo-v1/criteo.csv.gz", "e4d7c710ca1f38e523309d0f8a0745d1b53e7392d51f20d1088b6cfeaef222ef"),
}

# Script, its argument, and the file its printout goes to; in the order they need one another.
STEPS = [
    ("eda/eda_hillstrom.py", [], "eda/hillstrom.txt"),
    ("eda/x5_purchases_summary.py", [], "eda/x5_purchases.txt"),
    ("eda/eda_x5.py", [], "eda/x5.txt"),
    ("eda/x5_basket_value.py", [], "eda/x5_basket_value.txt"),
    ("eda/x5_gender_u.py", [], "eda/x5_gender_u.txt"),
    ("study/01_split_x5.py", [], "study/out/01_split.txt"),
    ("study/02_baseline_x5.py", [], "study/out/02_baseline.txt"),
    ("study/03_train_stats_x5.py", [], "study/out/03_train_stats.txt"),
    ("study/04_rule_recency_train.py", [], "study/out/04_rule_recency_train.txt"),
    ("study/05_recency_x_spend_train.py", [], "study/out/05_recency_x_spend_train.txt"),
    ("study/06_score_rules_x5.py", ["train"], "study/out/06_scores_train.txt"),
    ("study/06_score_rules_x5.py", ["holdout"], "study/out/06_scores_holdout.txt"),
    ("study/07_check_holdout.py", [], "study/out/07_check_holdout.txt"),
    ("study/08_lenta_features.py", [], "study/out/08_lenta_features.txt"),
    ("study/09_lenta_mapping.py", [], "study/out/09_lenta_mapping.txt"),
    ("study/10_lenta_balance.py", [], "study/out/10_lenta_balance.txt"),
    ("study/11_lenta_propensity.py", [], "study/out/11_lenta_propensity.txt"),
    ("study/12_score_rules_hillstrom.py", ["placebo"], "study/out/12_hillstrom_placebo.txt"),
    ("study/12_score_rules_hillstrom.py", ["score"], "study/out/12_hillstrom_scores.txt"),
    ("study/13_score_rules_lenta.py", ["placebo"], "study/out/13_lenta_placebo.txt"),
    ("study/13_score_rules_lenta.py", ["score"], "study/out/13_lenta_scores.txt"),
    ("study/14_hillstrom_best_email.py", [], "study/out/14_hillstrom_best_email.txt"),
    ("study/15_decision_two_cases.py", [], "study/out/15_decision_two_cases.txt"),
    ("study/16_x5_features.py", [], "study/out/16_x5_features.txt"),
    ("study/17_x5_model_cv.py", [], "study/out/17_x5_model_cv.txt"),
    ("study/18_criteo_check.py", [], "study/out/18_criteo_check.txt"),
    ("study/19_effect_by_baseline.py", ["x5"], "study/out/19_baseline_x5.txt"),
    ("study/19_effect_by_baseline.py", ["hillstrom"], "study/out/19_baseline_hillstrom.txt"),
    ("study/19_effect_by_baseline.py", ["lenta"], "study/out/19_baseline_lenta.txt"),
    ("study/19_effect_by_baseline.py", ["criteo"], "study/out/19_baseline_criteo.txt"),
    ("study/20_score_model_x5.py", ["rehearse"], "study/out/20_model_rehearsal.txt"),
    ("study/20_score_model_x5.py", ["score"], "study/out/20_model_scores.txt"),
    ("study/21_balance_all.py", [], "study/out/21_balance_all.txt"),
    ("study/22_revenue_curve.py", [], "study/out/22_revenue_curve.txt"),
]
LENTA_WEIGHTS = "out/11_lenta_propensity.npz"
NUMBER = re.compile(r"[-+]?\d[\d,]*(?:\.\d+)?(?:e[-+]?\d+)?")


def sha256(path, inside=False):
    """Of the file, or of what is inside a gzip."""
    found = hashlib.sha256()
    with gzip.open(path) if inside else open(path, "rb") as f:
        while block := f.read(1 << 22):
            found.update(block)
    return found.hexdigest()


def download(raw):
    for name, (address, expected) in RAW.items():
        path = raw / name
        if path.exists():
            if sha256(path, inside=True) != expected:
                raise SystemExit(f"{name} is in {raw} already, but is not the file this study used: move it away and run this again")
            print(f"{name}: here already, contents as expected", flush=True)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        arriving = path.with_name(path.name + ".part")
        print(f"{name}: fetching {address}", flush=True)
        try:
            with urllib.request.urlopen(address) as source, open(arriving, "wb") as f:
                shutil.copyfileobj(source, f, 1 << 20)
            good = sha256(arriving, inside=True) == expected
        except (OSError, EOFError) as error:
            raise SystemExit(f"{name}: the download failed ({error})") from error
        if not good:
            arriving.unlink()
            raise SystemExit(f"{name}: what came from {address} is not the file this study used, and was not kept")
        arriving.replace(path)
        print(f"{name}: {path.stat().st_size / 1e6:,.1f} MB, contents as expected", flush=True)


def refresh_lenta_lock(build):
    """On another computer the Lenta weights can differ in their last digits. The lock in the copy then follows them."""
    lock = build / "study/LOCK_LENTA.sha256"
    lines = lock.read_text(encoding="utf-8").splitlines()
    new = [f"{sha256(build / 'study' / LENTA_WEIGHTS)}  {LENTA_WEIGHTS}" if x.endswith(LENTA_WEIGHTS) else x for x in lines]
    lock.write_text("\n".join(new) + "\n", encoding="utf-8", newline="\n")
    return new != lines


def rebuild(build):
    missing = [name for name in RAW if not (ROOT / "data/raw" / name).exists()]
    if missing:
        raise SystemExit(f"not in data/raw: {', '.join(missing)}. First run: python run.py download")
    if build.exists() and any(build.iterdir()):
        raise SystemExit(f"{build} already holds a run: move it away or delete it first")
    for pattern in ("eda/*.py", "study/*.py", "study/*.md", "study/*.sha256"):
        for source in ROOT.glob(pattern):
            copy = build / source.relative_to(ROOT)
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, copy)
    for name in RAW:
        link = build / "data/raw" / name
        link.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(ROOT / "data/raw" / name, link)
        except OSError:  # another disk, or a system without links
            shutil.copyfile(ROOT / "data/raw" / name, link)
    for folder in ("splits", "study/out"):
        (build / folder).mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PYTHONUTF8": "1", "MPLCONFIGDIR": str(build / "matplotlib")}
    began = time.monotonic()
    for i, (script, arguments, out) in enumerate(STEPS, 1):
        start = time.monotonic()
        print(f"{i:2}/{len(STEPS)}  {' '.join([script, *arguments])}", end="", flush=True)
        with open(build / out, "wb") as f:
            done = subprocess.run([sys.executable, str(build / script), *arguments], cwd=build, env=env, stdout=f, stderr=subprocess.PIPE)
        if done.returncode:
            raise SystemExit(f"\n{script} failed:\n{done.stderr.decode('utf-8', 'replace')}")
        print(f"  {time.monotonic() - start:.0f} s", flush=True)
        if script == "study/11_lenta_propensity.py" and refresh_lenta_lock(build):
            print("       the Lenta weights differ from the locked ones, so the lock in build/ now follows them")
    print(f"done in {(time.monotonic() - began) / 60:.0f} minutes\n")


def compare_file(old, new):
    """"identical"; "same words", with the largest gap between two numbers; or "different"."""
    a, b = (x.read_bytes().decode("utf-8").replace("\r\n", "\n") for x in (old, new))
    if a == b:
        return "identical", 0.0
    if NUMBER.sub("#", a).split() != NUMBER.sub("#", b).split():
        return "different", None
    pairs = zip(NUMBER.findall(a), NUMBER.findall(b))
    return "same words", max(abs(float(x.replace(",", "")) - float(y.replace(",", ""))) for x, y in pairs)


def compare(build):
    """True unless a published result was not made, or was made with other words."""
    results = sorted(x for pattern in ("eda/*.txt", "study/out/*.txt", "study/out/*.csv") for x in ROOT.glob(pattern))
    counts = {"identical": 0, "same words": 0, "different": 0}
    for old in results:
        name = old.relative_to(ROOT).as_posix()
        outcome, gap = compare_file(old, build / name) if (build / name).exists() else ("different", None)
        counts[outcome] += 1
        if outcome != "identical":
            print(f"{outcome:12}{name}" + (f", largest gap between two numbers {gap:g}" if gap is not None else ""))
    print(f"{len(results)} published results: {counts['identical']} identical, {counts['same words']} with the same words "
          f"and other digits, {counts['different']} different")
    return not counts["different"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["download", "all", "compare", "charts"])
    command = parser.parse_args().command
    if command == "download":
        download(ROOT / "data/raw")
    elif command == "charts":
        import charts
        charts.draw(ROOT)
        charts.preview(ROOT)
    else:
        if command == "all":
            rebuild(ROOT / "build")
        sys.exit(0 if compare(ROOT / "build") else 1)


if __name__ == "__main__":
    main()
