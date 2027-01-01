"""Rank running backs for the rest of the season, next to the experts.

data/rb_ranking_2026.csv    one row per back

Score = workload + 10 x expected touchdowns, per game. docs/rb-formula.md
explains every part. A back needs 3 healthy games to be ranked, unless Santi
made a call on him. Backs who can't return before the season ends are left out.

Every back is judged on his last 5 healthy games, unless Santi made a call in
data/game_calls.csv for a compelling reason. The script also prints backs who may
be worth a call. It never makes one itself.

It only ranks the current season, because the injury statuses it reads are
today's.

Run it with: python scripts/rb_ranking.py (after the other daily scripts)
"""

import csv
from collections import defaultdict

from rosters import DATA, save
from sleeper import current_season
from stats import nflverse

GAMES = 5  # healthy games that count
LAST_WEEK = 17  # the league's championship
MIN_GAMES = 3  # healthy games needed to be ranked
TARGET = 1.9  # carries that one target is worth
TOUCHDOWN = 10  # carries that one expected touchdown is worth
BIG_CHANGE = 8  # workload change worth a look
REAL_ROLE = 8  # workload that makes a teammate's absence matter
MATE_CHANGE = 4  # workload gap, with and without that teammate, worth a look
LOOK_AT = 50  # only suggest backs we or the experts rank this high
KINDS = {"situation change", "eyeball test"}  # the reasons a call can have
LONG_OUT = {"IR", "PUP", "NFI", "Sus", "SUS"}  # left out of the ranking
TEAM_STATS = (
    "carries", "targets", "rushing_tds", "receiving_tds",
    "attempts", "passing_yards", "passing_tds", "passing_interceptions",
)
COLUMNS = [
    "season", "through_week", "rank", "player_id", "gsis_id", "name", "nfl_team",
    "injury_status", "healthy_games", "weeks_used", "workload", "expected_tds", "score",
    "expert_rank", "expert_date", "gap", "your_call", "call_kind", "call_reason", "score_without_call",
    "rank_without_call",
]


def read(name):
    with (DATA / name).open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def number(value):
    return float(value or 0)


def load(game):
    return number(game["carries"]) + TARGET * number(game["targets"])


def average(values):
    values = list(values)
    return sum(values) / len(values) if values else 0


def read_calls(season, statuses, position="RB"):
    """Santi's calls for one position this season. Stops if a row doesn't make sense."""
    calls = {}
    for row in read("game_calls.csv"):
        if row["season"] != season:
            continue
        if row["player_id"] not in statuses:
            raise SystemExit(f"{row['name']}'s call has a player_id that isn't on the player list.")
        if position not in statuses[row["player_id"]]["position"].split("/"):
            continue
        who, mate = row["name"], row["while_out"]
        if row["kind"] not in KINDS:
            raise SystemExit(f"{who}'s call needs a kind: {' or '.join(sorted(KINDS))}.")
        if not row["reason"].strip():
            raise SystemExit(f"{who}'s call needs a reason.")
        if not row["from_week"]:
            raise SystemExit(f"{who}'s call needs a from_week.")
        if row["player_id"] in calls:
            raise SystemExit(f"{who} has two calls. Keep one.")
        if mate and mate not in statuses:
            raise SystemExit(f"{who}'s call waits on player {mate}, who isn't on the player list.")
        row["from_week"] = int(row["from_week"])
        row["earlier"] = {(season, int(week)) for week in row["earlier_weeks"].split()}
        row["earlier"] |= {(str(int(season) - 1), int(week)) for week in row["last_season_weeks"].split()}
        # A teammate who was released or traded isn't coming back.
        row["over"] = (
            bool(mate) and row["player_id"] in statuses
            and statuses[mate]["nfl_team"] == statuses[row["player_id"]]["nfl_team"]
            and not is_out(statuses[mate]["injury_status"])
        )
        calls[row["player_id"]] = row
    return calls


def is_out(status):
    return status == "Out" or status in LONG_OUT


def when(game):
    return game["season"], int(game["week"])


def games_for(healthy, call, last_season=()):
    """The games that count, and whether the call is still in force."""
    usual = healthy[-GAMES:]
    if not call or call["over"]:
        return usual, False
    since = [game for game in healthy if int(game["week"]) >= call["from_week"]]
    if len(since) >= GAMES:
        return usual, False
    earlier = [game for game in [*last_season, *healthy] if when(game) in call["earlier"]]
    chosen = sorted(earlier + since, key=when)[-GAMES:]
    return (chosen, True) if chosen else (usual, False)


class Teams:
    """What each team did, from every QB, RB, WR and TE."""

    def __init__(self, season, games):
        self.season = season  # team scoring only looks at this one
        self.by_game = defaultdict(lambda: defaultdict(float))
        self.weeks = defaultdict(set)
        for game in games:
            team = game["nfl_team"]
            if game["season"] == season:
                self.weeks[team].add(when(game))
            for column in TEAM_STATS:
                self.by_game[team, when(game)][column] += number(game[column])

    def per_game(self, team, column):
        return average(self.by_game[team, week][column] for week in self.weeks[team])

    def share(self, games, column):
        whole = sum(self.by_game[game["nfl_team"], when(game)][column] for game in games)
        return sum(number(game[column]) for game in games) / whole if whole else 0


def score(games, team, teams):
    workload = average(load(game) for game in games)
    touchdowns = (
        teams.per_game(team, "rushing_tds") * teams.share(games, "carries")
        + teams.per_game(team, "receiving_tds") * teams.share(games, "targets")
    )
    return workload, touchdowns, workload + TOUCHDOWN * touchdowns


def worth_a_look(backs, teams):
    """Backs whose last 5 games may not show their role now. Santi decides."""
    notes = []
    for back in backs:
        window = back["healthy"][-GAMES:]
        if back["called"] or len(back["healthy"]) < GAMES or min(back["rank"], back["expert"]) > LOOK_AT:
            continue
        before = average(load(game) for game in window[:-2])
        lately = average(load(game) for game in window[-2:])
        if abs(lately - before) >= BIG_CHANGE:
            notes.append((back, f"workload {lately:.1f} in his last 2 games, {before:.1f} in the 3 before"))
        for mate in back["mates_out"]:
            played = {int(game["week"]): load(game) for game in mate["healthy"]}
            shared = [int(game["week"]) for game in window if int(game["week"]) in played]
            if not shared or average(played.values()) < REAL_ROLE:
                continue
            without = [
                game for game in back["healthy"]
                if game["nfl_team"] == back["team"] and int(game["week"]) not in played
            ]
            alone, usual = average(map(load, without)), average(map(load, window))
            if without and abs(alone - usual) >= MATE_CHANGE:
                weeks = " ".join(game["week"] for game in without)
                notes.append((back, (
                    f"{mate['name']} is {mate['status']} but played in {len(shared)} of his last 5; "
                    f"workload {alone:.1f} without him (weeks {weeks}), {usual:.1f} in his last 5"
                )))
    return notes


def healthy_games(season, games, position="RB", skipped=None):
    """Each player's healthy games at one position in one season, oldest first."""
    if skipped is None:
        skipped = {
            (row["week"], row["gsis_id"]) for row in read(f"skip_games_{season}.csv")
            if row["remove"] == "yes"
        }
    backs = defaultdict(list)
    for game in sorted(games, key=when):
        if game["position"] == position and game["player_id"] and (game["week"], game["gsis_id"]) not in skipped:
            backs[game["player_id"]].append(game)
    return backs


def main():
    season = current_season()
    before = str(int(season) - 1)
    games, old_games = read(f"player_games_{season}.csv"), read(f"player_games_{before}.csv")
    latest = max(int(game["week"]) for game in games)
    by_back, last_season = healthy_games(season, games), healthy_games(before, old_games)
    teams = Teams(season, games + old_games)
    statuses = {row["player_id"]: row for row in read("players.csv")}
    calls = read_calls(season, statuses)
    ranks = [row for row in read(f"expert_ranks_{season}.csv") if row["position"] == "RB"]
    newest = max(row["rank_date"] for row in ranks)
    experts = {row["player_id"]: int(row["position_rank"]) for row in ranks
               if row["rank_date"] == newest and row["player_id"]}
    rosters = nflverse(f"weekly_rosters/roster_weekly_{season}.csv")
    last = max(int(row["week"]) for row in rosters)
    active = {row["gsis_id"] for row in rosters
              if int(row["week"]) == last and row["status"] in ("ACT", "INA")}

    everyone = []
    for player_id, healthy in by_back.items():
        now = statuses.get(player_id)
        if not now or not now["nfl_team"]:
            continue
        everyone.append({
            "player_id": player_id, "gsis_id": healthy[-1]["gsis_id"], "name": now["name"],
            "team": now["nfl_team"], "status": now["injury_status"], "healthy": healthy,
        })
    backs, too_few, done = [], [], []
    for back in everyone:
        if back["status"] in LONG_OUT or back["gsis_id"] not in active or back["player_id"] not in experts:
            continue
        # Once only the championship week is left, "Out" means out for the season.
        if back["status"] == "Out" and latest + 1 >= LAST_WEEK:
            done.append(back["name"])
            continue
        call = calls.get(back["player_id"])
        used, back["called"] = games_for(back["healthy"], call, last_season[back["player_id"]])
        if len(back["healthy"]) < MIN_GAMES and not back["called"]:
            too_few.append(back["name"])
            continue
        back["used"] = used
        back["kind"] = call["kind"] if back["called"] else ""
        back["reason"] = call["reason"] if back["called"] else ""
        back["workload"], back["tds"], back["score"] = score(used, back["team"], teams)
        back["plain"] = score(back["healthy"][-GAMES:], back["team"], teams)[2]
        back["mates_out"] = [
            mate for mate in everyone
            if mate["team"] == back["team"] and mate is not back
            and is_out(mate["status"])
        ]
        backs.append(back)

    for rank, back in enumerate(sorted(backs, key=lambda back: -back["plain"]), 1):
        back["plain_rank"] = rank
    backs.sort(key=lambda back: -back["score"])
    rows = []
    for rank, back in enumerate(backs, 1):
        back["rank"] = rank
        back["expert"] = expert = experts[back["player_id"]]
        rows.append({
            "season": season, "through_week": latest, "rank": rank,
            "player_id": back["player_id"], "gsis_id": back["gsis_id"], "name": back["name"],
            "nfl_team": back["team"], "injury_status": back["status"],
            "healthy_games": len(back["healthy"]),
            "weeks_used": " ".join(
                game["week"] if game["season"] == season else f"{game['season']}-{game['week']}"
                for game in back["used"]
            ),
            "workload": f"{back['workload']:.1f}", "expected_tds": f"{back['tds']:.2f}",
            "score": f"{back['score']:.1f}", "expert_rank": expert, "expert_date": newest,
            "gap": expert - rank, "your_call": "yes" if back["called"] else "",
            "call_kind": back["kind"], "call_reason": back["reason"],
            "score_without_call": f"{back['plain']:.1f}" if back["called"] else "",
            "rank_without_call": back["plain_rank"] if back["called"] else "",
        })
    save(DATA / f"rb_ranking_{season}.csv", COLUMNS, rows)

    print(f"## RB ranking through Week {latest}\n\nSaved {len(rows)} backs. Expert ranks from {newest}.\n")
    for back in backs:
        if back["called"]:
            print(f"- Your call on {back['name']}: {back['plain']:.1f} (rank {back['plain_rank']}) "
                  f"becomes {back['score']:.1f} (rank {back['rank']}).")
    if done:
        print(f"- Left out because they can't return this season: {', '.join(sorted(done))}.")
    if too_few:
        print(f"- Left out with fewer than {MIN_GAMES} healthy games: {', '.join(sorted(too_few))}.")
    in_force = {back["player_id"] for back in backs if back["called"]}
    for player_id in calls.keys() - in_force:
        print(f"- The call on {calls[player_id]['name']} has ended or isn't used. Its row can be deleted.")
    print("\n### Worth a look\n\nA call needs a compelling reason. These numbers alone aren't one.\n")
    for back, text in worth_a_look(backs, teams):
        print(f"- {back['name']} (rank {back['rank']}, experts {back['expert']}): {text}")


if __name__ == "__main__":
    main()
