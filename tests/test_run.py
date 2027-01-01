"""run.py: what it downloads, what it runs, and how it compares."""
import gzip
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import run  # noqa: E402


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    return path


# what it runs

def test_every_script_is_run_and_every_printout_is_made():
    scripts = {x.relative_to(ROOT).as_posix() for x in [*ROOT.glob("eda/*.py"), *ROOT.glob("study/[0-9]*.py")]}
    assert {script for script, _, _ in run.STEPS} == scripts
    printouts = {x.relative_to(ROOT).as_posix() for x in [*ROOT.glob("eda/*.txt"), *ROOT.glob("study/out/*.txt")]}
    assert {out for _, _, out in run.STEPS} == printouts
    assert len(run.STEPS) == len({out for _, _, out in run.STEPS}) == 34


def small_study(tmp_path, monkeypatch, scripts):
    """A study of a few lines in place of the real one."""
    root = tmp_path / "study-folder"
    for name, code in scripts.items():
        write(root / name, code)
    write(root / "data/raw/file.csv", "a\n1\n")
    monkeypatch.setattr(run, "ROOT", root)
    monkeypatch.setattr(run, "RAW", {"file.csv": None})
    monkeypatch.setattr(run, "STEPS", [(name, [], str(Path(name).with_suffix(".txt").as_posix())) for name in scripts])
    return root


def test_the_steps_run_in_a_copy_and_in_order(tmp_path, monkeypatch):
    root = small_study(tmp_path, monkeypatch, {
        "eda/one.py": "import pathlib\nroot = pathlib.Path(__file__).resolve().parents[1]\n(root / 'eda/made.csv').write_text((root / 'data/raw/file.csv').read_text())\nprint('± Ж')\n",
        "study/two.py": "import pathlib\nprint((pathlib.Path(__file__).resolve().parents[1] / 'eda/made.csv').read_text().split())\n"})
    run.rebuild(root / "build")
    assert (root / "build/eda/one.txt").read_text(encoding="utf-8") == "± Ж\n"
    assert (root / "build/study/two.txt").read_text(encoding="utf-8") == "['a', '1']\n"
    assert not (root / "eda/made.csv").exists()


def test_a_step_that_fails_stops_the_run_and_is_named(tmp_path, monkeypatch, capsys):
    root = small_study(tmp_path, monkeypatch, {"eda/one.py": "raise ValueError('no such column')\n", "study/two.py": "print('late')\n"})
    with pytest.raises(SystemExit) as stopped:
        run.rebuild(root / "build")
    assert "eda/one.py" in str(stopped.value) and "no such column" in str(stopped.value)
    assert not (root / "build/study/two.txt").exists()


def test_it_does_not_run_without_the_data(tmp_path, monkeypatch):
    root = small_study(tmp_path, monkeypatch, {"eda/one.py": "print(1)\n"})
    (root / "data/raw/file.csv").rename(root / "data/raw/other.csv")
    with pytest.raises(SystemExit, match="file.csv.*python run.py download"):
        run.rebuild(root / "build")


def test_an_older_build_is_not_mixed_with_the_new_one(tmp_path, monkeypatch):
    root = small_study(tmp_path, monkeypatch, {"eda/one.py": "print(1)\n"})
    write(root / "build/eda/one.txt", "older\n")
    with pytest.raises(SystemExit, match="build"):
        run.rebuild(root / "build")
    assert (root / "build/eda/one.txt").read_text(encoding="utf-8") == "older\n"


def test_weights_that_differ_change_one_line_of_the_copied_lock(tmp_path):
    lock = write(tmp_path / "study/LOCK_LENTA.sha256", "aa  rules_lenta.py\nbb  out/11_lenta_propensity.npz\n")
    weights = write(tmp_path / "study/out/11_lenta_propensity.npz", "other digits")
    new = hashlib.sha256(weights.read_bytes()).hexdigest()
    assert run.refresh_lenta_lock(tmp_path) is True
    assert lock.read_text(encoding="utf-8") == f"aa  rules_lenta.py\n{new}  out/11_lenta_propensity.npz\n"
    assert run.refresh_lenta_lock(tmp_path) is False


# how it compares

@pytest.mark.parametrize("new, outcome, gap", [
    ("gap 14.7 ± 8.7 HOLDS\n", "identical", 0),
    ("gap 14.7 ± 8.7 HOLDS\r\n", "identical", 0),
    ("gap 14.8 ± 8.7 HOLDS\n", "same words", 0.1),
    ("gap  14.7 ±  9.0 HOLDS\n", "same words", 0.3),
    ("gap -14.7 ± 8.7 HOLDS\n", "same words", 29.4),
    ("gap 14.7 ± 8.7 FAILS\n", "different", None),
    ("gap 14.7 ± 8.7\n", "different", None),
])
def test_two_printouts_compared(tmp_path, new, outcome, gap):
    old = write(tmp_path / "old.txt", "gap 14.7 ± 8.7 HOLDS\n")
    other = tmp_path / "new.txt"
    other.write_bytes(new.encode("utf-8"))
    found, by = run.compare_file(old, other)
    assert found == outcome
    assert by is None if gap is None else by == pytest.approx(gap)


def test_a_result_the_run_did_not_make_is_a_difference(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(run, "ROOT", tmp_path)
    write(tmp_path / "study/out/a.txt", "1\n"), write(tmp_path / "study/out/b.csv", "2\n")
    write(tmp_path / "build/study/out/a.txt", "1\n")
    assert run.compare(tmp_path / "build") is False
    assert re.search(r"different +study/out/b\.csv", capsys.readouterr().out)
    write(tmp_path / "build/study/out/b.csv", "2\n")
    assert run.compare(tmp_path / "build") is True


# what it downloads

@pytest.fixture
def one_file(tmp_path, monkeypatch):
    content = b"client,bought\n1,0\n"
    source = tmp_path / "source.csv.gz"
    monkeypatch.setattr(run, "RAW", {"x5/file.csv.gz": (source.as_uri(), hashlib.sha256(content).hexdigest())})
    return content, source, tmp_path / "raw"


def test_a_file_packed_another_way_is_accepted(one_file):
    content, source, raw = one_file
    for level in (1, 9):
        source.write_bytes(gzip.compress(content, level, mtime=level))
        run.download(raw)
        assert gzip.decompress((raw / "x5/file.csv.gz").read_bytes()) == content


def test_other_contents_are_refused_and_not_kept(one_file):
    content, source, raw = one_file
    source.write_bytes(gzip.compress(content + b"2,1\n"))
    with pytest.raises(SystemExit, match="x5/file.csv.gz"):
        run.download(raw)
    assert not (raw / "x5/file.csv.gz").exists()


def test_a_file_that_is_there_is_checked_and_not_fetched_again(one_file, capsys):
    content, source, raw = one_file
    (raw / "x5").mkdir(parents=True)
    (raw / "x5/file.csv.gz").write_bytes(gzip.compress(content))
    run.download(raw)  # the source does not exist
    (raw / "x5/file.csv.gz").write_bytes(gzip.compress(b"something else"))
    with pytest.raises(SystemExit, match="x5/file.csv.gz"):
        run.download(raw)
    assert gzip.decompress((raw / "x5/file.csv.gz").read_bytes()) == b"something else"  # left for the reader to look at


def test_the_command_line():
    done = subprocess.run([sys.executable, str(ROOT / "run.py")], capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 2 and "download" in done.stderr
