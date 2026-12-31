"""Get NIST's rulebooks from NIST's own files, and read rulebooks of your own."""
import csv
import json
import re
import urllib.request
from pathlib import Path

BASE = "https://raw.githubusercontent.com/usnistgov/oscal-content/main/nist.gov/"
SOURCES = {"SP 800-53": "SP800-53/rev5/json/NIST_SP-800-53_rev5_catalog.json", "SP 800-171": "SP800-171/rev3/json/NIST_SP800-171_rev3_catalog.json", "CSF 2.0": "CSF/v2.0/json/NIST_CSF_v2.0_catalog.json"}
SAVED = "rulebooks.json"


class BadBook(ValueError):
    pass


def gone(c):
    return any(p["name"] == "status" for p in c.get("props", []))


def fill(text, params):
    """Put the label of an open value where the rule has a blank, and drop web links."""
    for _ in range(4):
        text = re.sub(r"\{\{\s*insert: param, ([^ }]+)\s*\}\}", lambda m: params.get(m[1], ""), text)
    return re.sub(r"\s+", " ", re.sub(r"\[([^\]]*)\]\(#[^)]*\)", r"\1", text)).strip()


def prose(part, kinds):
    if part.get("name") not in kinds:
        return []
    return [t for t in [part.get("prose", "")] + [t for p in part.get("parts", []) for t in prose(p, kinds)] if t]


def label(p):
    return "; ".join(p["select"].get("choice", [])) if "select" in p else p.get("label", "")


def read(name, catalog):
    """The live rules of one NIST catalog, and the related links inside it."""
    rules, links = [], []
    for g in catalog["catalog"]["groups"]:
        for c in g["controls"]:
            if gone(c):
                continue
            kids = [k for k in c.get("controls", []) if not gone(k)]
            for r in kids if name == "CSF 2.0" else [c]:
                params = {p["id"]: label(p) for p in r.get("params", [])}
                get = lambda *kinds: fill(" ".join(t for p in r.get("parts", []) for t in prose(p, kinds)), params)
                rid = r["id"].rsplit("_", 1)[-1].upper()
                rules.append({"id": rid, "group": g["title"].title() + (f": {c['title']}" if r is not c else ""), "title": "" if r["title"] == r["id"] else r["title"],
                              "text": get("statement", "item"), "guidance": "" if r is not c else get("guidance"), "parts": [] if r is not c else [k["title"] for k in kids]})
                links += [[rid, l["href"][1:].upper()] for l in r.get("links", []) if l["rel"] == "related"]
    known = {r["id"] for r in rules}
    return {"rules": rules, "links": [l for l in links if set(l) <= known]}


def fetch(path=SAVED, get=None):
    """Download each catalog once. The result stays on your machine."""
    get = get or (lambda url: urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "generic-client"}), timeout=60).read())
    books = {name: read(name, json.loads(get(BASE + where))) for name, where in SOURCES.items()}
    Path(path).write_text(json.dumps(books))
    return books


def check(books, path):
    if not isinstance(books, dict) or not books:
        raise BadBook(f"{path}: expected rulebooks by name")
    for name, b in books.items():
        if not isinstance(b, dict) or not isinstance(b.get("rules"), list) or not all(isinstance(r, dict) and r.get("id") and (r.get("text") or r.get("title")) for r in b["rules"]):
            raise BadBook(f"{path}: every rule in {name!r} needs an id, and a text or a title")
    return books


def load(path):
    try:
        return check(json.loads(Path(path).read_text(encoding="utf-8")), path)
    except json.JSONDecodeError as e:
        raise BadBook(f"{path}: {e}") from None


def rows(path):
    """Your own rules from a CSV with the columns id, title and text. Title may be left out."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        out = [{(k or "").strip().lower(): (v or "").strip() for k, v in r.items() if isinstance(v, str) or v is None} for r in csv.DictReader(f)]
    if not out or not {"id", "text"} <= out[0].keys():
        raise BadBook(f"{path}: expected a CSV with the columns id and text")
    return [r for r in out if r["text"] or r.get("title")]
