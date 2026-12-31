"""List running backs and receivers whose rank Santi may want to review by hand.

data/manual_reviews_2026.csv    one row per player and group

There are three groups, and docs/wr-formula.md explains the rules:

share       a bigger share of his team's work in both of his last two games
trade       a new team, with 5 or fewer healthy games there
teammate    a teammate with a real role is out for weeks or the season

A flag never moves a rank. A player Santi has already made a call on stays off.

The daily run updates everything it can read from the data, including who is on
injured reserve. News about anyone else is typed into data/teammate_news.csv by
hand, because the free data has no return dates. The script prints who to check.

Run it with: python scripts/manual_reviews.py (after rb_ranking.py and wr_ranking.py)
"""

import wr_ranking as wr
from rb_handcuffs import points as rb_points
from rb_ranking import (
    DATA, GAMES, LONG_OUT, TARGET, Teams, average, healthy_games, load, number, read,
    read_calls, score as rb_score, when,
)
from rosters import save
from sleeper import current_season

TOP = 30  # the share rule only looks at players ranked below this
SHARE = 0.20  # his share in each of his last two games must beat this
JUMP = 0.04  # and beat his earlier share by at least this
NEW_TEAM_GAMES = 5
RELEVANT = 60  # trade and teammate groups: in our top 60 or the experts'
MATE_SHARE = 0.145  # share of targets that makes a WR or TE matter
MATE_WORKLOAD = 8  # workload that makes an RB matter
MATE_GAMES = 3
BIG_CHANGE = 2  # expected points
NEWS = ("expected_return", "source_name", "source_url", "source_date")
COLUMNS = [
    "season", "through_week", "group", "order", "player_id", "gsis_id", "name", "position",
    "nfl_team", "weeks_flagged", "reason", "rank_now", "points_now", "expert_rank",
    "recent_weeks", "rank_recent", "points_recent", "big_change", "teammate",
    "teammate_status", *NEWS,
]


def played(game):
    return game["offense_snaps"] not in ("0", "0.0")


def work(game, position):
    return number(game["targets"]) if position == "WR" else load(game)


def share(games, position, teams):
    """His share of the team's targets (WR), or of its carries plus 1.9 x targets (RB)."""
    team = [teams.by_game[game["nfl_team"], when(game)] for game in games]
    whole = sum(row["targets"] if position == "WR" else row["carries"] + TARGET * row["targets"] for row in team)
    return sum(work(game, position) for game in games) / whole if whole else 0


def absent_teammates(games, statuses, news, teams):
    """Teammates with a real role who are out for weeks, with the weeks they played.

    Also returns the names of those who may be, but need a look at the news.
    """
    by_player = {}
    for game in games:
        if game["position"] in ("RB", "WR", "TE") and game["player_id"] and played(game):
            by_player.setdefault(game["player_id"], []).append(game)
    absent, check = [], []
    for player_id, his in by_player.items():
        now = statuses.get(player_id)
        his = [game for game in his if now and game["nfl_team"] == now["nfl_team"]]
        if len(his) < MATE_GAMES:
            continue
        last = max(int(game["week"]) for game in his)
        side = "RB" if his[-1]["position"] == "RB" else "WR"
        report = news.get(player_id)
        # Old news doesn't count once he has played again.
        report = report if report and last <= int(report["last_played"]) else None
        out = now["injury_status"] in LONG_OUT or (report and report["out_for_weeks"] == "yes")
        real = (average(map(load, his)) >= MATE_WORKLOAD if side == "RB"
                else share(his, "WR", teams) >= MATE_SHARE)
        if not real:
            continue
        if not out:
            missed = sum(int(week) > last for _, week in teams.weeks[now["nfl_team"]])
            if not report and (now["injury_status"] in ("Out", "Doubtful") or missed >= 2):
                check.append(now["name"])
            continue
        status = "Injured reserve" if now["injury_status"] == "IR" else now["injury_status"]
        absent.append({
            "name": now["name"], "team": now["nfl_team"], "side": side, "last": last,
            "weeks": {game["week"] for game in his}, "status": status or "Missing games",
            **{column: report[column] if report else "" for column in NEWS},
        })
    return sorted(absent, key=lambda mate: -mate["last"]), sorted(check)


def percent(value):
    return f"{value:.0%}"


def main():
    season = current_season()
    before = str(int(season) - 1)
    games = read(f"player_games_{season}.csv")
    teams = Teams(season, games + read(f"player_games_{before}.csv"))
    latest = max(int(game["week"]) for game in games)
    statuses = {row["player_id"]: row for row in read("players.csv")}
    news = {row["player_id"]: row for row in read("teammate_news.csv") if row["season"] == season}
    absent, check = absent_teammates(games, statuses, news, teams)
    ranks = read(f"expert_ranks_{season}.csv")
    newest = max(row["rank_date"] for row in ranks)
    middle = wr.scale(healthy_games(season, games, "WR"), games, teams)
    rows = []

    for position in ("RB", "WR"):
        ranking = {row["player_id"]: row for row in read(f"{position.lower()}_ranking_{season}.csv")}
        points = {player: float(row["expected_points"]) if position == "WR"
                  else rb_points(float(row["score"])) for player, row in ranking.items()}
        experts = {row["player_id"]: int(row["position_rank"]) for row in ranks
                   if row["rank_date"] == newest and row["position"] == position}
        calls = read_calls(season, statuses, position)

        for player_id, healthy in healthy_games(season, games, position).items():
            now, ours = statuses.get(player_id), ranking.get(player_id)
            healthy = [game for game in healthy if played(game)]
            if not healthy or not now or not now["nfl_team"]:
                continue
            status = now["injury_status"]
            decided = player_id in calls and not calls[player_id]["over"]
            if decided or status in LONG_OUT or status == "Out":
                continue
            team = now["nfl_team"]
            rank = int(ours["rank"]) if ours else None
            relevant = min(rank or 999, experts.get(player_id, 999)) <= RELEVANT

            def flag(group, some, reason, weeks, mates=()):
                """Add a row, with his rank and points if only some of his games counted."""
                if position == "RB":
                    some = some[-GAMES:]
                recent = None
                if len(some) > 1:
                    recent = (rb_points(rb_score(some, team, teams)[2]) if position == "RB"
                              else wr.expected_points(wr.score(wr.parts(some, teams), middle)))
                change = recent - points[player_id] if recent is not None and ours else None
                rows.append({
                    "season": season, "through_week": latest, "group": group,
                    "player_id": player_id, "gsis_id": healthy[-1]["gsis_id"], "name": now["name"],
                    "position": position, "nfl_team": team, "weeks_flagged": weeks, "reason": reason,
                    "rank_now": rank or "", "points_now": f"{points[player_id]:.1f}" if ours else "",
                    "expert_rank": experts.get(player_id, ""),
                    "recent_weeks": " ".join(game["week"] for game in some),
                    "rank_recent": "" if recent is None else 1 + sum(
                        value > recent for other, value in points.items() if other != player_id),
                    "points_recent": "" if recent is None else f"{recent:.1f}",
                    "big_change": "" if group != "teammate" else (
                        "yes" if change is None or abs(change) >= BIG_CHANGE else "no"),
                    "teammate": " / ".join(mate["name"] for mate in mates),
                    "teammate_status": " / ".join(mate["status"] for mate in mates),
                    **{column: " / ".join(mate[column] for mate in mates) for column in NEWS},
                    # Biggest rise first for shares, biggest move either way for the others.
                    "sort": (change or 0) if group == "share"
                    else abs(change) if change is not None else BIG_CHANGE - 0.01,
                })

            there = [game for game in healthy if game["nfl_team"] == team]
            last_two, earlier = healthy[-2:], healthy[:-2]
            current = healthy[-1]["nfl_team"] == team and when(healthy[-1]) == max(teams.weeks[team])
            if earlier and current and (rank is None or rank > TOP):
                lately = [share([game], position, teams) for game in last_two]
                usual = share(earlier, position, teams)
                if min(lately) > SHARE and min(lately) - usual >= JUMP:
                    what = "targets" if position == "WR" else "carries and targets"
                    flag("share", last_two, f"{percent(lately[0])} and {percent(lately[1])} of his team's "
                         f"{what} the last two games, up from {percent(usual)}",
                         " ".join(game["week"] for game in last_two))
            if not relevant:
                continue
            if there and len(there) < len(healthy) and len(there) <= NEW_TEAM_GAMES:
                flag("trade", there, f"New to {team}, with {len(there)} healthy game"
                     f"{'s' if len(there) > 1 else ''} there since Week {there[0]['week']}",
                     " ".join(game["week"] for game in there))
            # A teammate only matters if he played in some of the games that count now.
            counted = {game["week"] for game in (healthy if position == "WR" else healthy[-GAMES:])}
            mates = [mate for mate in absent if mate["team"] == team and mate["side"] == position
                     and mate["name"] != now["name"] and counted & mate["weeks"]]
            if mates:
                gone = set().union(*(mate["weeks"] for mate in mates))
                without = [game for game in there if game["week"] not in gone]
                together = [game for game in there if game["week"] in gone]
                who = "him" if len(mates) == 1 else "them"
                weeks = " and ".join(dict.fromkeys(str(mate["last"]) for mate in mates))
                reason = (f"{' and '.join(mate['name'] for mate in mates)} last played in "
                          f"Week{'s' if ' ' in weeks else ''} {weeks}; ")
                if without and together:
                    reason += (f"he gets {percent(share(without, position, teams))} of the "
                               f"{'targets' if position == 'WR' else 'carries and targets'} without {who}, "
                               f"{percent(share(together, position, teams))} with")
                else:
                    reason += f"no healthy games without {who} yet"
                flag("teammate", without, reason, latest, mates)

    groups = ["share", "trade", "teammate"]
    rows.sort(key=lambda row: (groups.index(row["group"]), -row["sort"]))
    count = dict.fromkeys(groups, 0)
    for row in rows:
        count[row["group"]] += 1
        row["order"] = count[row["group"]]
        del row["sort"]
    save(DATA / f"manual_reviews_{season}.csv", COLUMNS, rows)
    print(f"## Manual reviews through Week {latest}\n")
    print(f"Saved {len(rows)} rows: {', '.join(f'{number} {group}' for group, number in count.items())}.")
    missing = sorted({mate["name"] for mate in absent if not mate["source_url"]})
    if missing:
        print(f"\nOn a reserve list with no news typed in: {', '.join(missing)}. Their return date is blank.")
    if check:
        print(f"\nMay be out for weeks, so check the news: {', '.join(check)}.")


if __name__ == "__main__":
    main()
