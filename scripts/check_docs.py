"""Check that the two documents still match the data, scripts and workflows.

docs/data-guide.md   must list every table in data/ with exactly its columns
docs/build-guide.md  must mention every script, workflow and app file

It compares names only. It can't tell whether an explanation is out of date.

Run it with: python scripts/check_docs.py
"""

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def general_name(path):
    """Turn data/player_games_2026.csv into data/player_games_<season>.csv."""
    name = path.relative_to(ROOT).as_posix()
    name = re.sub(r"\d{4}-\d{2}-\d{2}", "<date>", name)
    return re.sub(r"_\d{4}\.csv$", "_<season>.csv", name)


def documented_tables(text):
    """Read each "### " section's files and the columns in its table."""
    tables = {}
    for section in re.split(r"^### ", text, flags=re.MULTILINE)[1:]:
        section = re.split(r"^## ", section, flags=re.MULTILINE)[0]
        files = re.search(r"^\*\*Files:\*\*(.*)$", section, re.MULTILINE)
        columns = re.findall(r"^\| `([^`]+)` \|", section, re.MULTILINE)
        for name in re.findall(r"`([^`]+)`", files.group(1)) if files else []:
            tables[name] = columns
    return tables


def main():
    data_guide = (ROOT / "docs/data-guide.md").read_text(encoding="utf-8")
    build_guide = (ROOT / "docs/build-guide.md").read_text(encoding="utf-8")
    documented = documented_tables(data_guide)
    problems, found = [], set()

    for path in sorted((ROOT / "data").rglob("*.csv")):
        name = general_name(path)
        found.add(name)
        if name not in documented:
            problems.append(f"data-guide.md doesn't describe {name}.")
            continue
        with path.open(newline="", encoding="utf-8") as file:
            columns = next(csv.reader(file))
        for column in columns:
            if column not in documented[name]:
                problems.append(f"data-guide.md is missing the column {column} of {path.name}.")
        for column in documented[name]:
            if column not in columns:
                problems.append(f"data-guide.md lists {column}, which isn't in {path.name}.")
    for name in sorted(documented.keys() - found):
        problems.append(f"data-guide.md describes {name}, which doesn't exist.")

    for path in sorted([*ROOT.glob("scripts/*.py"), *ROOT.glob("app/*.*"), *ROOT.glob(".github/workflows/*.yml")]):
        if f"`{path.name}`" not in build_guide:
            problems.append(f"build-guide.md doesn't mention {path.name}.")

    if problems:
        print("The documents are out of date:")
        for problem in problems:
            print(f"- {problem}")
        raise SystemExit(1)
    print(f"The documents match: {len(found)} kinds of table, and every script, workflow and app file.")


if __name__ == "__main__":
    main()
