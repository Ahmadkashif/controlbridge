# Data sources and licences

## NIST rulebooks (SP 800-53 rev 5, SP 800-171 rev 3, Cybersecurity Framework 2.0)

- Source: https://github.com/usnistgov/oscal-content
- Licence, quoted from its LICENSE.md: "this project is in the public domain within the United States. Additionally, we waive copyright and related rights in the work worldwide through the CC0 1.0 Universal public domain dedication".
- Fetched: 2026-12-31, one plain download of each file.
- In this repository: **no**. `controlbridge fetch` downloads them to your machine.

## NIST mapping of the Cybersecurity Framework 1.1 and the Privacy Framework 1.0 to SP 800-53 rev 5

- Source: https://csrc.nist.gov/files/pubs/sp/800/53/r5/upd1/final/docs/csf-pf-to-sp800-53r5-mappings.xlsx
- Licence: the spreadsheet was published by NIST, a US government agency. No separate licence statement was found for it.
- Fetched: 2026-12-31, one download with curl.
- In this repository: **no**, only total scores in `src/controlbridge/data/result.json`.

## Made-up rulebooks

`src/controlbridge/data/made-up.json` was written for the demo and the tests. No real company or standard uses them.
