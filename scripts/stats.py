"""Save the season's weekly player stats and injury reports as CSV files.

data/player_games_2026.csv    one row per QB, RB, WR and TE for each game he played
data/injury_reports_2026.csv  one row per QB, RB, WR and TE on each weekly report

Only the regular season is saved, not the NFL playoffs.
Each season has its own files, so a new season never replaces an old one.

The numbers come from nflverse, a free public source. Fantasy points use the
league's own scoring rules from Sleeper.

Run it with: python scripts/stats.py (after scripts/rosters.py)
For an earlier season: python scripts/stats.py 2025
"""

import csv
import io
import urllib.error
import urllib.request
from collections import Counter
from datetime import date

from rosters import DATA, PLAYERS_FILE, POSITIONS, save_season
from sleeper import LEAGUE_ID, chosen_season, fetch

NFLVERSE = "https://github.com/nflverse/nflverse-data/releases/download"

# Each Sleeper scoring rule, and the nflverse column it applies to.
SCORING = {
    "rec": "receptions",
    "rec_yd": "receiving_yards",
    "rec_td": "receiving_tds",
    "rec_2pt": "receiving_2pt_conversions",
    "rush_yd": "rushing_yards",
    "rush_td": "rushing_tds",
    "rush_2pt": "rushing_2pt_conversions",
    "pass_yd": "passing_yards",
    "pass_td": "passing_tds",
    "pass_int": "passing_interceptions",
    "pass_2pt": "passing_2pt_conversions",
    "fum_lost": "fumbles_lost_total",
    "st_td": "special_teams_tds",
    "fum_rec_td": "fumble_recovery_tds",
}
# Counting stats to save. These are 0 when a player did nothing.
COUNTS = [
    "targets", "receptions", "receiving_yards", "receiving_tds",
    "receiving_air_yards", "receiving_yards_after_catch",
    "carries", "rushing_yards", "rushing_tds",
    "attempts", "completions", "passing_yards", "passing_tds",
    "passing_interceptions", "sacks_suffered",
    "passing_2pt_conversions", "rushing_2pt_conversions",
    "receiving_2pt_conversions", "fumbles_lost_total",
    "special_teams_tds", "fumble_recovery_tds",
]
SHARES = ["target_share", "air_yards_share"]
GAME_COLUMNS = [
    "season", "week", "game_id", "player_id", "gsis_id", "name", "position",
    "age", "nfl_team", "opponent", "offense_snaps", "offense_snap_pct",
    "league_points",
] + COUNTS + SHARES
INJURY_COLUMNS = [
    "season", "week", "player_id", "gsis_id", "name", "position", "nfl_team",
    "game_status", "injury", "second_injury", "practice",
]
GAME_STATUSES = ("Questionable", "Doubtful", "Out")
# nflverse calls the Rams LA. Use Sleeper's codes in every file.
TEAM_CODES = {"LA": "LAR"}


def nflverse(path):
    """Download one nflverse table."""
    try:
        with urllib.request.urlopen(f"{NFLVERSE}/{path}", timeout=60) as response:
            rows = list(csv.DictReader(io.TextIOWrapper(response, "utf-8")))
    except urllib.error.HTTPError as error:
        raise SystemExit(f"nflverse has no {path} ({error.code}).") from None
    if not rows:
        raise SystemExit(f"nflverse returned an empty {path}.")
    return rows


def regular_season(rows, column):
    """Leave out NFL playoff games. The league's season ends before they start."""
    return [row for row in rows if row[column] == "REG"]


def number(value):
    """Turn text into a number. Blank and NA count as 0."""
    return 0.0 if value in ("", "NA", None) else float(value)


def tidy(value):
    """Write 7.0 as 7, and drop meaningless trailing decimals."""
    return f"{value:.4f}".rstrip("0").rstrip(".")


def age_on(day, birth_date):
    """Return an age in years, such as 26.4. Blank if either date is missing."""
    if not day or not birth_date:
        return ""
    days = (date.fromisoformat(day) - date.fromisoformat(birth_date)).days
    return f"{days / 365.25:.1f}"


class PlayerIds:
    """Links nflverse players to Sleeper players by ID, never by name."""

    def __init__(self, weekly_rosters):
        with PLAYERS_FILE.open(newline="", encoding="utf-8") as file:
            sleeper_players = list(csv.DictReader(file))
        self.sleeper_position = {r["player_id"]: r["position"] for r in sleeper_players}
        shared = Counter(r["rotowire_id"] for r in sleeper_players)
        by_rotowire = {
            r["rotowire_id"]: r["player_id"] for r in sleeper_players
            if r["rotowire_id"] and shared[r["rotowire_id"]] == 1
        }
        self.sleeper_id, backup = {}, {}
        self.nflverse_position = {}
        for row in weekly_rosters:
            if row["gsis_id"]:
                self.nflverse_position[row["gsis_id"]] = row["position"]
                if row["sleeper_id"]:
                    self.sleeper_id[row["gsis_id"]] = row["sleeper_id"]
                elif row["rotowire_id"] in by_rotowire:
                    backup[row["gsis_id"]] = by_rotowire[row["rotowire_id"]]
        # nflverse can be slow to add a rookie's Sleeper ID. Both sources also
        # list RotoWire's ID, so use that when there's no direct link.
        self.sleeper_id = {**backup, **self.sleeper_id}

    def position(self, gsis_id):
        """Use Sleeper's position first, since it decides who can start where."""
        position = self.sleeper_position.get(self.sleeper_id.get(gsis_id))
        position = position or self.nflverse_position.get(gsis_id, "")
        return "RB" if position in ("FB", "HB") else position

    def is_fantasy_player(self, gsis_id):
        return any(p in POSITIONS for p in self.position(gsis_id).split("/"))


def build_games(stats, snaps, players, game_days, ids, scoring):
    """Combine box-score stats with snap counts, one row per player per game."""
    gsis_from_pfr = {p["pfr_id"]: p["gsis_id"] for p in players if p["pfr_id"]}
    names = {p["gsis_id"]: p["display_name"] for p in players}
    birth_dates = {p["gsis_id"]: p["birth_date"] for p in players}
    games = {}
    for row in stats:
        games[row["player_id"], row["game_id"]] = {
            "stats": row, "team": row["team"], "opponent": row["opponent_team"], "week": row["week"],
        }
    # A player can be on the field and record nothing. Snap counts catch those
    # games, so they stay in the file as zeros.
    unlinked = set()
    for row in snaps:
        gsis_id = gsis_from_pfr.get(row["pfr_player_id"])
        # Someone who only played defense is kept if he has a row already, so
        # his offensive snaps show as 0.
        only_defense = number(row["offense_snaps"]) == 0 and number(row["st_snaps"]) == 0
        if only_defense and (gsis_id, row["game_id"]) not in games:
            continue
        if not gsis_id:
            if row["position"] in POSITIONS + ("FB", "HB"):
                unlinked.add(row["player"])
            continue
        key = gsis_id, row["game_id"]
        if key not in games:
            if number(row["offense_snaps"]) == 0:
                continue  # special teams only
            games[key] = {
                "stats": {}, "team": row["team"], "opponent": row["opponent"], "week": row["week"],
            }
        games[key]["snaps"] = row
    if unlinked:
        print(f"Snap counts skipped, no ID link: {sorted(unlinked)}")

    rows = []
    for (gsis_id, game_id), game in games.items():
        if not ids.is_fantasy_player(gsis_id):
            continue
        line, snap = game["stats"], game.get("snaps", {})
        points = sum(scoring.get(rule, 0) * number(line.get(col)) for rule, col in SCORING.items())
        rows.append(
            {
                "season": game_id[:4],
                "week": int(game["week"]),
                "game_id": game_id,
                "player_id": ids.sleeper_id.get(gsis_id, ""),
                "gsis_id": gsis_id,
                "name": names.get(gsis_id) or line.get("player_display_name", ""),
                "position": ids.position(gsis_id),
                "age": age_on(game_days.get(game_id), birth_dates.get(gsis_id)),
                "nfl_team": TEAM_CODES.get(game["team"], game["team"]),
                "opponent": TEAM_CODES.get(game["opponent"], game["opponent"]),
                # Blank means the snap count isn't published yet.
                "offense_snaps": snap.get("offense_snaps", ""),
                "offense_snap_pct": snap.get("offense_pct", ""),
                "league_points": f"{points:.2f}",
                **{col: tidy(number(line.get(col))) for col in COUNTS},
                **{col: tidy(number(line.get(col))) for col in SHARES},
            }
        )
    rows.sort(key=lambda r: (r["week"], r["game_id"], r["nfl_team"], r["gsis_id"]))
    return rows


def one_line(text):
    """Remove stray line breaks and spaces."""
    return " ".join(text.split())


def build_injuries(reports, ids):
    # A player can be listed twice in a week, after a trade or a late change.
    # Keep the newest listing. Files from 2025 on have no time, so the last one counts.
    newest = {}
    for row in sorted(reports, key=lambda r: r.get("date_modified") or ""):
        newest[row["gsis_id"], row["week"]] = row
    rows = [
        {
            "season": row["season"],
            "week": int(row["week"]),
            "player_id": ids.sleeper_id.get(row["gsis_id"], ""),
            "gsis_id": row["gsis_id"],
            "name": row["full_name"],
            "position": ids.position(row["gsis_id"]),
            "nfl_team": TEAM_CODES.get(row["team"], row["team"]),
            # Blank means he was listed but expected to play.
            "game_status": row["report_status"] if row["report_status"] in GAME_STATUSES else "",
            "injury": one_line(row["report_primary_injury"] or row["practice_primary_injury"]),
            "second_injury": one_line(row["report_secondary_injury"] or row["practice_secondary_injury"]),
            "practice": one_line(row["practice_status"]),
        }
        for row in newest.values()
        if ids.is_fantasy_player(row["gsis_id"])
    ]
    rows.sort(key=lambda r: (r["week"], r["nfl_team"], r["gsis_id"]))
    return rows


def check_against_sleeper(games, weeks):
    """Compare our points with Sleeper's for every player on a roster that week."""
    ours = {(row["player_id"], row["week"]): float(row["league_points"]) for row in games}
    checked, different = 0, []
    for week in weeks:
        for team in fetch(f"league/{LEAGUE_ID}/matchups/{week}"):
            for player_id, points in (team.get("players_points") or {}).items():
                checked += 1
                mine = ours.get((player_id, week), 0)
                if abs(mine - points) > 0.01:
                    different.append(f"player {player_id}, week {week}: {mine} here, {points} on Sleeper")
    print(f"Points check: {checked - len(different)} of {checked} match Sleeper.")
    for line in different[:20]:
        print(f"- {line}")


def main():
    league = fetch(f"league/{LEAGUE_ID}")
    season = chosen_season()
    weekly_rosters = nflverse(f"weekly_rosters/roster_weekly_{season}.csv")
    stats = regular_season(nflverse(f"stats_player/stats_player_week_{season}.csv"), "season_type")
    snaps = regular_season(nflverse(f"snap_counts/snap_counts_{season}.csv"), "game_type")
    injuries = regular_season(nflverse(f"injuries/injuries_{season}.csv"), "game_type")
    players = nflverse("players/players.csv")
    game_days = {g["game_id"]: g["gameday"] for g in nflverse("schedules/games.csv")}

    ids = PlayerIds(weekly_rosters)
    games = build_games(stats, snaps, players, game_days, ids, league["scoring_settings"])
    reports = build_injuries(injuries, ids)
    save_season(DATA / f"player_games_{season}.csv", GAME_COLUMNS, games)
    save_season(DATA / f"injury_reports_{season}.csv", INJURY_COLUMNS, reports)

    weeks = sorted({row["week"] for row in games})
    print(f"Saved {len(games)} player games, weeks {weeks[0]} to {weeks[-1]}.")
    print(f"Saved {len(reports)} injury report lines.")
    pending = sorted({r["week"] for r in games} - {int(r["week"]) for r in snaps})
    if pending:
        print(f"Snap counts pending for weeks: {pending}")
    no_link = sorted({row["name"] for row in games if not row["player_id"]})
    print(f"Players without a Sleeper ID: {len(no_link)} {no_link[:20]}")
    if season == league["season"]:  # the league ID only covers its own season
        check_against_sleeper(games, weeks)


if __name__ == "__main__":
    main()
