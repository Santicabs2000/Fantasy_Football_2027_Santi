"""Save the season's week-by-week rosters and every add, drop and trade.

data/weekly_history/rosters_2026.csv  each team's players and points, by week
data/weekly_history/moves_2026.csv    one row per player who changed hands

Each season has its own files. A run only touches the season LEAGUE_ID points
to, and rebuilds that season from Week 1, since Sleeper keeps past weeks.

Run it with: python scripts/history.py (after scripts/rosters.py)
"""

import csv
from datetime import datetime
from zoneinfo import ZoneInfo

from rosters import DATA, PLAYERS_FILE, save_season
from sleeper import LEAGUE_ID, fetch, team_and_manager

FOLDER = DATA / "weekly_history"
LAST_WEEK = 18
ROSTER_COLUMNS = [
    "season", "week", "roster_id", "team", "manager", "slot",
    "player_id", "name", "position", "points",
]
MOVE_COLUMNS = [
    "season", "week", "processed_central", "type", "transaction_id",
    "player_id", "name", "position",
    "from_roster_id", "from_manager", "to_roster_id", "to_manager",
]


def load_names():
    with PLAYERS_FILE.open(newline="", encoding="utf-8") as file:
        return {row["player_id"]: row for row in csv.DictReader(file)}


def describe(player_id, names):
    player = names.get(player_id, {})
    return {
        "player_id": player_id,
        "name": player.get("name", "(name not found)"),
        "position": player.get("position", ""),
    }


def weekly_rosters(season, weeks, starter_slots, teams, names):
    rows = []
    for week in weeks:
        for entry in sorted(fetch(f"league/{LEAGUE_ID}/matchups/{week}"), key=lambda e: e["roster_id"]):
            starters = [
                (player_id, slot)
                for player_id, slot in zip(entry["starters"], starter_slots)
                if player_id != "0"  # an empty lineup spot
            ]
            started = {player_id for player_id, _ in starters}
            # Sleeper doesn't say who was on IR in past weeks.
            others = [(p, "BENCH_OR_IR") for p in entry["players"] if p not in started]
            team, manager = teams[entry["roster_id"]]
            for player_id, slot in starters + others:
                rows.append(
                    {
                        "season": season,
                        "week": week,
                        "roster_id": entry["roster_id"],
                        "team": team,
                        "manager": manager,
                        "slot": slot,
                        **describe(player_id, names),
                        "points": entry["players_points"].get(player_id, 0),
                    }
                )
    return rows


def moves(season, teams, names):
    """One row per player moved. A blank "from" or "to" means free agency."""
    rows, picks_traded = [], 0
    for week in range(1, LAST_WEEK + 1):
        # A week without moves is normal, so an empty answer is allowed.
        for move in fetch(f"league/{LEAGUE_ID}/transactions/{week}", allow_empty=True):
            if move["status"] != "complete":
                continue  # skips waiver claims that lost
            picks_traded += len(move.get("draft_picks") or [])
            adds, drops = move["adds"] or {}, move["drops"] or {}
            when = datetime.fromtimestamp(move["status_updated"] / 1000, ZoneInfo("America/Chicago"))
            for player_id in sorted(adds.keys() | drops.keys()):
                giver, taker = drops.get(player_id), adds.get(player_id)
                rows.append(
                    {
                        "season": season,
                        "week": week,
                        "processed_central": when.strftime("%Y-%m-%d %H:%M:%S"),
                        "type": move["type"],
                        "transaction_id": move["transaction_id"],
                        **describe(player_id, names),
                        "from_roster_id": giver or "",
                        "from_manager": teams[giver][1] if giver else "",
                        "to_roster_id": taker or "",
                        "to_manager": teams[taker][1] if taker else "",
                    }
                )
    rows.sort(key=lambda r: (r["processed_central"], r["transaction_id"], r["player_id"]))
    if picks_traded:
        print(f"Note: {picks_traded} traded draft picks are not in the moves file.")
    return rows


def main():
    league = fetch(f"league/{LEAGUE_ID}")
    season = league["season"]
    managers = {user["user_id"]: user for user in fetch(f"league/{LEAGUE_ID}/users")}
    teams = {
        roster["roster_id"]: team_and_manager(roster, managers)
        for roster in fetch(f"league/{LEAGUE_ID}/rosters")
    }
    starter_slots = [slot for slot in league["roster_positions"] if slot != "BN"]
    names = load_names()

    # Only finished weeks, since lineups can still change in the current one.
    finished = range(1, (league["settings"].get("last_scored_leg") or 0) + 1)
    roster_rows = weekly_rosters(season, finished, starter_slots, teams, names)
    move_rows = moves(season, teams, names)
    save_season(FOLDER / f"rosters_{season}.csv", ROSTER_COLUMNS, roster_rows)
    save_season(FOLDER / f"moves_{season}.csv", MOVE_COLUMNS, move_rows)

    print(f"Saved weekly rosters for {len(finished)} finished weeks ({len(roster_rows)} rows).")
    kinds = {}
    for row in move_rows:
        kinds.setdefault(row["type"], set()).add(row["transaction_id"])
    print("Saved moves: " + ", ".join(f"{len(ids)} {kind}" for kind, ids in sorted(kinds.items())))
    unknown = {r["player_id"] for r in roster_rows + move_rows if r["name"] == "(name not found)"}
    if unknown:
        print(f"Names not found for player IDs: {sorted(unknown)}")


if __name__ == "__main__":
    main()
