"""Print the league's regular-season standings from Sleeper.

Sleeper's API is free, read-only and needs no password.
Run it with: python scripts/standings.py
"""

import json
import urllib.request

# A new season gets a new league ID, so update this each year.
LEAGUE_ID = "1389360805828386816"  # 2026 season
SLEEPER = "https://api.sleeper.app/v1"


def fetch(path):
    """Ask Sleeper for one page of data."""
    with urllib.request.urlopen(f"{SLEEPER}/{path}", timeout=30) as response:
        data = json.load(response)
    if not data:
        raise SystemExit(f"Sleeper returned nothing for {path}. Check LEAGUE_ID.")
    return data


def points(settings, name):
    """Sleeper splits 1699.96 into 1699 and 96. Put it back together."""
    return settings.get(name, 0) + settings.get(f"{name}_decimal", 0) / 100


def build_standings(users, rosters):
    """Match each roster to its manager, then sort by wins and points scored."""
    managers = {user["user_id"]: user for user in users}
    rows = []
    for roster in rosters:
        manager = managers.get(roster["owner_id"], {})
        username = manager.get("display_name", "(no manager)")
        team = (manager.get("metadata") or {}).get("team_name") or username
        settings = roster["settings"]
        rows.append(
            {
                # Collapse stray spaces, and escape "|" because it splits table columns.
                "team": " ".join(team.split()).replace("|", "\\|"),
                "manager": username,
                "wins": settings.get("wins", 0),
                "losses": settings.get("losses", 0),
                "ties": settings.get("ties", 0),
                "points_for": points(settings, "fpts"),
                "points_against": points(settings, "fpts_against"),
            }
        )
    # A tie counts as half a win. Points scored breaks equal records.
    rows.sort(key=lambda r: (r["wins"] + r["ties"] / 2, r["points_for"]), reverse=True)
    return rows


def main():
    league = fetch(f"league/{LEAGUE_ID}")
    users = fetch(f"league/{LEAGUE_ID}/users")
    rosters = fetch(f"league/{LEAGUE_ID}/rosters")

    print(f"## {league['name'].strip()}: {league['season']} regular season\n")
    print("| # | Team | Manager | Record | Points for | Points against |")
    print("|--:|---|---|---|--:|--:|")
    for place, row in enumerate(build_standings(users, rosters), start=1):
        record = f"{row['wins']}-{row['losses']}"
        if row["ties"]:
            record += f"-{row['ties']}"
        print(
            f"| {place} | {row['team']} | {row['manager']} | {record} "
            f"| {row['points_for']:.2f} | {row['points_against']:.2f} |"
        )


if __name__ == "__main__":
    main()
