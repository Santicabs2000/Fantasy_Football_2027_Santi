"""Rank starting quarterbacks for the rest of the season, next to the experts.

data/qb_ranking_2026.csv    one row per starting quarterback

Score = 40% passing points + 40% running points + 20% points his NFL team scores,
per healthy start. Touchdowns count half as scored, half as expected. Each part has
eight average games mixed in, so a few hot starts can't carry anyone.

Points then come off for good receivers and tight ends who are out now: 4 for two or
more, and 1 for one who is done for the season. docs/qb-formula.md explains it all.

Every healthy start this season counts equally, unless Santi made a call in
data/game_calls.csv on which games count. A call never sets a rank by hand.

It only ranks the current season, because the injury statuses it reads are today's.

Run it with: python scripts/qb_ranking.py (after the other daily scripts)
"""

from collections import defaultdict

from rb_ranking import (
    DATA, LAST_WEEK, LONG_OUT, MIN_GAMES, average, healthy_games, is_out, number, read, read_calls, when,
)
from rosters import save
from sleeper import current_season
from stats import TEAM_CODES, nflverse, regular_season
from wr_ranking import games_that_count

WEIGHTS = {"passing": 0.40, "running": 0.40, "team_points": 0.20}
AVERAGE_GAMES = 8  # average games mixed in
AVERAGE_GAME = {"passing": 13.0, "running": 2.5, "team_points": 23.0}
# The average and spread of each part among relevant quarterbacks, 2020 to 2026.
MIDDLE = {"passing": (14.321, 1.500), "running": (2.757, 1.223), "team_points": (23.669, 2.076)}
BASE, PER_POINT = 17.848, 3.835  # turns a score into points in a typical game
START = 0.5  # share of the snaps that makes a game a start
GOOD = 14  # points a game that make a receiver or tight end a good one
TWO_OUT, ONE_DONE = 4, 1  # points off
COLUMNS = [
    "season", "through_week", "rank", "player_id", "gsis_id", "name", "nfl_team",
    "injury_status", "healthy_starts", "weeks_used", "passing_points", "running_points",
    "team_points", "passing_tds", "expected_passing_tds", "rushing_tds", "expected_rushing_tds",
    "score", "points_before_injuries", "teammates_out", "teammate_change", "expected_points",
    "expert_rank", "expert_date", "gap", "your_call", "call_kind", "call_reason",
    "rank_without_call", "points_without_call",
]


def half(actual, expected):
    return (number(actual) + number(expected)) / 2


def game_parts(game, advanced, scored):
    """One game's passing points, running points and team points."""
    extra = advanced.get((game["gsis_id"], when(game)), {})
    return {
        "passing": 0.04 * number(game["passing_yards"]) - number(game["passing_interceptions"])
        + 4 * half(game["passing_tds"], extra.get("exp_passing_tds")),
        "running": 0.1 * number(game["rushing_yards"])
        + 6 * half(game["rushing_tds"], extra.get("exp_rushing_tds")),
        "team_points": scored[game["nfl_team"], when(game)],
    }


def score(parts):
    """How far he is from the average relevant quarterback, with average games mixed in."""
    total = 0
    for part, weight in WEIGHTS.items():
        whole = sum(row[part] for row in parts) + AVERAGE_GAMES * AVERAGE_GAME[part]
        middle, spread = MIDDLE[part]
        total += weight * (whole / (len(parts) + AVERAGE_GAMES) - middle) / spread
    return total


def good_targets(season, games, skipped=None):
    """Every receiver and tight end with 14+ points a game for a team, by team."""
    found = defaultdict(list)
    played = defaultdict(set)
    for game in games:
        if game["position"] in ("WR", "TE") and number(game["offense_snaps"]):
            played[game["player_id"], game["nfl_team"]].add(when(game))
    for position in ("WR", "TE"):
        for player_id, healthy in healthy_games(season, games, position, skipped).items():
            by_team = defaultdict(list)
            for game in healthy:
                if when(game) in played[player_id, game["nfl_team"]]:
                    by_team[game["nfl_team"]].append(number(game["league_points"]))
            for team, points in by_team.items():
                if len(points) >= MIN_GAMES and average(points) >= GOOD:
                    found[team].append({"player_id": player_id, "weeks": played[player_id, team]})
    return found


def done_for_season(mate, status, latest, news):
    """Ruled out with only the championship week left, or reported out for the season."""
    if not is_out(status):
        return False
    if latest + 1 >= LAST_WEEK:
        return True
    report = news.get(mate["player_id"])
    last_played = max(week for _, week in mate["weeks"])
    return bool(
        report and report["out_for_weeks"] == "yes" and last_played <= int(report["last_played"])
        and "season" in report["expected_return"].lower()
    )


def teammate_change(used, team, targets, statuses, latest, news):
    """Points for good targets who are out, crediting games he already played without them."""
    mates = [
        mate for mate in targets[team]
        if mate["player_id"] in statuses and statuses[mate["player_id"]]["nfl_team"] == team
    ]
    out = [mate for mate in mates if is_out(statuses[mate["player_id"]]["injury_status"])]
    one_done = len(out) == 1 and done_for_season(
        out[0], statuses[out[0]["player_id"]]["injury_status"], latest, news
    )
    credit = 0
    for game in used:
        if game["nfl_team"] != team:
            continue
        # A teammate only counts as missing once he has played for the team.
        missing = sum(
            when(game) not in mate["weeks"] and min(mate["weeks"]) < when(game) for mate in mates
        )
        credit += TWO_OUT if missing >= 2 else ONE_DONE if missing and one_done else 0
    off = TWO_OUT if len(out) >= 2 else ONE_DONE if one_done else 0
    return credit / (len(used) + AVERAGE_GAMES) - off, [
        statuses[mate["player_id"]]["name"] for mate in out
    ]


def starters(games, hurt):
    """Who started each team's last game. A starter who only missed games hurt still counts."""
    by_team = defaultdict(lambda: defaultdict(list))
    for game in games:
        if game["position"] == "QB":
            by_team[game["nfl_team"]][int(game["week"])].append(game)
    found = set()
    for weeks in by_team.values():
        threw = [
            (week, max(weeks[week], key=lambda game: number(game["attempts"]))["player_id"])
            for week in sorted(weeks, reverse=True)
        ]
        found.add(threw[0][1])
        for player_id in {player for _, player in threw}:
            for week, starter in threw:
                if starter == player_id:
                    found.add(player_id)
                if starter == player_id or (player_id, week) not in hurt:
                    break
    return found


def final_scores(seasons):
    """Points each NFL team scored in each finished game."""
    scored = {}
    for game in regular_season(nflverse("schedules/games.csv"), "game_type"):
        if game["season"] in seasons and game["home_score"] not in ("", "NA"):
            for side in ("home", "away"):
                team = TEAM_CODES.get(game[f"{side}_team"], game[f"{side}_team"])
                scored[team, when(game)] = number(game[f"{side}_score"])
    return scored


def started(game, scored):
    return number(game["offense_snap_pct"]) >= START and (game["nfl_team"], when(game)) in scored


def main():
    season = current_season()
    before = str(int(season) - 1)
    games, old_games = read(f"player_games_{season}.csv"), read(f"player_games_{before}.csv")
    latest = max(int(game["week"]) for game in games)
    advanced = {
        (row["gsis_id"], when(row)): row
        for year in (before, season) for row in read(f"advanced_stats_{year}.csv")
        if row["position"] == "QB"
    }
    scored = final_scores((before, season))

    def starts(year, rows):
        """His healthy starts. A game waits until its snap counts and final score are in."""
        return defaultdict(list, {
            player_id: [game for game in healthy if started(game, scored)]
            for player_id, healthy in healthy_games(year, rows, "QB").items()
        })

    by_player, last_season = starts(season, games), starts(before, old_games)
    targets = good_targets(season, games)
    statuses = {row["player_id"]: row for row in read("players.csv")}
    calls = read_calls(season, statuses, "QB")
    news = {row["player_id"]: row for row in read("teammate_news.csv") if row["season"] == season}
    hurt = {
        (row["player_id"], int(row["week"])) for row in read(f"injury_reports_{season}.csv")
        if row["game_status"] in ("Out", "Doubtful")
    } | {
        (row["player_id"], int(row["week"])) for row in read(f"practice_reports_{season}.csv")
        if row["roster_status"] == "reserve list"
    }
    starting = starters(games, hurt)
    ranks = [row for row in read(f"expert_ranks_{season}.csv") if row["position"] == "QB"]
    newest = max(row["rank_date"] for row in ranks)
    experts = {row["player_id"]: int(row["position_rank"]) for row in ranks
               if row["rank_date"] == newest and row["player_id"]}
    rosters = nflverse(f"weekly_rosters/roster_weekly_{season}.csv")
    last = max(int(row["week"]) for row in rosters)
    active = {row["gsis_id"] for row in rosters
              if int(row["week"]) == last and row["status"] in ("ACT", "INA")}

    quarterbacks, too_few = [], []
    for player_id, healthy in by_player.items():
        now = statuses.get(player_id)
        if not healthy or not now or not now["nfl_team"] or player_id not in starting or player_id not in experts:
            continue
        status = now["injury_status"]
        if status in LONG_OUT or healthy[-1]["gsis_id"] not in active:
            continue
        # Once only the championship week is left, "Out" means out for the season.
        if status == "Out" and latest + 1 >= LAST_WEEK:
            continue
        if len(healthy) < MIN_GAMES:
            too_few.append(now["name"])
            continue
        call = calls.get(player_id)
        used, called = games_that_count(healthy, call, last_season[player_id])

        def points(chosen):
            parts = [game_parts(game, advanced, scored) for game in chosen]
            value = score(parts)
            change, out = teammate_change(chosen, now["nfl_team"], targets, statuses, latest, news)
            return parts, value, BASE + PER_POINT * value, change, out

        parts, value, points_before, change, out = points(used)
        plain = points(healthy)
        quarterbacks.append({
            "player_id": player_id, "now": now, "healthy": healthy, "used": used,
            "call": call if called else None, "parts": parts, "score": value, "before": points_before,
            "change": change, "out": out, "points": points_before + change, "plain": plain[2] + plain[3],
        })

    for rank, man in enumerate(sorted(quarterbacks, key=lambda man: -man["plain"]), 1):
        man["plain_rank"] = rank
    quarterbacks.sort(key=lambda man: -man["points"])
    rows = []
    for rank, man in enumerate(quarterbacks, 1):
        call, used, expert = man["call"], man["used"], experts[man["player_id"]]
        extra = [advanced.get((game["gsis_id"], when(game)), {}) for game in used]
        rows.append({
            "season": season, "through_week": latest, "rank": rank,
            "player_id": man["player_id"], "gsis_id": man["healthy"][-1]["gsis_id"],
            "name": man["now"]["name"], "nfl_team": man["now"]["nfl_team"],
            "injury_status": man["now"]["injury_status"], "healthy_starts": len(man["healthy"]),
            "weeks_used": " ".join(
                game["week"] if game["season"] == season else f"{game['season']}-{game['week']}"
                for game in used
            ),
            "passing_points": f"{average(row['passing'] for row in man['parts']):.1f}",
            "running_points": f"{average(row['running'] for row in man['parts']):.1f}",
            "team_points": f"{average(row['team_points'] for row in man['parts']):.1f}",
            "passing_tds": f"{average(number(game['passing_tds']) for game in used):.2f}",
            "expected_passing_tds": f"{average(number(row.get('exp_passing_tds')) for row in extra):.2f}",
            "rushing_tds": f"{average(number(game['rushing_tds']) for game in used):.2f}",
            "expected_rushing_tds": f"{average(number(row.get('exp_rushing_tds')) for row in extra):.2f}",
            "score": f"{man['score']:.2f}", "points_before_injuries": f"{man['before']:.1f}",
            "teammates_out": "; ".join(man["out"]), "teammate_change": f"{man['change'] + 0:.1f}",
            "expected_points": f"{man['points']:.1f}",
            "expert_rank": expert, "expert_date": newest, "gap": expert - rank,
            "your_call": "yes" if call else "", "call_kind": call["kind"] if call else "",
            "call_reason": call["reason"] if call else "",
            "rank_without_call": man["plain_rank"] if call else "",
            "points_without_call": f"{man['plain']:.1f}" if call else "",
        })
    save(DATA / f"qb_ranking_{season}.csv", COLUMNS, rows)

    print(f"## QB ranking through Week {latest}\n\nSaved {len(rows)} quarterbacks. Expert ranks from {newest}.\n")
    for row in rows:
        if row["teammates_out"]:
            print(f"- {row['name']} is without {row['teammates_out']}: {row['teammate_change']} points.")
        if row["your_call"]:
            print(f"- Your call on {row['name']}: rank {row['rank_without_call']} becomes {row['rank']}.")
    if too_few:
        print(f"- Left out with fewer than {MIN_GAMES} healthy starts: {', '.join(sorted(too_few))}.")
    in_force = {man["player_id"] for man in quarterbacks if man["call"]}
    for player_id in calls.keys() - in_force:
        print(f"- The call on {calls[player_id]['name']} has ended or isn't used. Its row can be deleted.")


if __name__ == "__main__":
    main()
