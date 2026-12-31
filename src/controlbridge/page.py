"""The demo: two made-up rulebooks with a bridge between them, and the recorded score on NIST's real ones."""
import argparse
import json
from html import escape
from importlib.resources import files
from pathlib import Path

from .cli import full, short, why
from .rank import Book

SHOW = 3
CSS = """
:root{--ink:#12302c;--dim:#54706a;--fog:#e6eeea;--land:#fff;--red:#c23b22;--rule:#bccdc6}
*{box-sizing:border-box}body{margin:0;background:var(--fog);color:var(--ink);font:16px/1.45 "Avenir Next",Avenir,"Segoe UI",Ubuntu,sans-serif}main{max-width:1060px;margin:auto;padding:44px 20px 70px}
h1{font:700 58px/1 "Avenir Next Condensed","Ubuntu Condensed","Arial Narrow",sans-serif;margin:0;color:var(--red)}h2{font:700 30px/1.15 "Avenir Next Condensed","Ubuntu Condensed","Arial Narrow",sans-serif;margin:54px 0 8px}
.lead{font-size:21px;max-width:660px;margin:12px 0 26px}p{max-width:700px;margin:8px 0}.dim{color:var(--dim);font-size:15px}
.span{position:relative;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);column-gap:22%;margin-top:18px}.span svg{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
.span h3{margin:0 0 8px;font-size:17px}.bank{display:flex;flex-direction:column;gap:9px}.own{justify-content:space-around}
.own button{font:inherit;text-align:left;color:inherit;background:var(--land);border:2px solid var(--rule);border-radius:0;padding:10px 12px;cursor:pointer}.own button[aria-pressed=true]{border-color:var(--red)}.own button:focus-visible{outline:3px solid var(--ink)}
.there div{background:var(--land);padding:7px 12px;border-left:5px solid var(--rule);min-height:40px}.there div.on{border-left-color:var(--red);font-weight:600}.there small{display:block;font-weight:400;color:var(--dim);font-size:14px}.n{color:var(--dim);font-weight:400;margin-right:6px}
.key{display:flex;flex-wrap:wrap;gap:6px 26px;margin-top:14px;font-size:15px}.key i{display:inline-block;width:38px;border-top:4px solid var(--red);vertical-align:middle;margin-right:8px}.key i.d{border-top-style:dashed;border-top-width:3px}
table{border-collapse:collapse;width:100%;max-width:820px;margin:12px 0}td,th{padding:9px 14px 9px 0;text-align:right;border-bottom:1px solid var(--rule);vertical-align:bottom}td:first-child,th:first-child{text-align:left}.me{font-weight:700;color:var(--red)}
@media(max-width:620px){h1{font-size:46px}.span{column-gap:15%;font-size:14px}.own button,.there div{padding:7px 8px}.there small{font-size:12px}table{font-size:14px}td,th{padding-right:8px}}
"""
JS = """
const S=document.querySelector('.span'),V=S.querySelector('svg'),B=[...S.querySelectorAll('button')];let now=B[B.length-1];
function draw(b){now=b;B.forEach(x=>x.setAttribute('aria-pressed',x===b));const o=S.getBoundingClientRect(),f=b.getBoundingClientRect();let h='';
S.querySelectorAll('.there div').forEach(d=>{d.className='';d.querySelector('small').textContent=''});
JSON.parse(b.dataset.to).forEach((t,k)=>{const d=document.getElementById(t.id);d.className='on';d.querySelector('small').textContent=(k+1)+'. '+t.why;});
JSON.parse(b.dataset.to).forEach((t,k)=>{const r=document.getElementById(t.id).getBoundingClientRect(),g=b.getBoundingClientRect(),x=g.right-o.left,y=g.top+g.height/2-o.top,X=r.left-o.left,Y=r.top+r.height/2-o.top,m=(x+X)/2;
h+=`<path d="M${x} ${y}C${m} ${y} ${m} ${Y} ${X} ${Y}" fill="none" stroke="#c23b22" stroke-width="${6-2*k}" ${t.words?'':'stroke-dasharray="7 6"'}/>`});V.innerHTML=h}
B.forEach(b=>b.onclick=()=>draw(b));addEventListener('resize',()=>draw(now));draw(now);
"""
WAYS = {"controlbridge": "controlbridge", "words": "The same word search, without links", "tfidf": "Plain word similarity (TF-IDF)", "popular": "Always the most linked rules"}
TESTS = {"CSF 1.1": "Cybersecurity Framework 1.1", "PF 1.0": "Privacy Framework 1.0"}


def build(d, found, r):
    own = "".join(f'<button aria-pressed="false" data-to="{escape(json.dumps([{"id": m.rule["id"], "why": why(m, full(s)), "words": bool(m.shared)} for m in ms]))}"><span class="n">{escape(s["id"])}</span>{escape(s["text"])}</button>' for s, ms in found)
    there = "".join(f'<div id="{escape(x["id"])}"><span class="n">{escape(x["id"])}</span>{escape(x["title"])}<small></small></div>' for x in d["books"][d["book"]]["rules"])
    rows = "".join(f'<tr class="{"me" if w == "controlbridge" else ""}"><td>{t}</td>' + "".join(f'<td>{r[f]["found"][w][k]}%</td>' for f in TESTS for k in ("first", "top10")) + "</tr>" for w, t in WAYS.items())
    lines = " and ".join(f'{r[f]["lines"]} lines of the {t}' for f, t in TESTS.items())
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>controlbridge</title><style>{CSS}</style></head><body><main>
<h1>controlbridge</h1><p class="lead">Companies must follow several security rulebooks that overlap. For a rule in one of them, this lists the rules in another that ask for related things.</p>
<p class="dim">Both rulebooks here are made up. Choose a rule on the left.</p>
<div class="span"><svg aria-hidden="true"></svg><div class="bank own"><h3>{escape(d["own"])}</h3>{own}</div><div class="bank there"><h3>{escape(d["book"])}</h3>{there}</div></div>
<div class="key"><span><i></i>shares words, thicker is a better match</span><span><i class="d"></i>shares no words, found through a link inside the right rulebook</span></div>
<h2>On NIST's real rulebooks</h2>
<p>NIST, the US standards institute, publishes which rules of SP 800-53 belong to each line of two other frameworks. controlbridge read {lines} that were set aside, and ranked all 300 base rules for each.</p>
<table><tr><th></th><th colspan="2">Cybersecurity Framework 1.1</th><th colspan="2">Privacy Framework 1.0</th></tr><tr><th>Way</th><th>First one is on NIST's list</th><th>NIST's rules in the first ten</th><th>First one is on NIST's list</th><th>NIST's rules in the first ten</th></tr>{rows}</table>
<p>About half of the rules on NIST's list are not in the first ten. This is a start for a draft, not a finished mapping, and a person must check it.</p>
<p class="dim">This is a score for finding SP 800-53 rules only. Framework 1.1 is an older version. SP 800-171 and Framework 2.0 were not scored. No language model is used, and this is not legal or compliance advice.</p>
</main><script>{JS}</script></body></html>"""


def demo(argv=()):
    ap = argparse.ArgumentParser(prog="controlbridge demo")
    ap.add_argument("--out", default="demo/index.html")
    a = ap.parse_args(argv)
    data = files("controlbridge").joinpath("data")
    d, r = (json.loads(data.joinpath(f).read_text()) for f in ("made-up.json", "result.json"))
    b = d["books"][d["book"]]
    book = Book(b["rules"], b["links"])
    found = [(s, book.find(full(s), SHOW)) for s in d["books"][d["own"]]["rules"]]
    print(f"Two made-up rulebooks: {d['own']} and {d['book']}\n")
    for s, ms in found:
        print(f"{s['id']}  {s['text']}")
        for m in ms:
            print(f"    {m.rule['id']:<5} {short(m.rule):<30} {why(m, full(s))}")
    print("\nRecorded on NIST's own mapping to SP 800-53, listed rules in the first ten:")
    for w, t in WAYS.items():
        print(f"  {t:<38}" + "   ".join(f"{f} {r[f]['found'][w]['top10']}%" for f in TESTS))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(d, found, r))
    print(f"\nPage: {out}")
    return 0
