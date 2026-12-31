# controlbridge

Companies must follow several security rulebooks that overlap, and matching the rules by hand is slow. For a rule in one book, controlbridge lists the rules in another that ask for related things, as a draft for a person to check.

![A rule of one made-up rulebook, with lines to related rules in another](demo/screenshot.png)

## Quick start

```sh
uv run controlbridge demo                                   # offline, two made-up rulebooks, writes demo/index.html
uv run controlbridge fetch                                  # once: downloads three NIST rulebooks to your machine (about 12 MB)
uv run controlbridge find "Back up customer files every night" --in "SP 800-53"
uv run controlbridge find PR.DS-02 --in "SP 800-53"
uv run controlbridge draft my-rules.csv --in "SP 800-53" --out draft.csv
```

The real rulebooks are not in this repository, so `fetch` must run once before `find` and `draft`. It gets SP 800-53 rev 5, SP 800-171 rev 3 and the Cybersecurity Framework 2.0. `my-rules.csv` needs the columns `id` and `text`. To use other rulebooks, give a JSON file with `--books`. `src/controlbridge/data/made-up.json` shows the form, under `books`.

## How it works

1. **Shared words.** A word search (BM25) ranks the rules of the other book. A word in a title counts most, then the rule itself, then its guidance.
2. **Links inside the book.** SP 800-53 says which of its own rules are related to each other. The eight best word matches pass on part of their score to the rules they are linked to. This finds rules that use other words for the same matter.
3. **Reasons.** Each match shows the shared words and the links that led to it.

No language model and no other packages.

## Measured results

NIST publishes a [mapping of its Cybersecurity Framework 1.1 and Privacy Framework 1.0 to SP 800-53 rev 5](https://csrc.nist.gov/files/pubs/sp/800/53/r5/upd1/final/docs/csf-pf-to-sp800-53r5-mappings.xlsx) (read on 2026-12-31). For each line of those two frameworks it lists the SP 800-53 rules that belong to it. Lines from 8 of the 23 categories of the Cybersecurity Framework 1.1 (34 lines) were used for design. The other 72 lines, and 64 lines of the Privacy Framework 1.0, were set aside. Privacy lines that nearly copy a line of the other framework were left out. The code was frozen (`study/frozen.sha256`) and they were scored once. All 300 base rules of SP 800-53 were ranked for each line.

"First" means that the first match is on NIST's list. "First five" and "first ten" give the part of NIST's list found there, averaged over the lines.

| Way | CSF 1.1, first | CSF 1.1, first five | CSF 1.1, first ten | PF 1.0, first | PF 1.0, first five | PF 1.0, first ten |
|---|---|---|---|---|---|---|
| controlbridge | 56.9% | 40.1% | 51.0% | 50.0% | 35.9% | 45.9% |
| The same word search, without links | 50.0% | 35.8% | 47.8% | 45.3% | 28.4% | 37.6% |
| Plain word similarity (TF-IDF) | 37.5% | 32.9% | 46.9% | 45.3% | 27.0% | 38.2% |
| Always the most linked rules | 1.4% | 7.2% | 11.0% | 9.4% | 4.7% | 6.5% |

- The links help, but not by much. In the first five the lead over the same search without links is 4.3 points on CSF 1.1 (95% range 1.8 to 7.0) and 7.5 points on PF 1.0 (4.0 to 12.9).
- In the first ten the lead on CSF 1.1 is 3.2 points and may be nothing (-0.1 to 6.8). On PF 1.0 it is 8.3 points (2.9 to 13.4).
- **About half of the rules on NIST's list are not in the first ten.** This is a start for a draft, not a finished mapping.
- NIST's list is not complete either. Its notes say that more rules that fit can be found through each rule's related links. So some matches counted as wrong here may be useful. In a few cases NIST names an enhancement, and its base rule was counted.

**What this score is not.** It is only about finding SP 800-53 rules. The Cybersecurity Framework 1.1 is an older version; 2.0 has replaced it. Finding rules in SP 800-171 or in CSF 2.0 was not scored, and those two have no links in their files, so there it is a word search only.

## Limits

- A person must check every match. A missing match doesn't mean that no rule applies.
- Rules that use other words for the same thing are found only through links.
- "Related" is not "the same". One rule can ask for more than the other.
- NIST made the links and also the mapping, so the links may fit this test better than they would fit someone else's mapping.
- Only base rules are ranked. The titles of their enhancements count as words, but enhancements are not listed as matches.
- English only. Not legal or compliance advice.

## Data

The NIST rulebooks are downloaded, not shipped. See [DATA_LICENSES.md](DATA_LICENSES.md). This project has no connection with NIST.

## Repeat the study

Run `controlbridge fetch`, save [NIST's mapping](https://csrc.nist.gov/files/pubs/sp/800/53/r5/upd1/final/docs/csf-pf-to-sp800-53r5-mappings.xlsx) as `data/csf-pf-map.xlsx`, then:

```sh
python3 scripts/study.py design    # the 34 design lines
python3 scripts/study.py           # the lines set aside
```

MIT licence for the code.
