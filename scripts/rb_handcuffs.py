"""Rank the backups who would do best if their team's starting back went down.

data/rb_handcuffs_2026.csv    one row per handcuff

A handcuff is the next back up on his team, unless he already does too much
beside the starter. We estimate the work he'd take over, then turn it into
points the same way as the main ranking. docs/rb-formula.md explains every part.

If the starter is already out, the backup's row in data/rb_ranking_2026.csv is
used, so Santi's calls count here too. This list never changes that ranking.

When handcuffs are close, the ones whose starter often misses games go first.
That only changes the order, never the expected points.

Run it with: python scripts/rb_handcuffs.py (after scripts/rb_ranking.py)
"""

from collections import defaultdict

from rb_ranking import GAMES, MIN_GAMES, TARGET, TOUCHDOWN, Teams, average, healthy_games, is_out, load, number, read
from rosters import DATA, save
from skip_games import read_notes
from sleeper import current_season
from stats import nflverse

# What backups got in past takeovers, 2020 to 2025: a base, plus part of the
# backup's own workload, plus part of the starter's.
BASE, OWN_PART, STARTER_PART = 5.4, 0.35, 0.64
ESTIMATE_COUNTS = 4  # the estimate counts as much as this many games without the starter
TOO_MUCH_WORK = 15  # workload beside the starter that makes him more than a handcuff
SHARES = 10  # workload beside the starter that means he already shares the work
RECENT = 5  # a starter has played in one of the team's last 5 games
REPLACED = 3  # a starter who is out and missed this many games has been replaced
STILL_AROUND = 3  # a backup has played in one of the team's last 3 games
NEW_BACK_CARRIES = 0.75  # share of the work that is carries, for a back we've barely seen
CLOSE = 1.0  # handcuffs within this many points of each other are a close call
OFTEN_OUT = 0.10  # a starter who has missed this share of his games often misses them
FIRST_SEASON = 2020  # the oldest season we have
POINTS_BASE, POINTS_PER_SCORE = 1.333, 0.416  # turns a score into points in a typical game
COLUMNS = [
    "season", "through_week", "rank", "player_id", "gsis_id", "name", "nfl_team", "injury_status",
    "starter_id", "starter", "starter_status", "starter_games", "starter_missed", "starter_missed_share",
    "starter_workload", "workload_with_starter",
    "shares_work", "games_without_starter", "workload_without_starter", "backup_share",
    "takeover_workload", "takeover_tds", "takeover_score", "expected_points", "from_main_ranking",
    "next_back", "next_back_workload",
]


def week(game):
    return int(game["week"])


def points(score):
    return POINTS_BASE + POINTS_PER_SCORE * score


def missed_games(players, season):
    """Team games and missed games for each player since his first season here.

    A game counts as missed if he played no snap on offense, whatever the reason.
    """
    counts = {player: [0, 0] for player in players}
    team = {}
    for year in range(FIRST_SEASON, int(season) + 1):
        team_weeks, seen = defaultdict(set), defaultdict(dict)
        for game in read(f"player_games_{year}.csv"):
            team_weeks[week(game)].add(game["nfl_team"])
            if game["gsis_id"] in counts:
                seen[game["gsis_id"]][week(game)] = game["nfl_team"], game["offense_snaps"] != "0"
        for player, his in seen.items():
            team.setdefault(player, his[min(his)][0])
        for player in team:
            his = seen[player]
            if his:
                team[player] = his[min(his)][0]
            for this_week, playing in sorted(team_weeks.items()):
                here, on_field = his.get(this_week, (team[player], False))
                team[player] = here
                if here in playing:
                    counts[player][0] += 1
                    counts[player][1] += not on_field
    return counts


def put_in_order(rows):
    """Most points first. Everyone close to the best one left is a group, and in
    a group the handcuffs whose starter often misses games go first."""
    left, ordered = sorted(rows, key=lambda row: -row["order"]), []
    while left:
        best = float(left[0]["expected_points"])
        group = [row for row in left if round(best - float(row["expected_points"]), 1) <= CLOSE]
        ordered += sorted(group, key=lambda row: (row["missed"] < OFTEN_OUT, -row["order"]))
        left = left[len(group):]
    return ordered


def find_starter(backs, team_weeks):
    """The back with the most work in his last 5 healthy games."""
    found = []
    for back in backs:
        missed = sum(w > back["last"] for w in team_weeks)
        if len(back["healthy"]) < MIN_GAMES or back["last"] < team_weeks[-RECENT:][0]:
            continue
        if is_out(back["status"]) and missed >= REPLACED:
            continue
        found.append((average(map(load, back["healthy"][-GAMES:])), back["player_id"], back))
    return max(found)[2] if found else None


def estimate(backups, starter, teams):
    """What each backup would do without the starter, most work first."""
    team = starter["team"]
    starter_work = average(map(load, starter["healthy"][-GAMES:]))
    with_him = {week(game) for game in starter["healthy"]}
    any_with_him = {week(game) for game in starter["played"]}
    for back in backups:
        beside = [game for game in back["healthy"] if week(game) in with_him][-GAMES:]
        without = [game for game in back["healthy"]
                   if week(game) not in any_with_him and not game["hurt"]]
        back["beside"] = average(map(load, beside))
        back["carries"] = average(number(game["carries"]) for game in beside)
        back["without"], back["alone"] = len(without), average(map(load, without[-GAMES:]))
    everyone = sum(back["beside"] for back in backups)
    for back in backups:
        # The extra 1 keeps a back who has hardly played from getting a full share.
        back["share"] = back["beside"] / (everyone + 1)
        guess = BASE + OWN_PART * back["beside"] + STARTER_PART * starter_work * back["share"]
        work = (back["without"] * back["alone"] + ESTIMATE_COUNTS * guess) / (back["without"] + ESTIMATE_COUNTS)
        runs = back["carries"] / back["beside"] if back["beside"] >= 1 else NEW_BACK_CARRIES
        back["work"] = work
        back["tds"] = (
            teams.per_game(team, "rushing_tds") * work * runs / teams.per_game(team, "carries")
            + teams.per_game(team, "receiving_tds") * work * (1 - runs) / TARGET / teams.per_game(team, "targets")
        )
        back["score"] = work + TOUCHDOWN * back["tds"]
    return starter_work, sorted(backups, key=lambda back: -back["work"])


def main():
    season = current_season()
    games = read(f"player_games_{season}.csv")
    latest = max(map(week, games))
    teams = Teams(season, games)
    statuses = {row["player_id"]: row for row in read("players.csv")}
    ranking = {row["player_id"]: row for row in read(f"rb_ranking_{season}.csv")}

    rosters = nflverse(f"weekly_rosters/roster_weekly_{season}.csv")
    newest = max(int(row["week"]) for row in rosters)
    active = {row["gsis_id"] for row in rosters
              if int(row["week"]) == newest and row["status"] in ("ACT", "INA")}
    spots = defaultdict(list)
    for row in rosters:
        spots[row["gsis_id"]].append(row["depth_chart_position"])
    fullbacks = {player for player, listed in spots.items() if listed.count("FB") * 2 > len(listed)}
    jerseys = {
        (int(row["week"]), row["team"], int(float(row["jersey_number"]))): row["gsis_id"]
        for row in rosters if row["jersey_number"] not in ("", "NA")
    }
    _, stayed_out, _ = read_notes(season, jerseys)

    played, by_team = defaultdict(list), defaultdict(list)
    for game in games:
        game["hurt"] = (game["game_id"], game["gsis_id"]) in stayed_out
        if game["position"] == "RB" and game["offense_snaps"] != "0":
            played[game["player_id"], game["nfl_team"]].append(game)
    for player_id, healthy in healthy_games(season, games).items():
        now, gsis_id = statuses.get(player_id), healthy[-1]["gsis_id"]
        if not now or not now["nfl_team"] or gsis_id in fullbacks:
            continue
        team = now["nfl_team"]
        healthy = [game for game in healthy if game["nfl_team"] == team]
        if healthy:
            here = played[player_id, team]
            by_team[team].append({
                "player_id": player_id, "gsis_id": gsis_id, "name": now["name"], "team": team,
                "status": now["injury_status"], "healthy": healthy, "played": here,
                "last": max(map(week, here)),
            })

    rows, too_much = [], []
    for team, backs in sorted(by_team.items()):
        team_weeks = sorted({w for _, w in teams.weeks[team]})
        starter = find_starter(backs, team_weeks)
        if not starter:
            continue
        backups = [
            back for back in backs
            if back is not starter and not is_out(back["status"]) and back["gsis_id"] in active
            and back["last"] >= team_weeks[-STILL_AROUND:][0]
        ]
        if not backups:
            continue
        starter_work, order = estimate(backups, starter, teams)
        back, after = order[0], order[1] if len(order) > 1 else None
        if back["beside"] >= TOO_MUCH_WORK:
            too_much.append(back["name"])
            continue
        main_row = ranking.get(back["player_id"]) if is_out(starter["status"]) else None
        if main_row:
            back["work"], back["tds"] = float(main_row["workload"]), float(main_row["expected_tds"])
            back["score"] = float(main_row["score"])
        rows.append({
            "season": season, "through_week": latest,
            "player_id": back["player_id"], "gsis_id": back["gsis_id"], "name": back["name"],
            "nfl_team": team, "injury_status": back["status"], "starter_id": starter["player_id"],
            "starter": starter["name"], "starter_status": starter["status"],
            "starter_gsis": starter["gsis_id"],
            "starter_workload": f"{starter_work:.1f}", "workload_with_starter": f"{back['beside']:.1f}",
            "shares_work": "yes" if back["beside"] >= SHARES else "",
            "games_without_starter": back["without"],
            "workload_without_starter": f"{back['alone']:.1f}" if back["without"] else "",
            "backup_share": f"{back['share']:.2f}", "takeover_workload": f"{back['work']:.1f}",
            "takeover_tds": f"{back['tds']:.2f}", "takeover_score": f"{back['score']:.1f}",
            "expected_points": f"{points(back['score']):.1f}",
            "from_main_ranking": "yes" if main_row else "",
            "next_back": after["name"] if after else "",
            "next_back_workload": f"{after['work']:.1f}" if after else "",
            "order": back["score"],
        })
    history = missed_games([row["starter_gsis"] for row in rows], season)
    for row in rows:
        total, missed = history[row.pop("starter_gsis")]
        row["missed"] = missed / total if total else 0
        row.update(starter_games=total, starter_missed=missed, starter_missed_share=f"{row['missed']:.2f}")
    rows = put_in_order(rows)
    for rank, row in enumerate(rows, 1):
        row["rank"] = rank
        del row["order"], row["missed"]
    save(DATA / f"rb_handcuffs_{season}.csv", COLUMNS, rows)

    print(f"## Handcuffs through Week {latest}\n\nSaved {len(rows)} backs.\n")
    for row in rows[:20]:
        print(f"{row['rank']}. {row['name']} (if {row['starter']} is out): {row['expected_points']} points, "
              f"starter missed {row['starter_missed']} of {row['starter_games']} games")
    if too_much:
        print(f"\nLeft out because they already do too much beside the starter: {', '.join(too_much)}.")


if __name__ == "__main__":
    main()
