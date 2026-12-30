"""Save every team's roster, and the NFL player list, as CSV files.

data/rosters.csv  one row per rostered player, for all 12 teams
data/players.csv  every QB, RB, WR and TE who is on an NFL team or a roster;
                  a player who loses his team stays listed with a blank team
data/roster_history/  a dated copy of rosters.csv for each day the script runs

Run it with: python scripts/rosters.py
"""

import csv
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from sleeper import LEAGUE_ID, fetch, team_and_manager

DATA = Path(__file__).resolve().parent.parent / "data"
PLAYERS_FILE = DATA / "players.csv"
ROSTERS_FILE = DATA / "rosters.csv"
HISTORY = DATA / "roster_history"
POSITIONS = ("QB", "RB", "WR", "TE")

DETAILS = [
    "player_id", "name", "position", "nfl_team",
    "injury_status", "injury_body_part", "as_of",
]
# RotoWire's number links players nflverse hasn't matched to Sleeper yet.
PLAYER_COLUMNS = DETAILS + ["rotowire_id"]
ROSTER_COLUMNS = ["roster_id", "team", "manager", "slot"] + DETAILS


def save(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def save_season(path, columns, rows):
    """Save a file that holds one season, without ever losing a week from it.

    If a source sends back less than we already have, keep the old file and
    stop with an error.
    """
    if path.exists():
        with path.open(newline="", encoding="utf-8") as file:
            old_weeks = {int(row["week"]) for row in csv.DictReader(file)}
        lost = old_weeks - {int(row["week"]) for row in rows}
        if lost:
            raise SystemExit(f"Kept the old {path.name}: the new data is missing weeks {sorted(lost)}.")
    save(path, columns, rows)


def load_players(rostered_ids, today):
    """Return the player list by ID, pulling it from Sleeper only when needed.

    Sleeper asks for at most one pull a day, so today's saved copy is reused.
    The exception is a rostered player who is missing from that copy.
    """
    saved = {}
    if PLAYERS_FILE.exists():
        with PLAYERS_FILE.open(newline="", encoding="utf-8") as file:
            saved = {row["player_id"]: row for row in csv.DictReader(file)}
        # A copy saved before a column was added doesn't count.
        is_from_today = all(
            row["as_of"] == today and row.keys() == set(PLAYER_COLUMNS) for row in saved.values()
        )
        if saved and is_from_today and rostered_ids <= saved.keys():
            print("Player list: reused today's saved copy.")
            return saved

    players = {}
    for player_id, info in fetch("players/nfl").items():
        # Players already in the file stay, so older moves keep their names.
        keep = player_id in rostered_ids or player_id in saved
        # fantasy_positions covers two-way players and fullbacks.
        positions = [p for p in info.get("fantasy_positions") or [] if p in POSITIONS]
        if not keep and not (positions and info.get("team")):
            continue
        name = info.get("full_name") or f"{info.get('first_name')} {info.get('last_name')}"
        players[player_id] = {
            "player_id": player_id,
            "name": name,
            "position": "/".join(positions) or info.get("position") or "",
            "nfl_team": info.get("team") or "",
            "injury_status": info.get("injury_status") or "",
            "injury_body_part": info.get("injury_body_part") or "",
            "as_of": today,
            "rotowire_id": str(info.get("rotowire_id") or ""),
        }
    missing = rostered_ids - players.keys()
    if missing:
        raise SystemExit(f"Sleeper's player list has no entry for: {sorted(missing)}")

    rows = sorted(players.values(), key=lambda row: (row["name"], row["player_id"]))
    save(PLAYERS_FILE, PLAYER_COLUMNS, rows)
    print("Player list: pulled a fresh copy from Sleeper.")
    return players


def lineup(roster, starter_slots):
    """List a roster's players in order: starters, then bench, then IR."""
    # Sleeper lists starters in lineup order and marks an empty spot with "0".
    starters = [
        (player_id, slot)
        for player_id, slot in zip(roster.get("starters") or [], starter_slots)
        if player_id != "0"
    ]
    on_ir = roster.get("reserve") or []
    placed = {player_id for player_id, _ in starters} | set(on_ir)
    bench = [p for p in roster.get("players") or [] if p not in placed]
    return starters + [(p, "BENCH") for p in bench] + [(p, "IR") for p in on_ir]


def main():
    today = datetime.now(ZoneInfo("America/Chicago")).date().isoformat()
    league = fetch(f"league/{LEAGUE_ID}")
    managers = {user["user_id"]: user for user in fetch(f"league/{LEAGUE_ID}/users")}
    rosters = sorted(fetch(f"league/{LEAGUE_ID}/rosters"), key=lambda r: r["roster_id"])

    rostered_ids = {p for roster in rosters for p in roster.get("players") or []}
    players = load_players(rostered_ids, today)
    starter_slots = [slot for slot in league["roster_positions"] if slot != "BN"]

    rows = []
    for roster in rosters:
        team, manager = team_and_manager(roster, managers)
        for player_id, slot in lineup(roster, starter_slots):
            rows.append(
                {
                    "roster_id": roster["roster_id"],
                    "team": team,
                    "manager": manager,
                    "slot": slot,
                    **{column: players[player_id][column] for column in DETAILS},
                }
            )
    save(ROSTERS_FILE, ROSTER_COLUMNS, rows)
    # A second run on the same day replaces that day's copy.
    save(HISTORY / f"{today}.csv", ROSTER_COLUMNS, rows)
    print(f"Saved {len(rows)} rostered players on {len(rosters)} teams.")
    print(f"Player list has {len(players)} players.")


if __name__ == "__main__":
    main()
