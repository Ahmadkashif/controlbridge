import csv
import json
import re
from pathlib import Path

import pytest

from controlbridge.books import SOURCES, BadBook, fetch, load, read
from controlbridge.cli import main
from controlbridge.rank import Book, words

ROOT = Path(__file__).parent.parent
MADE_UP = json.loads((ROOT / "src/controlbridge/data/made-up.json").read_text())
HARBOUR = MADE_UP["books"]["Harbour Office Rules"]
ids = lambda ms: [m.rule["id"] for m in ms]


@pytest.fixture
def books(tmp_path):
    p = tmp_path / "books.json"
    p.write_text(json.dumps(MADE_UP["books"]))
    return str(p)


# C1: reads the catalogs (a made-up one in the same format)
def catalog():
    part = lambda name, prose, **k: {"name": name, "prose": prose, **k}
    return {"catalog": {"groups": [{"title": "doors", "controls": [
        {"id": "zz-1", "title": "Locks", "params": [{"id": "p1", "label": "a time"}, {"id": "p2", "select": {"choice": ["daily", "after {{ insert: param, p1 }}"]}}],
         "links": [{"rel": "related", "href": "#zz-3"}, {"rel": "related", "href": "#zz-2"}, {"rel": "reference", "href": "#zz-3"}],
         "parts": [part("statement", "Check locks {{ insert: param, p2 }}:", parts=[part("item", "front")]), part("guidance", "See [the list](#x)."), part("assessment-objective", "SECRET")],
         "controls": [{"id": "zz-1.1", "title": "Spare keys"}, {"id": "zz-1.2", "title": "Old", "props": [{"name": "status", "value": "withdrawn"}]}]},
        {"id": "zz-2", "title": "Gone", "props": [{"name": "status", "value": "withdrawn"}]},
        {"id": "zz-3", "title": "Windows", "parts": [part("statement", "Close them.")]}]}]}}


def test_reads_a_catalog():
    b = read("SP 800-53", catalog())
    one = b["rules"][0]
    assert [r["id"] for r in b["rules"]] == ["ZZ-1", "ZZ-3"]                     # withdrawn rules are left out
    assert one["text"] == "Check locks daily; after a time: front" and one["guidance"] == "See the list."
    assert one["parts"] == ["Spare keys"] and b["links"] == [["ZZ-1", "ZZ-3"]]


def test_fetch_asks_once_for_each_book(tmp_path):
    asked = []
    fetch(tmp_path / "b.json", lambda url: asked.append(url) or json.dumps(catalog()))
    assert len(asked) == len(SOURCES) and set(load(tmp_path / "b.json")) == set(SOURCES)


# C2: ranking
def test_made_up_rules():
    b = Book(HARBOUR["rules"], HARBOUR["links"])
    best = {s["id"]: ids(b.find(s["text"], 2)) for s in MADE_UP["books"]["Corner Shop Charter"]["rules"]}
    assert best["S1"] == ["H-2", "H-3"] and set(best["S2"]) == {"H-5", "H-6"}
    assert [best[s][0] for s in ("S3", "S4", "S5", "S6")] == ["H-9", "H-12", "H-7", "H-11"]


RULES = [{"id": "A", "title": "Backup", "text": "Copy files at night"}, {"id": "B", "title": "Restore drill", "text": "Practice twice a year"}, {"id": "C", "title": "Visitors", "text": "Sign the book"}]


def test_a_rule_without_shared_words_is_found_through_a_link():           # hard case
    b = Book(RULES, [["B", "A"]])
    got = b.find("nightly file copy")
    assert ids(got) == ["A", "B"] and got[1].shared == [] and got[1].via == ["A"]
    assert ids(b.find("nightly file copy", link=0)) == ["A"]


def test_a_rule_is_not_its_own_match():
    b = Book(HARBOUR["rules"], HARBOUR["links"])
    for r in HARBOUR["rules"]:
        assert r["id"] not in ids(b.find(r["title"] + " " + r["text"], 12, skip=r["id"]))


def test_nothing_in_common():
    assert Book(RULES).find("zebra") == [] and Book(RULES).find("") == [] and Book([]).find("file") == []


def test_word_forms():
    assert words("backups backup") == ["backup", "backup"] and words("The organization used it") == []


# C3: command line
def test_find(books, capsys):
    assert main(["find", "s6", "--in", "harbour", "--books", books, "--count", "2"]) == 0
    out = capsys.readouterr()
    assert out.out.startswith(" 1. H-11") and "shares: false, messages" in out.out and "Corner Shop Charter S6" in out.err
    assert main(["find", "zebra", "--in", "harbour", "--books", books]) == 0
    assert "No rule" in capsys.readouterr().out
    assert main(["find", "customer files", "--in", "harbour", "--books", books, "--json"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["shared"] == ["customer", "files"]


def test_draft(books, tmp_path, capsys):
    own, out = tmp_path / "own.csv", tmp_path / "draft.csv"
    own.write_text("ID,Text\nP1,\"Copies, every night\"\nP2,\n")
    assert main(["draft", str(own), "--in", "harbour", "--books", books, "--count", "2", "--out", str(out)]) == 0
    got = list(csv.DictReader(out.open()))
    assert [r["your_rule"] for r in got] == ["P1", "P1"] and got[0]["rule"] == "H-5" and got[0]["checked_by_a_person"] == ""


def test_clear_errors(books, tmp_path, capsys):
    assert main(["find", "x", "--in", "a", "--books", str(tmp_path / "no.json")]) == 2 and "controlbridge fetch" in capsys.readouterr().err
    assert main(["find", "x", "--in", "nothing", "--books", books]) == 2 and "Harbour Office Rules" in capsys.readouterr().err
    (tmp_path / "bad.csv").write_text("a,b\n1,2\n")
    assert main(["draft", str(tmp_path / "bad.csv"), "--in", "harbour", "--books", books]) == 2
    (tmp_path / "bad.json").write_text('{"X": {"rules": [{"id": "1"}]}}')
    with pytest.raises(BadBook):
        load(tmp_path / "bad.json")


# C4 and C5: the demo, the record, and no rule text from NIST
def test_demo(tmp_path):
    assert main(["demo", "--out", str(tmp_path / "p.html")]) == 0
    page = (tmp_path / "p.html").read_text()
    assert "made up" in page and not re.search(r'(?:src|href)="|https?://|@import', page)


def test_readme_numbers_match_the_record():
    readme = (ROOT / "README.md").read_text()
    r = json.loads((ROOT / "src/controlbridge/data/result.json").read_text())
    for w in ("controlbridge", "words", "tfidf", "popular"):
        assert " | ".join(f"{r[f]['found'][w][k]}%" for f in ("CSF 1.1", "PF 1.0") for k in ("first", "top5", "top10")) in readme, w
    assert set(r) == {"CSF 1.1", "PF 1.0"} and not re.search(r"[A-Z]{2}-\d", json.dumps(r))
