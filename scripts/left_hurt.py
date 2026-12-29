"""List the games that shouldn't count for a player, and why.

data/left_hurt_2026.csv    one row per game a player left hurt or never played on offense

Santi's rules:
1. He left hurt if he played half his usual snaps or less and there is a sign of
   an injury: a note in the official play-by-play, a new listing on the next
   injury report or injured reserve, or a repeat listing and a missed next game.
2. He also left hurt if he played 50% to 75% of his usual snaps, the
   play-by-play says he was injured, and he didn't come back.
3. A game he left hurt is removed only if he scored below his usual.
4. A game with no snaps on offense is always removed.

"Usual" is the median of his other games. The latest week can still change when
the next injury report comes out.

Run it with: python scripts/left_hurt.py (after scripts/stats.py)
"""

import csv
import gzip
import io
import re
import urllib.error
import urllib.request
from collections import defaultdict
from statistics import median

from rosters import DATA, save_season
from sleeper import LEAGUE_ID, fetch
from stats import NFLVERSE, nflverse

HALF, MOST = 0.50, 0.75  # share of his usual snaps
REGULAR = 0.40  # his usual share of the team's snaps, to leave out part-timers
MIN_OTHER_GAMES = 2  # fewer than this can't show what's usual
# Listings that aren't injuries.
NOT_INJURIES = re.compile("rest|personal|illness|not injury", re.IGNORECASE)
# "DET-23-J.Smith was injured during the play", "... has returned to the game"
NOTE = re.compile(r"\b([A-Z]{2,3})-(\d+)-[^,;*]*?(was injured during|has returned to the game)")
COLUMNS = [
    "season", "week", "game_id", "player_id", "gsis_id", "name", "position", "nfl_team",
    "reason", "offense_snap_pct", "usual_snap_pct", "league_points", "usual_points",
    "injury_sign", "remove",
]


def read_plays(season):
    """Yield the plays in order. The file is big, so read one line at a time."""
    url = f"{NFLVERSE}/pbp/play_by_play_{season}.csv.gz"
    try:
        with urllib.request.urlopen(url, timeout=120) as response:
            yield from csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=response), "utf-8"))
    except urllib.error.HTTPError as error:
        raise SystemExit(f"nflverse has no {season} play-by-play ({error.code}).") from None


def read_saved(name):
    with (DATA / name).open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def read_notes(season, jerseys):
    """Find who was hurt, who came back, and which quarterbacks started."""
    hurt, back, starters = {}, {}, {}
    for play in read_plays(season):
        game, order = play["game_id"], float(play["play_id"])
        for team, number, what in NOTE.findall(play["desc"]):
            player = jerseys.get((int(play["week"]), team, int(number)))
            if player:
                notes = hurt if what.startswith("was") else back
                notes[game, player] = max(order, notes.get((game, player), 0))
        # Touching the ball later also means he came back.
        for column in ("passer_player_id", "rusher_player_id", "receiver_player_id"):
            player = play[column]
            if player and player != "NA" and (game, player) in hurt and order > hurt[game, player]:
                back[game, player] = max(order, back.get((game, player), 0))
        passer = play["passer_player_id"]
        if passer and passer != "NA":
            first = starters.get((game, play["posteam"]))
            if not first or order < first[0]:
                starters[game, play["posteam"]] = order, passer
    stayed_out = {key for key, order in hurt.items() if back.get(key, 0) < order}
    return set(hurt), stayed_out, {(game, passer) for (game, _), (_, passer) in starters.items()}


def main():
    season = fetch(f"league/{LEAGUE_ID}")["season"]
    games = read_saved(f"player_games_{season}.csv")
    rosters = nflverse(f"weekly_rosters/roster_weekly_{season}.csv")
    jerseys = {
        (int(r["week"]), r["team"], int(float(r["jersey_number"]))): r["gsis_id"]
        for r in rosters if r["jersey_number"] not in ("", "NA")
    }
    on_ir = {(r["gsis_id"], int(r["week"])) for r in rosters if r["status"] == "RES"}
    listed = {
        (r["gsis_id"], int(r["week"])) for r in read_saved(f"injury_reports_{season}.csv")
        if r["injury"] and not NOT_INJURIES.search(r["injury"])
    }
    hurt, stayed_out, starters = read_notes(season, jerseys)

    team_weeks, by_player = defaultdict(set), defaultdict(list)
    for game in games:
        game["week"] = int(game["week"])
        team_weeks[game["nfl_team"]].add(game["week"])
        if game["offense_snaps"] not in ("", "0"):
            by_player[game["gsis_id"]].append(game)

    rows = []

    def add(game, **details):
        rows.append({**{c: game[c] for c in COLUMNS if c in game}, **details})

    for game in games:
        if game["offense_snaps"] == "0":
            add(game, reason="no offensive snaps", remove="yes")

    for player, played in by_player.items():
        weeks_played = {g["week"] for g in played}
        for game in played:
            others = [g for g in played if g is not game]
            if len(others) < MIN_OTHER_GAMES:
                continue
            usual_snaps = median(float(g["offense_snap_pct"]) for g in others)
            usual_points = median(float(g["league_points"]) for g in others)
            share, week, key = float(game["offense_snap_pct"]), game["week"], (game["game_id"], player)
            if usual_snaps < REGULAR or share > MOST * usual_snaps:
                continue
            if game["position"] == "QB" and key not in starters:
                continue  # a backup in cleanup duty

            next_week = min((w for w in team_weeks[game["nfl_team"]] if w > week), default=week + 1)
            is_listed = (player, next_week) in listed
            next_was_played = next_week in team_weeks[game["nfl_team"]]
            missed_next = next_was_played and next_week not in weeks_played
            if key in stayed_out:
                sign = "hurt in the play-by-play, didn't return"
            elif share > HALF * usual_snaps:
                continue
            elif key in hurt:
                sign = "hurt in the play-by-play, came back briefly"
            elif (player, next_week) in on_ir:
                sign = "on injured reserve the next week"
            elif is_listed and (player, week) not in listed:
                sign = "new on the next injury report"
            elif is_listed and missed_next:
                sign = "on the injury report, missed the next game"
            else:
                continue
            add(
                game, reason="left hurt", injury_sign=sign,
                usual_snap_pct=f"{usual_snaps:.2f}", usual_points=f"{usual_points:.2f}",
                remove="yes" if float(game["league_points"]) < usual_points else "no",
            )

    rows.sort(key=lambda r: (r["week"], r["game_id"], r["nfl_team"], r["gsis_id"]))
    save_season(DATA / f"left_hurt_{season}.csv", COLUMNS, rows)
    left = [r for r in rows if r["reason"] == "left hurt"]
    print(f"Left hurt: {len(left)} games, {sum(r['remove'] == 'yes' for r in left)} removed for a low score.")
    print(f"No offensive snaps: {len(rows) - len(left)} games removed.")
    latest = max(g["week"] for g in games)
    print(f"Week {latest} left hurt so far: {[r['name'] for r in left if r['week'] == latest]}")


if __name__ == "__main__":
    main()
