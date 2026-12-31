"""Split NIST's official mapping into a design part and a part set aside.

Design: 8 of the 23 categories of the Cybersecurity Framework 1.1.
Set aside for the one final score: its other categories, and the whole Privacy Framework 1.0.
"""
import random
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from xlsx import sheets

ROOT = Path(__file__).parent.parent
DATA = ROOT / "data"


def mapping():
    """[(framework, category, id, text, controls)] from NIST's spreadsheet."""
    S = sheets(DATA / "csf-pf-map.xlsx")
    out = []
    for name, sub, ans, cat in (("CSF 1.1", "C", "D", "B"), ("PF 1.0", "D", "E", "C")):
        last = ""
        for row in next(v for k, v in S.items() if k.startswith(name.split()[0])):
            last = row.get(cat, last)
            m = re.match(r"([A-Z]{2}\.[A-Z]{2}(?:-P)?-?P?\d+):\s*(.+)", row.get(sub, "").strip(), re.S)
            if m:
                out.append((name, re.match(r".*?\(([A-Z.\-]+)\)", last, re.S)[1], m[1], " ".join(m[2].split()), sorted(set(re.findall(r"\b[A-Z]{2}-\d+\b", row.get(ans, ""))))))
    return out


def split():
    M = mapping()
    cats = sorted({c for f, c, *_ in M if f == "CSF 1.1"})
    design = set(random.Random(89).sample(cats, 8))
    bag = lambda t: set(re.findall(r"[a-z]+", t.lower()))
    csf = [bag(t) for f, _, _, t, _ in M if f == "CSF 1.1"]
    # Some Privacy Framework lines are copied from the Cybersecurity Framework. Those are left out.
    copied = lambda t: any(len(bag(t) & b) >= 0.7 * len(bag(t) | b) for b in csf)
    d = [m for m in M if m[1] in design and m[4]]
    a = [m for m in M if m[1] not in design and m[4] and not (m[0] == "PF 1.0" and copied(m[3]))]
    return d, a


if __name__ == "__main__":
    M, (d, a) = mapping(), split()
    print(Counter(m[0] for m in M), "in the mapping;", len(d), "for design;", Counter(m[0] for m in a), "set aside")
