# controlbridge: what it must do

**User:** someone in a security or compliance team who has to match the rules of one rulebook with those of another.

1. It reads three NIST rulebooks from NIST's own files after a one-time download, without withdrawn rules, and also rulebooks of the user's own.
2. For a rule or a text it ranks the rules of another book by shared words and by the links inside that book, and shows both as reasons. A rule is never its own match.
3. The command line finds matches for one rule and writes a draft for a CSV of rules, with an empty column for the person who checks it. Errors say what to do.
4. `controlbridge demo` runs offline in under a minute on two made-up rulebooks and writes one page with no outside parts.
5. It is scored once on lines of NIST's own mapping that were set aside, next to simple ways, and the README shows the numbers. No rule text from NIST is in the repository.

**Out of scope:** deciding that two rules are the same, saying whether a company follows a rule, legal advice.
