"""Save how much each player practiced on each day before a game.

data/practice_reports_2026.csv  one row per QB, RB, WR and TE for each week his
                                team played, with his three practice days

nflverse only keeps the last practice day of each week. The day-by-day answers
come from practice-report-archive, which copies the NFL's injury page each
evening: https://github.com/russellkt/practice-report-archive (CC BY 4.0, by
russellkt). It starts in September 2026, so there are no earlier seasons.

A day the archive missed is saved as "no record", never guessed. If the archive
goes away, this script stops with an error and the saved file stays as it is.

Run it with: python scripts/practice_reports.py (after scripts/rosters.py)
"""

import csv
import io
import json
import re
import tarfile
import urllib.request
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

from rosters import DATA, POSITIONS, save_season
from sleeper import chosen_season
from stats import TEAM_CODES, PlayerIds, nflverse, regular_season

ARCHIVE = "https://codeload.github.com/russellkt/practice-report-archive/tar.gz/HEAD"
DAYS = ["practice_1", "practice_2", "practice_3"]
COLUMNS = [
    "season", "week", "game_date", "player_id", "gsis_id", "name", "position",
    "nfl_team", "roster_status",
] + DAYS
PRACTICED = {"FULL": "full", "LIMITED": "limited", "DNP": "none"}
NOT_LISTED, NO_RECORD, NOT_YET = "not listed", "no record", ""
# nflverse's roster codes. Players who were cut, traded or retired are left out.
ROSTER_STATUS = {
    "ACT": "active", "INA": "active", "RES": "reserve list",
    "EXE": "reserve list", "DEV": "practice squad",
}
# The NFL's page still shows last week's report on these days.
STALE_WEEKDAYS = {6, 0, 1}  # Sunday, Monday, Tuesday


def simple(name):
    """Write "Kenneth Walker III" as "kennethwalker", so spellings line up."""
    name = re.sub(r"[^a-z ]", "", name.lower()).strip()
    return re.sub(r" (jr|sr|ii|iii|iv|v)$", "", name).replace(" ", "")


def download():
    """Return every copy of the NFL's page in the archive, oldest first."""
    try:
        with urllib.request.urlopen(ARCHIVE, timeout=120) as response:
            packed = io.BytesIO(response.read())
        with tarfile.open(fileobj=packed) as archive:
            copies = [
                json.load(archive.extractfile(item)) for item in archive
                if re.search(r"/data/practice-[\d-]+\.json$", item.name)
            ]
    except (OSError, tarfile.TarError, ValueError) as error:
        raise SystemExit(f"Couldn't read the practice archive, so nothing changed: {error}") from None
    return sorted(copies, key=lambda c: c["captured_at"])


def by_day(copies):
    """Return {day: {team: {player: answer}}}, using each day's newest copy.

    A team that hasn't sent in its report yet is left out of that day.
    """
    days = defaultdict(dict)
    for copy in copies:
        taken = datetime.fromisoformat(copy["captured_at"]).astimezone(timezone.utc)
        # Overnight copies still show the day before.
        day = taken.date() - timedelta(days=taken.hour < 15)
        if day.weekday() in STALE_WEEKDAYS:
            continue
        for team in copy["teams"]:
            if team["team"] in copy["clubs_filed_list"]:
                # Fantasy positions go last, so they win if two teammates share a name.
                players = sorted(team["players"], key=lambda p: p["position"] in POSITIONS + ("FB",))
                days[day][team["team"]] = {
                    simple(p["player"]): PRACTICED.get(p["practice"], NO_RECORD) for p in players
                }
    return days


def practice_days(game_day):
    """Three days: the 4th, 3rd and 2nd before a weekend or Monday game, and
    the last three before a Tuesday to Friday game."""
    before = (3, 2, 1) if game_day.weekday() in (1, 2, 3, 4) else (4, 3, 2)
    return [game_day - timedelta(days=n) for n in before]


def names(player):
    """Every way the roster file writes his name."""
    last = player["last_name"]
    return {simple(n) for n in (
        player["full_name"], f"{player['first_name']} {last}", f"{player['football_name']} {last}",
    )}


def answer(days, day, team, player):
    report = days.get(day, {}).get(team)
    if report is None:
        # Today's report may still be on its way.
        return NOT_YET if day >= datetime.now(timezone.utc).date() - timedelta(days=1) else NO_RECORD
    return next((report[n] for n in names(player) if n in report), NOT_LISTED)


def saved_answers(path):
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8") as file:
        return {(r["week"], r["gsis_id"], r["nfl_team"], d): r[d] for r in csv.DictReader(file) for d in DAYS}


def build(season, rosters, days, game_days, ids, saved):
    rows = []
    for player in rosters:
        team = TEAM_CODES.get(player["team"], player["team"])
        game_day = game_days.get((team, player["week"]))
        status = ROSTER_STATUS.get(player["status"])
        if not game_day or not status or not ids.is_fantasy_player(player["gsis_id"]):
            continue
        row = {
            "season": season,
            "week": int(player["week"]),
            "game_date": game_day.isoformat(),
            "player_id": ids.sleeper_id.get(player["gsis_id"], ""),
            "gsis_id": player["gsis_id"],
            "name": player["full_name"],
            "position": ids.position(player["gsis_id"]),
            "nfl_team": team,
            "roster_status": status,
        }
        for column, day in zip(DAYS, practice_days(game_day)):
            row[column] = answer(days, day, team, player)
            if row[column] in (NO_RECORD, NOT_YET):
                # Keep an answer we already had, in case the archive loses a day.
                old = saved.get((player["week"], player["gsis_id"], team, column))
                row[column] = old or row[column]
        rows.append(row)
    rows.sort(key=lambda r: (r["week"], r["nfl_team"], r["gsis_id"]))
    return rows


def print_unmatched(rosters, days, game_days):
    """List players on a report whose name isn't on that team's roster."""
    known = defaultdict(set)
    for player in rosters:
        team = TEAM_CODES.get(player["team"], player["team"])
        if (team, player["week"]) in game_days:
            for day in practice_days(game_days[team, player["week"]]):
                known[day, team] |= names(player)
    missing = Counter(
        f"{name} ({team})" for (day, team), roster in known.items()
        for name in days.get(day, {}).get(team, {}).keys() - roster
    )
    print(f"Names on a report but not on that week's roster: {len(missing)} {sorted(missing)[:20]}")


def main():
    season = chosen_season()
    rosters = regular_season(nflverse(f"weekly_rosters/roster_weekly_{season}.csv"), "game_type")
    game_days = {
        (TEAM_CODES.get(game[side], game[side]), game["week"]): date.fromisoformat(game["gameday"])
        for game in nflverse("schedules/games.csv") for side in ("home_team", "away_team")
        if game["season"] == season and game["game_type"] == "REG"
    }
    days = by_day(download())
    if not set(days) & {d for game_day in game_days.values() for d in practice_days(game_day)}:
        raise SystemExit(f"The practice archive has nothing for {season} yet.")

    path = DATA / f"practice_reports_{season}.csv"
    rows = build(season, rosters, days, game_days, PlayerIds(rosters), saved_answers(path))
    save_season(path, COLUMNS, rows)

    counts = Counter(row[d] or "not yet" for row in rows if row["roster_status"] == "active" for d in DAYS)
    print(f"Saved {len(rows)} rows, weeks {rows[0]['week']} to {rows[-1]['week']}.")
    print("Practice days of active players: " + ", ".join(f"{n} {k}" for k, n in counts.most_common()))
    print_unmatched(rosters, days, game_days)


if __name__ == "__main__":
    main()
