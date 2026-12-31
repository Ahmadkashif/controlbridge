"""Rank the rules of one rulebook for a given text: word search first, then the rulebook's own cross-links."""
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

K, B = 1.2, 0.6                                                          # word repetition, length correction
WEIGHT = {"title": 4.0, "text": 1.0, "guidance": 0.5, "parts": 1.0}      # what a word counts in each field
LINK, FROM = 0.5, 8                                                      # weight of the cross-links, and how many first matches they start from
STOP = frozenset("""a an and any are as at be been being but by can for from has have if in into is it its may not of on or other such that the their
them these this those to was were when where which while who will with within without also include includes including etc use used using
organization organizations organizational""".split())
ENDS = ("izations", "ization", "ations", "ation", "ements", "ement", "ings", "ing", "ies", "ed", "es", "s", "e", "y")


def stem(w):
    for s in ENDS:
        if w.endswith(s) and len(w) - len(s) >= 4:
            return w[:-len(s)]
    return w


def words(text):
    return [stem(w) for w in re.findall(r"[a-z][a-z]+", text.lower()) if w not in STOP]


@dataclass
class Match:
    rule: dict
    score: float
    shared: list = field(default_factory=list)      # stems that both texts hold, most telling first
    via: list = field(default_factory=list)         # better word matches that link to this rule


class Book:
    def __init__(self, rules, links=()):
        self.rules = list(rules)
        self.at = {r["id"]: n for n, r in enumerate(self.rules)}
        self.docs = []
        for r in self.rules:
            c = Counter()
            for f, k in WEIGHT.items():
                v = r.get(f) or ""
                for w in words(" ".join(v) if isinstance(v, list) else v):
                    c[w] += k
            self.docs.append(c)
        self.size = [sum(d.values()) for d in self.docs]
        self.mean = sum(self.size) / max(len(self.size), 1) or 1
        n, df = len(self.docs), Counter(w for d in self.docs for w in d)
        self.worth = {w: math.log(1 + (n - c + 0.5) / (c + 0.5)) for w, c in df.items()}
        self.near = defaultdict(set)                # a link counts in both directions
        for a, b in links:
            if a in self.at and b in self.at and a != b:
                self.near[self.at[a]].add(self.at[b])
                self.near[self.at[b]].add(self.at[a])

    def by_words(self, text):
        q = Counter(words(text))
        return [sum(v * self.worth[w] * d[w] * (K + 1) / (d[w] + K * (1 - B + B * size / self.mean)) for w, v in q.items() if w in d) for d, size in zip(self.docs, self.size)]

    def find(self, text, count=10, link=LINK, skip=None):
        """The best matches. A rule given as `skip` is left out, together with its links."""
        out = self.at.get(skip)
        base = self.by_words(text)
        if out is not None:
            base[out] = 0.0
        top = max(base, default=0.0)
        if not top:
            return []
        base = [s / top for s in base]
        first = [n for n in sorted(range(len(base)), key=lambda n: -base[n])[:FROM] if base[n] > 0]
        spread, via = Counter(), defaultdict(list)
        for n in first:
            for m in sorted(self.near[n]):
                if m != out:
                    spread[m] += base[n]
                    via[m].append(n)
        most = max(spread.values(), default=1.0)
        total = [s + link * spread[n] / most for n, s in enumerate(base)]
        order = [n for n in sorted(range(len(total)), key=lambda n: -total[n]) if total[n] > 0 and n != out][:count]
        q = set(words(text))
        return [Match(self.rules[n], total[n], sorted(q & self.docs[n].keys(), key=lambda w: (-self.worth[w], w)), [self.rules[v]["id"] for v in via[n]] if link else []) for n in order]
