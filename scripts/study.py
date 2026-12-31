"""Compare ways of finding the SP 800-53 rules that NIST maps a line of another framework to.

"design" uses the design lines. Without it, this is the one final score, and it is written to the package.
"""
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from controlbridge.books import load
from controlbridge.rank import Book, words
from data import split

SP = load(ROOT / "rulebooks.json")["SP 800-53"]
BOOK = Book(SP["rules"], SP["links"])
IDS = [r["id"] for r in SP["rules"]]


def cosine():
    """TF-IDF over the whole rule, every field equal."""
    docs = [Counter(words(" ".join([r["title"], r["text"], r["guidance"], *r["parts"]]))) for r in SP["rules"]]
    df = Counter(w for d in docs for w in d)
    idf = {w: math.log(len(docs) / c) + 1 for w, c in df.items()}
    vec = [{w: (1 + math.log(v)) * idf[w] for w, v in d.items()} for d in docs]
    size = [math.sqrt(sum(x * x for x in v.values())) for v in vec]

    def order(text):
        q = {w: (1 + math.log(v)) * idf.get(w, 0) for w, v in Counter(words(text)).items()}
        s = [sum(x * v.get(w, 0) for w, x in q.items()) / n for v, n in zip(vec, size)]
        return [IDS[n] for n in sorted(range(len(s)), key=lambda n: -s[n])]
    return order


POPULAR = [IDS[n] for n in sorted(range(len(IDS)), key=lambda n: -len(BOOK.near[n]))]
WAYS = {"controlbridge": lambda t: [m.rule["id"] for m in BOOK.find(t, 300)], "words": lambda t: [m.rule["id"] for m in BOOK.find(t, 300, link=0)], "tfidf": cosine(), "popular": lambda t: POPULAR}


def tell(M):
    got = {w: [] for w in WAYS}
    for m in M:
        want = set(m[4])
        for w, f in WAYS.items():
            o = f(m[3])
            got[w].append((o[0] in want if o else False, len(want & set(o[:5])) / len(want), len(want & set(o[:10])) / len(want)))
    mean = lambda v: round(100 * sum(v) / len(v), 1)
    out = {"lines": len(M), "rules_listed": sum(len(m[4]) for m in M), "found": {w: {k: mean([g[n] for g in v]) for n, k in enumerate(("first", "top5", "top10"))} for w, v in got.items()}}
    # Lines of one category are alike, so whole categories are drawn again.
    cats = {}
    for n, m in enumerate(M):
        cats.setdefault((m[0], m[1]), []).append(n)
    rnd, lead = random.Random(0), {"first": [], "top5": [], "top10": []}
    for _ in range(2000):
        pick = [n for c in rnd.choices(list(cats.values()), k=len(cats)) for n in c]
        for n, k in enumerate(lead):
            lead[k].append(100 * sum(got["controlbridge"][i][n] - got["words"][i][n] for i in pick) / len(pick))
    out["lead_over_words"] = {k: [round(sorted(v)[n], 1) for n in (50, 1949)] for k, v in lead.items()}
    return out


if __name__ == "__main__":
    design, aside = split()
    if "design" in sys.argv:
        r = {"design": tell(design)}
    else:
        r = {f: tell([m for m in aside if m[0] == f]) for f in ("CSF 1.1", "PF 1.0")}
        (ROOT / "src/controlbridge/data/result.json").write_text(json.dumps(r, indent=1) + "\n")
    print(json.dumps(r, indent=1))
