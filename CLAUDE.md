# Notes for Claude

Santi is new to coding. Explain things in plain English.

## Keep the documents current

Six documents describe this project, and they must match the code on `main`:

- `docs/data-guide.md`: every source, table, refresh time, row and column.
- `docs/build-guide.md`: how it was built, and every assumption and why.
- `docs/rb-formula.md`: how running backs are ranked, and every assumption and why.
- `docs/wr-formula.md`: how receivers are ranked, how players of both positions get flagged for a manual review, and every assumption and why.
- `docs/qb-formula.md`: how quarterbacks are ranked, and every assumption and why.
- `docs/te-formula.md`: how tight ends are ranked, and every assumption and why.

Any pull request that adds or changes a source, table, column, script, workflow, schedule, cutoff or rule updates the first two in that same pull request. One that changes how running backs are ranked updates the third, and one that changes how receivers are ranked or how reviews are flagged updates the fourth. One that changes how quarterbacks are ranked updates the fifth, and one that changes how tight ends are ranked updates the sixth. `scripts/te_ranking.py` runs on the code in `scripts/wr_ranking.py`, so check both pages when that code changes. The same steps apply to all six:

1. Describe the current rule only. Move a replaced one to "Changed or dropped".
2. Give each new assumption the next free code in its section. Never reuse or renumber codes.
3. Mark whose call it was honestly: Santi, Agreed or Default. A choice he wasn't asked about is a Default.
4. Add the pull request to "How it was built", and clear any open question it settles.
5. Commit the new or changed CSV files too, then run `python3 scripts/check_docs.py`.

A change to a formula, rule or source also updates the app's "How it works" page, whose wording is typed in `app/template.html` (`HOW`, `ALLRULES` and `SRC`).

The check only compares names. It can't tell whether an explanation or a cutoff is out of date, so read the affected section.

## This repository is public

Never add private project notes, trade plans, comments about leaguemates, or data whose terms forbid sharing. There are two exceptions. Santi was told the terms are a gray area and chose to keep both here:

- The FantasyPros expert ranks (E1 in the build guide). Always credit FantasyPros and DynastyProcess beside them.
- The Pro Football Reference stats, in columns starting `pfr_` (V11). Always credit Pro Football Reference and nflverse beside them.
