"""Sort every wide receiver into a role: slot, deep or outside.

data/receiver_roles_2026.csv    one row per WR for each game he played on offense

Slot:    the NFL tagged him as a slot receiver in at least a quarter of his games.
Deep:    not slot, and his targets average 13 or more yards downfield.
Outside: everyone else.

Each row uses only the games up to that week, so a test of an old week never
sees the future. A player's newest row is his current role.

Run it with: python scripts/receiver_roles.py (after scripts/stats.py)
For an earlier season: python scripts/receiver_roles.py 2025
"""

from collections import Counter, defaultdict

from rosters import DATA, save_season
from skip_games import read_saved
from sleeper import chosen_season
from stats import nflverse, number, regular_season, tidy

LINED_UP = {"SLOT_WR": "slot", "WR": "outside"}  # the NFL's weekly tag, in our words
# The NFL only tags a team's most regular slot receiver, so a quarter of his
# games is already a lot. See the build guide (L2) for how this was checked.
SLOT_SHARE = 0.25
DEEP_YARDS = 13
DEEP_TARGETS = 10  # with fewer targets, one long throw decides the average
COLUMNS = [
    "season", "week", "game_id", "player_id", "gsis_id", "name", "nfl_team", "lined_up",
    "games_tagged", "slot_games", "targets", "target_depth", "role",
]


def find_role(tagged, slot, targets, depth):
    if not tagged:
        return ""  # the NFL hasn't tagged him, so we don't know
    if slot / tagged >= SLOT_SHARE:
        return "slot"
    return "deep" if targets >= DEEP_TARGETS and depth >= DEEP_YARDS else "outside"


def build(games, tags):
    rows, so_far = [], defaultdict(lambda: defaultdict(float))
    for game in sorted(games, key=lambda g: int(g["week"])):
        if game["position"] != "WR" or number(game["offense_snaps"]) == 0 and number(game["targets"]) == 0:
            continue
        lined_up = LINED_UP.get(tags.get((int(game["week"]), game["gsis_id"])), "")
        total = so_far[game["gsis_id"]]
        total["tagged"] += lined_up != ""
        total["slot"] += lined_up == "slot"
        total["targets"] += number(game["targets"])
        total["air_yards"] += number(game["receiving_air_yards"])
        depth = total["air_yards"] / total["targets"] if total["targets"] else 0
        rows.append({
            **{c: game[c] for c in ("season", "week", "game_id", "player_id", "gsis_id", "name", "nfl_team")},
            "lined_up": lined_up,
            "games_tagged": tidy(total["tagged"]),
            "slot_games": tidy(total["slot"]),
            "targets": tidy(total["targets"]),
            "target_depth": f"{depth:.1f}" if total["targets"] else "",
            "role": find_role(total["tagged"], total["slot"], total["targets"], depth),
        })
    return rows


def main():
    season = chosen_season()
    rosters = regular_season(nflverse(f"weekly_rosters/roster_weekly_{season}.csv"), "game_type")
    tags = {(int(r["week"]), r["gsis_id"]): r["ngs_position"] for r in rosters if r["gsis_id"]}
    rows = build(read_saved(f"player_games_{season}.csv"), tags)
    save_season(DATA / f"receiver_roles_{season}.csv", COLUMNS, rows)

    newest = {row["gsis_id"]: row for row in rows}
    print(f"Saved {len(rows)} receiver games for {len(newest)} receivers.")
    print(f"Current roles: {dict(Counter(row['role'] or 'unknown' for row in newest.values()))}")
    untagged = Counter(int(row["week"]) for row in rows if not row["lined_up"])
    print(f"Games with no slot or outside tag, by week: {dict(untagged)}")


if __name__ == "__main__":
    main()
