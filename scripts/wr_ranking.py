"""Rank wide receivers for the rest of the season, next to the experts.

data/wr_ranking_2026.csv    one row per receiver

Score = 30% target share + 40% production + 30% team passing. Each part is
first put on the same scale: how far he is from the average relevant receiver.
docs/wr-formula.md explains every part. A receiver needs 3 healthy games to be
ranked. Receivers who can't return before the season ends are left out.

Every healthy game this season counts equally, unless Santi made a call in
data/game_calls.csv on which games count. A call never sets a rank by hand.

It only ranks the current season, because the injury
statuses it reads are today's.

Run it with: python scripts/wr_ranking.py (after the other daily scripts)
"""

from statistics import mean, stdev

from rb_ranking import (
    DATA, GAMES, LAST_WEEK, LONG_OUT, MIN_GAMES, Teams, average, healthy_games,
    number, read, read_calls, when,
)
from rosters import save
from sleeper import current_season
from stats import nflverse

WEIGHTS = {"share": 0.30, "production": 0.40, "passing": 0.30}
POOL = 48  # the average comes from this many receivers, by points per game
EXTRA_TARGETS = 50  # average targets mixed in, so a few big plays can't dominate
AVERAGE_TARGET = 1.82  # points an average target brings
BASE, PER_POINT = 12.156, 3.814  # turns a score into points in a typical game
COLUMNS = [
    "season", "through_week", "rank", "player_id", "gsis_id", "name", "nfl_team",
    "injury_status", "healthy_games", "weeks_used", "target_share", "production",
    "team_pass", "team_pass_rank", "expected_tds", "actual_tds", "score", "expected_points",
    "expert_rank", "expert_date", "gap", "your_call", "call_kind", "call_reason",
    "rank_without_call", "points_without_call",
]


def passing(rows):
    """Adjusted yards per attempt: a TD adds 20 yards, an interception costs 45."""
    rows = list(rows)
    yards = sum(
        row["passing_yards"] + 20 * row["passing_tds"] - 45 * row["passing_interceptions"]
        for row in rows
    )
    attempts = sum(row["attempts"] for row in rows)
    return yards / attempts if attempts else 0


def parts(games, teams):
    """The three parts of the score, and his touchdowns, over the games that count."""
    team = [teams.by_game[game["nfl_team"], when(game)] for game in games]
    targets = sum(number(game["targets"]) for game in games)
    share = targets / (sum(row["targets"] for row in team) or 1)
    points = sum(
        number(game["receptions"]) + 0.1 * number(game["receiving_yards"])
        + 6 * number(game["receiving_tds"])
        for game in games
    )
    per_target = (points + EXTRA_TARGETS * AVERAGE_TARGET) / (targets + EXTRA_TARGETS)
    return {
        "share": share,
        "production": targets / len(games) * per_target,
        "passing": passing(team),
        "expected_tds": average(row["passing_tds"] for row in team) * share,
        "actual_tds": average(number(game["receiving_tds"]) for game in games),
    }


def scale(by_player, games, teams):
    """Average and spread of each part among the relevant receivers.

    Relevant means the top 48 by points per game, over the season or the last 5
    healthy games. Injured ones count too, so the scale doesn't move with them.
    """
    played = {}
    for game in games:
        if game["position"] == "WR" and game["offense_snaps"] not in ("0", "0.0"):
            played.setdefault(game["player_id"], []).append(number(game["league_points"]))
    enough = [player for player, healthy in by_player.items() if len(healthy) >= MIN_GAMES]
    season = sorted(enough, key=lambda player: -average(played[player]))
    lately = sorted(enough, key=lambda player: -average(
        number(game["league_points"]) for game in by_player[player][-GAMES:]
    ))
    pool = [parts(by_player[player], teams) for player in {*season[:POOL], *lately[:POOL]}]
    return {part: (mean(row[part] for row in pool), stdev(row[part] for row in pool)) for part in WEIGHTS}


def score(values, middle):
    return sum(
        weight * (values[part] - middle[part][0]) / middle[part][1] for part, weight in WEIGHTS.items()
    )


def expected_points(value):
    """Points in a typical game, on the same footing as the RB ranking."""
    return BASE + PER_POINT * value


def games_that_count(healthy, call, last_season=()):
    """His healthy games, or the ones Santi picked, and whether the call is in force."""
    if not call or call["over"]:
        return healthy, False
    chosen = [game for game in last_season if when(game) in call["earlier"]]
    chosen += [
        game for game in healthy
        if int(game["week"]) >= call["from_week"] or when(game) in call["earlier"]
    ]
    return (chosen, True) if chosen else (healthy, False)


def main():
    season = current_season()
    before = str(int(season) - 1)
    games, old_games = read(f"player_games_{season}.csv"), read(f"player_games_{before}.csv")
    latest = max(int(game["week"]) for game in games)
    by_player = healthy_games(season, games, "WR")
    last_season = healthy_games(before, old_games, "WR")
    teams = Teams(season, games + old_games)
    middle = scale(by_player, games, teams)
    offenses = {
        team: passing(teams.by_game[team, week] for week in weeks) for team, weeks in teams.weeks.items()
    }
    statuses = {row["player_id"]: row for row in read("players.csv")}
    calls = read_calls(season, statuses, "WR")
    ranks = [row for row in read(f"expert_ranks_{season}.csv") if row["position"] == "WR"]
    newest = max(row["rank_date"] for row in ranks)
    experts = {row["player_id"]: int(row["position_rank"]) for row in ranks
               if row["rank_date"] == newest and row["player_id"]}
    rosters = nflverse(f"weekly_rosters/roster_weekly_{season}.csv")
    last = max(int(row["week"]) for row in rosters)
    active = {row["gsis_id"] for row in rosters
              if int(row["week"]) == last and row["status"] in ("ACT", "INA")}

    receivers = []
    for player_id, healthy in by_player.items():
        now = statuses.get(player_id)
        if not now or not now["nfl_team"] or player_id not in experts or len(healthy) < MIN_GAMES:
            continue
        status = now["injury_status"]
        if status in LONG_OUT or healthy[-1]["gsis_id"] not in active:
            continue
        # Once only the championship week is left, "Out" means out for the season.
        if status == "Out" and latest + 1 >= LAST_WEEK:
            continue
        call = calls.get(player_id)
        used, called = games_that_count(healthy, call, last_season[player_id])
        values = parts(used, teams)
        rivals = [value for team, value in offenses.items() if team != healthy[-1]["nfl_team"]]
        receivers.append({
            "player_id": player_id, "now": now, "healthy": healthy, "used": used, "values": values,
            "call": call if called else None, "score": score(values, middle),
            "plain": score(parts(healthy, teams), middle),
            "pass_rank": 1 + sum(value > values["passing"] for value in rivals),
        })

    for rank, man in enumerate(sorted(receivers, key=lambda man: -man["plain"]), 1):
        man["plain_rank"] = rank
    receivers.sort(key=lambda man: -man["score"])
    rows = []
    for rank, man in enumerate(receivers, 1):
        call, values, expert = man["call"], man["values"], experts[man["player_id"]]
        rows.append({
            "season": season, "through_week": latest, "rank": rank,
            "player_id": man["player_id"], "gsis_id": man["healthy"][-1]["gsis_id"],
            "name": man["now"]["name"], "nfl_team": man["now"]["nfl_team"],
            "injury_status": man["now"]["injury_status"], "healthy_games": len(man["healthy"]),
            "weeks_used": " ".join(
                game["week"] if game["season"] == season else f"{game['season']}-{game['week']}"
                for game in man["used"]
            ),
            "target_share": f"{values['share']:.3f}", "production": f"{values['production']:.2f}",
            "team_pass": f"{values['passing']:.2f}", "team_pass_rank": man["pass_rank"],
            "expected_tds": f"{values['expected_tds']:.2f}", "actual_tds": f"{values['actual_tds']:.2f}",
            "score": f"{man['score']:.2f}", "expected_points": f"{expected_points(man['score']):.1f}",
            "expert_rank": expert, "expert_date": newest, "gap": expert - rank,
            "your_call": "yes" if call else "", "call_kind": call["kind"] if call else "",
            "call_reason": call["reason"] if call else "",
            "rank_without_call": man["plain_rank"] if call else "",
            "points_without_call": f"{expected_points(man['plain']):.1f}" if call else "",
        })
    save(DATA / f"wr_ranking_{season}.csv", COLUMNS, rows)

    print(f"## WR ranking through Week {latest}\n\nSaved {len(rows)} receivers. Expert ranks from {newest}.\n")
    for row in rows:
        if row["your_call"]:
            print(f"- Your call on {row['name']}: rank {row['rank_without_call']} becomes {row['rank']}.")
    in_force = {man["player_id"] for man in receivers if man["call"]}
    for player_id in calls.keys() - in_force:
        print(f"- The call on {calls[player_id]['name']} has ended or isn't used. Its row can be deleted.")


if __name__ == "__main__":
    main()
