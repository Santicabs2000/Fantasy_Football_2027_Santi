"""Print the league's regular-season standings from Sleeper.

Run it with: python scripts/standings.py
"""

from sleeper import LEAGUE_ID, fetch, team_and_manager


def points(settings, name):
    """Sleeper splits 1699.96 into 1699 and 96. Put it back together."""
    return settings.get(name, 0) + settings.get(f"{name}_decimal", 0) / 100


def build_standings(users, rosters):
    """Match each roster to its manager, then sort by wins and points scored."""
    managers = {user["user_id"]: user for user in users}
    rows = []
    for roster in rosters:
        team, username = team_and_manager(roster, managers)
        settings = roster["settings"]
        rows.append(
            {
                # Escape "|" because it splits table columns.
                "team": team.replace("|", "\\|"),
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
