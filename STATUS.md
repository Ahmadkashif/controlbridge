# Status

**State:** done.

**Tests:** `uv run pytest` from a clean copy: `12 passed in 0.10s`.

**Demo:** `uv run controlbridge demo`, offline, under a second, writes `demo/index.html`.

| Criterion | Evidence |
|---|---|
| 1. Reads the rulebooks | `test_reads_a_catalog`, `test_fetch_asks_once_for_each_book`, and one real download (300, 97 and 106 rules) |
| 2. Ranks with reasons | `test_made_up_rules`, `test_a_rule_without_shared_words_is_found_through_a_link`, `test_a_rule_is_not_its_own_match`, `test_nothing_in_common`, `test_word_forms` |
| 3. Command line | `test_find`, `test_draft`, `test_clear_errors` |
| 4. Offline demo | `test_demo`, page viewed at 1100 and 500 pixels wide |
| 5. One score on lines set aside | `src/controlbridge/data/result.json`, `study/frozen.sha256`, `test_readme_numbers_match_the_record` |

Hard case: `test_a_rule_without_shared_words_is_found_through_a_link`.

**Known gaps**

- About half of the rules on NIST's list are not in the first ten.
- The lead over the same word search without links is small, and in the first ten on CSF 1.1 it may be nothing.
- Only matches in SP 800-53 were scored. SP 800-171 and CSF 2.0 get a word search only.
