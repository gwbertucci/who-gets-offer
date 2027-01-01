"""What may be public: no customer's row, no private word, and the rules and predictions as their checksums have them."""
import hashlib
import os
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
# X5 writes a client, a receipt, a shop or a product as ten characters, 0 to 9 and a to f.
AN_ID = re.compile(r"\b(?=[a-f]*\d)(?=\d*[a-f])[0-9a-f]{10}\b")
# A row of Hillstrom has no name for the customer: a spending band, the dollars spent, then ones and noughts.
HILLSTROM_ROW = re.compile(r"\d\) \$[\d,]+ - \$[\d,]+ +\d+\.\d\d +[01] +[01]")


def published():
    """Every file of the repository that .gitignore lets through. Its patterns are kept simple enough to read here."""
    lines = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    patterns = [x.strip().rstrip("/") for x in lines if x.strip() and not x.startswith("#")]
    paths = {x[1:] for x in patterns if x.startswith("/")}
    names = {x for x in patterns if not x.startswith("/")} | {".git"}

    def let_through(path):
        parts = path.relative_to(ROOT).parts
        return not names & set(parts) and not any("/".join(parts[: i + 1]) in paths for i in range(len(parts)))

    return sorted(x for x in ROOT.rglob("*") if x.is_file() and let_through(x))


def locks():
    lines = [(lock.name, *line.split()) for lock in sorted((ROOT / "study").glob("*.sha256")) for line in lock.read_text(encoding="utf-8").splitlines()]
    return [pytest.param(name, digest, id=f"{lock}-{name}") for lock, digest, name in lines]


def text(path):
    return "" if path.suffix == ".png" else path.read_text(encoding="utf-8")


def test_no_customers_row():
    found = {(str(x.relative_to(ROOT)), row) for x in published() for kind in (AN_ID, HILLSTROM_ROW) for row in kind.findall(text(x))[:2]}
    assert found == set()


def test_no_file_with_a_row_per_customer():
    assert [str(x.relative_to(ROOT)) for x in published() if x.stat().st_size > 1_000_000] == []


def test_no_private_word():
    # The names to look for are not written here: PRIVATE_WORDS points to a file outside the repository, one to a line.
    words = ["/Users" + "/", "/home" + "/"]
    if os.environ.get("PRIVATE_WORDS"):
        words += [x for x in Path(os.environ["PRIVATE_WORDS"]).read_text(encoding="utf-8").splitlines() if x.strip()]
    own_address = "github.com/gwbertucci/"
    found = {(str(x.relative_to(ROOT)), w) for x in published() for w in words if w.lower() in text(x).lower().replace(own_address, "")}
    assert found == set()


@pytest.mark.parametrize("name, digest", locks())
def test_locked_file_is_unchanged(name, digest):
    path = ROOT / "study" / name
    if name.endswith(".npz") and not path.exists():
        pytest.skip("one row per customer, so not published")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
