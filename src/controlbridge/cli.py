"""controlbridge: list the rules in another rulebook that ask for related things."""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

from .books import SAVED, BadBook, fetch, load, rows
from .rank import Book, words


def full(r):
    return " ".join(x for x in (r.get("title"), r.get("text")) if x)


def spelled(shared, text):
    """The shared words as the text spells them, not as stems."""
    seen = {}
    for w in re.findall(r"[A-Za-z]+", text):
        for s in words(w):
            seen.setdefault(s, w.lower())
    return [seen[s] for s in shared if s in seen]


def why(m, text):
    out = []
    if m.shared:
        out.append("shares: " + ", ".join(spelled(m.shared, text)[:5]))
    if m.via:
        out.append("linked to " + ", ".join(m.via[:3]))
    return "; ".join(out)


def short(r, n=90):
    t = r.get("title") or r["text"]
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + " ..."


def pick(books, name):
    """A rulebook by the start of its name, in any case."""
    got = [b for b in books if b.lower().startswith(name.lower())]
    if len(got) != 1:
        raise BadBook(f"no single rulebook called {name!r}. There are: {', '.join(books)}")
    return got[0]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["demo"]:
        from .page import demo
        return demo(argv[1:])
    ap = argparse.ArgumentParser(prog="controlbridge", description=__doc__, epilog="'controlbridge demo' runs offline on two made-up rulebooks.")
    sub = ap.add_subparsers(dest="do", required=True)
    f = sub.add_parser("fetch", help="download NIST's rulebooks once")
    f.add_argument("--books", default=SAVED, help="where to keep them")
    s = sub.add_parser("find", help="related rules for one rule or one text")
    s.add_argument("what", help="a rule number, or a text in quotes")
    d = sub.add_parser("draft", help="a draft mapping for a CSV of your own rules (columns id and text)")
    d.add_argument("file")
    d.add_argument("--out", default="-", help="a CSV file for the draft")
    for p in (s, d):
        p.add_argument("--books", default=SAVED, help="the file that 'fetch' made, or your own")
        p.add_argument("--in", dest="book", required=True, metavar="RULEBOOK", help="the rulebook to search, such as 'SP 800-53'")
        p.add_argument("--count", type=int, default=10)
    s.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.do == "fetch":
            for name, b in fetch(a.books).items():
                print(f"{name}: {len(b['rules'])} rules, {len(b['links'])} links")
            print(f"Saved in {a.books}")
            return 0
        if a.count < 1:
            ap.error("--count must be 1 or more")
        if not Path(a.books).exists():
            raise BadBook(f"{a.books} is not there. Run 'controlbridge fetch' once to download the rulebooks.")
        books = load(a.books)
        name = pick(books, a.book)
        book = Book(books[name]["rules"], books[name].get("links", ()))
        if a.do == "draft":
            return draft(rows(a.file), book, name, a)
        text, skip = a.what, None
        for other, b in books.items():
            for r in b["rules"]:
                if r["id"].lower() == a.what.strip().lower():
                    text, skip = full(r), r["id"] if other == name else None
                    print(f"{other} {r['id']}: {short(r)}\n", file=sys.stderr)
        found = book.find(text, a.count, skip=skip)
    except (OSError, BadBook) as e:
        print(e, file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps([{"id": m.rule["id"], "title": short(m.rule), "score": round(m.score, 3), "shared": spelled(m.shared, text), "linked_to": m.via} for m in found], indent=1))
        return 0
    if not found:
        print(f"No rule in {name} shares a telling word with this.")
    for n, m in enumerate(found, 1):
        print(f"{n:>2}. {m.rule['id']:<9} {short(m.rule)}\n    {why(m, text)}")
    return 0


def draft(own, book, name, a):
    out = sys.stdout if a.out == "-" else open(a.out, "w", newline="", encoding="utf-8")
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["your_rule", "place", "rule", "title", "why", "checked_by_a_person"])
    for r in own:
        for n, m in enumerate(book.find(full(r), a.count), 1):
            w.writerow([r["id"], n, m.rule["id"], short(m.rule), why(m, full(r)), ""])
    if out is not sys.stdout:
        out.close()
        print(f"Draft for {len(own)} rules against {name}: {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
