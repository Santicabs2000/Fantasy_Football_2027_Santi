"""List the games the rankings should skip for a player, and why.

data/skip_games_2026.csv    one row per game a player left hurt, played in steady
                            rain, or never played on offense

Santi's rules:
1. He left hurt if he played half his usual snaps or less and there is a sign of
   an injury: a note in the official play-by-play, a new listing on the next
   injury report or injured reserve, or a repeat listing and a missed next game.
2. He also left hurt if he played 50% to 75% of his usual snaps, the
   play-by-play says he was injured, and he didn't come back.
3. Steady rain is marked by scripts/weather.py.
4. A game he left hurt or played in steady rain is removed only if he scored
   below his usual.
5. A game with no snaps on offense is always removed.

"Usual" is the median of his other games. The latest week can still change when
the next injury report comes out.

Run it with: python scripts/skip_games.py (after scripts/stats.py and scripts/weather.py)
For an earlier season: python scripts/skip_games.py 2025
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
from sleeper import chosen_season
from stats import NFLVERSE, nflverse

HALF, MOST = 0.50, 0.75  # share of his usual snaps
REGULAR = 0.40  # his usual share of the team's snaps, to leave out part-timers
MIN_OTHER_GAMES = 2  # fewer than this can't show what's usual
# Listings that aren't injuries.
NOT_INJURIES = re.compile("rest|personal|illness|not injury", re.IGNORECASE)
COVID_LIST = "R59"  # a reserve list used only in 2020 and 2021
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
    season = chosen_season()
    games = read_saved(f"player_games_{season}.csv")
    rosters = nflverse(f"weekly_rosters/roster_weekly_{season}.csv")
    jerseys = {
        (int(r["week"]), r["team"], int(float(r["jersey_number"]))): r["gsis_id"]
        for r in rosters if r["jersey_number"] not in ("", "NA")
    }
    on_ir = {
        (r["gsis_id"], int(r["week"])) for r in rosters
        if r["status"] == "RES" and r["status_description_abbr"] != COVID_LIST
    }
    listed = {
        (r["gsis_id"], int(r["week"])) for r in read_saved(f"injury_reports_{season}.csv")
        if r["injury"] and not NOT_INJURIES.search(r["injury"])
    }
    rainy = {
        r["game_id"] for r in read_saved(f"game_weather_{season}.csv") if r["steady_rain"] == "yes"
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

    def injury_sign(game, usual_snaps, weeks_played):
        """Say how we know he left hurt, or return None."""
        player, week = game["gsis_id"], game["week"]
        key, share = (game["game_id"], player), float(game["offense_snap_pct"])
        if usual_snaps < REGULAR or share > MOST * usual_snaps:
            return None
        if game["position"] == "QB" and key not in starters:
            return None  # a backup in cleanup duty
        if key in stayed_out:
            return "hurt in the play-by-play, didn't return"
        if share > HALF * usual_snaps:
            return None
        if key in hurt:
            return "hurt in the play-by-play, came back briefly"

        played_weeks = team_weeks[game["nfl_team"]]
        next_week = min((w for w in played_weeks if w > week), default=week + 1)
        if (player, next_week) in on_ir:
            return "on injured reserve the next week"
        if (player, next_week) in listed:
            if (player, week) not in listed:
                return "new on the next injury report"
            if next_week in played_weeks and next_week not in weeks_played:
                return "on the injury report, missed the next game"
        return None

    for played in by_player.values():
        weeks_played = {g["week"] for g in played}
        for game in played:
            others = [g for g in played if g is not game]
            if len(others) < MIN_OTHER_GAMES:
                continue
            usual_snaps = median(float(g["offense_snap_pct"]) for g in others)
            usual_points = median(float(g["league_points"]) for g in others)
            sign = injury_sign(game, usual_snaps, weeks_played)
            if not sign and game["game_id"] not in rainy:
                continue
            add(
                game, reason="left hurt" if sign else "steady rain", injury_sign=sign or "",
                usual_snap_pct=f"{usual_snaps:.2f}", usual_points=f"{usual_points:.2f}",
                remove="yes" if float(game["league_points"]) < usual_points else "no",
            )

    rows.sort(key=lambda r: (r["week"], r["game_id"], r["nfl_team"], r["gsis_id"]))
    save_season(DATA / f"skip_games_{season}.csv", COLUMNS, rows)
    for reason in ("left hurt", "steady rain", "no offensive snaps"):
        found = [r for r in rows if r["reason"] == reason]
        print(f"{reason.capitalize()}: {len(found)} games, {sum(r['remove'] == 'yes' for r in found)} removed.")
    latest = max(g["week"] for g in games)
    print(f"Week {latest} left hurt so far: {[r['name'] for r in rows if r['reason'] == 'left hurt' and r['week'] == latest]}")


if __name__ == "__main__":
    main()
