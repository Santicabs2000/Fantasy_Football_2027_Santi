"""Check how close our ranks and the experts' ranks came to what players really did.

data/ranking_history_2026.csv    our ranks as they stood when each expert list came out
data/accuracy_2026.csv           one row per player per list: both ranks and his finish

The experts post a new list every Friday. Each of their lists is paired with ours
from the same day, and both are scored on the games after that day, up to the
league's championship in Week 17.

A list is "saved" if our ranks were stored before those games. For Fridays before
we had rankings, the list is "rebuilt": the same formulas, run only on games played
by then, without Santi's calls. The formulas were chosen with this season's results
in view, so a rebuilt list isn't a real prediction.

A player's finish is his rank by median weekly score. A game he missed or left hurt
doesn't count. A game he missed while healthy counts as 0. He needs to count in at
least half of his team's games. Everyone left is numbered 1, 2, 3 again in both lists
and in the finish, so an injury to one player doesn't move the others.
docs/build-guide.md explains every choice.

Run it with: python scripts/accuracy.py (after the rankings)
"""

from collections import defaultdict
from datetime import date, datetime, timedelta
from statistics import mean, median
from zoneinfo import ZoneInfo

import qb_ranking as qb
import rb_ranking as rb
import wr_ranking as wr
from rb_ranking import DATA, LAST_WEEK, MIN_GAMES, Teams, healthy_games, number, read, when
from rosters import save
from sleeper import current_season
from stats import TEAM_CODES, nflverse, regular_season
from te_ranking import TE

POSITIONS = ("RB", "WR", "QB", "TE")
MIN_SHARE = 0.5  # share of his team's games a player must count in
MIN_LIST = 20  # players a rebuilt list needs
FRESH = 6  # days our saved list can be older than the experts' list
ACTIVE = ("ACT", "INA")
NOT_HURT = (*ACTIVE, "DEV", "CUT", "")  # missing a game with one of these means he was benched
HISTORY_COLUMNS = ["season", "saved_on", "position", "rank", "player_id", "gsis_id", "name", "nfl_team"]
COLUMNS = [
    "season", "week", "list_date", "kind", "saved_on", "position", "player_id", "gsis_id", "name",
    "nfl_team", "our_list_rank", "expert_list_rank", "counted", "our_rank", "expert_rank", "finish",
    "median_points", "games_counted", "team_games",
]


def read_if_there(name):
    return read(name) if (DATA / name).exists() else []


def save_history(season, today, last_day, list_dates):
    """Add today's ranks, and drop the copies that no expert list will ever pair with."""
    name = f"ranking_history_{season}.csv"
    rows = read_if_there(name)
    if today <= last_day:
        rows = [row for row in rows if row["saved_on"] != today]
        for position in POSITIONS:
            for row in read_if_there(f"{position.lower()}_ranking_{season}.csv"):
                rows.append({**{c: row.get(c, "") for c in HISTORY_COLUMNS}, "saved_on": today, "position": position})
    saved = {row["saved_on"] for row in rows}
    # A list can arrive a day or more after its date, so the newest copies wait for it.
    keep = {copy_for(day, saved) for day in list_dates} | {
        copy for copy in saved if copy > max(list_dates) and days_before(today, FRESH) <= copy
    }
    rows = [row for row in rows if row["saved_on"] in keep]
    rows.sort(key=lambda row: (row["saved_on"], POSITIONS.index(row["position"]), int(row["rank"])))
    save(DATA / name, HISTORY_COLUMNS, rows)
    return rows


def days_before(day, days):
    return (date.fromisoformat(day) - timedelta(days=days)).isoformat()


def copy_for(day, saved):
    """The newest copy of our ranks from that day or up to six days before."""
    return max((copy for copy in saved if days_before(day, FRESH) <= copy <= day), default=None)


class Season:
    """Everything known about one season, which can be cut off at any date."""

    def __init__(self, season):
        self.season, self.before = season, str(int(season) - 1)
        self.games = read(f"player_games_{season}.csv")
        self.old_games = read(f"player_games_{self.before}.csv")
        self.by_player = defaultdict(dict)
        for game in self.games:
            self.by_player[game["gsis_id"]][int(game["week"])] = game
        self.days, self.played = {}, defaultdict(dict)
        have, unfinished = {game["game_id"] for game in self.games}, set()
        for game in regular_season(nflverse("schedules/games.csv"), "game_type"):
            if game["season"] == season:
                self.days[game["game_id"]] = game["gameday"]
                if game["home_score"] in ("", "NA") or game["game_id"] not in have:
                    unfinished.add(int(game["week"]))
        self.last_day = max(
            day for game, day in self.days.items() if int(game.split("_")[1]) == LAST_WEEK
        )
        # Finishes wait for the whole week, so nobody is ranked against half the league.
        for game in self.games:
            if game["game_id"] in self.days and int(game["week"]) not in unfinished:
                self.played[game["nfl_team"]][int(game["week"])] = self.days[game["game_id"]]
        self.flagged = [row for row in read(f"skip_games_{season}.csv") if row["reason"] != "no offensive snaps"]
        self.left_hurt = {
            (row["week"], row["gsis_id"]) for row in self.flagged
            if row["reason"] == "left hurt" and row["remove"] == "yes"
        }
        self.listed = {
            (row["gsis_id"], int(row["week"])): row["game_status"]
            for row in read(f"injury_reports_{season}.csv") if row["game_status"]
        }
        self.roster = defaultdict(dict)
        for row in nflverse(f"weekly_rosters/roster_weekly_{season}.csv"):
            # A traded player can have two rows in a week. The active one wins.
            old = self.roster[row["gsis_id"]].get(int(row["week"]))
            if not old or old[1] not in ACTIVE:
                self.roster[row["gsis_id"]][int(row["week"])] = (
                    TEAM_CODES.get(row["team"], row["team"]), row["status"]
                )
        self.advanced = {
            (row["gsis_id"], when(row)): row
            for year in (self.before, season) for row in read(f"advanced_stats_{year}.csv")
            if row["position"] == "QB"
        }
        self.scored = qb.final_scores((self.before, season))

    def skipped(self, games):
        """Games to skip, judged only against the games played so far."""
        points = defaultdict(dict)
        for game in games:
            if game["offense_snaps"] not in ("", "0"):
                points[game["gsis_id"]][game["week"]] = number(game["league_points"])
        found = {(game["week"], game["gsis_id"]) for game in games if game["offense_snaps"] == "0"}
        for row in self.flagged:
            mine = points[row["gsis_id"]]
            others = [value for week, value in mine.items() if week != row["week"]]
            if row["week"] in mine and len(others) >= 2 and mine[row["week"]] < median(others):
                found.add((row["week"], row["gsis_id"]))
        return found

    def rebuild(self, day, week, experts):
        """Our formulas on the games played before one day: {position: [player rows, best first]}."""
        games = [game for game in self.games if self.days.get(game["game_id"], "9999") < day]
        if not games:
            return {}
        skipped = self.skipped(games)
        teams = Teams(self.season, games + self.old_games)
        latest = max(int(game["week"]) for game in games)
        healthy, statuses = {}, {}
        for position in POSITIONS:
            healthy[position] = healthy_games(self.season, games, position, skipped)
        for position in POSITIONS:
            for player_id, mine in healthy[position].items():
                gsis = mine[-1]["gsis_id"]
                team, status = self.roster[gsis].get(week, ("", ""))
                hurt = "IR" if status not in NOT_HURT else self.listed.get((gsis, week), "")
                statuses[player_id] = {
                    "name": mine[-1]["name"], "nfl_team": team, "injury_status": hurt,
                    "active": status in ACTIVE,
                }

        def can_rank(player_id, position):
            now = statuses[player_id]
            return (
                now["active"] and player_id in experts[position]
                and not (now["injury_status"] == "Out" and latest + 1 >= LAST_WEEK)
            )

        scores = defaultdict(dict)
        for player_id, mine in healthy["RB"].items():
            if can_rank(player_id, "RB") and len(mine) >= MIN_GAMES:
                scores["RB"][player_id] = rb.score(mine[-rb.GAMES:], statuses[player_id]["nfl_team"], teams)[2]
        for rules in (wr.WR, TE):
            mine = healthy[rules.position]
            if sum(len(each) >= MIN_GAMES for each in mine.values()) < 2:
                continue
            middle = wr.scale(mine, games, teams, rules)
            for player_id, each in mine.items():
                if can_rank(player_id, rules.position) and len(each) >= MIN_GAMES:
                    scores[rules.position][player_id] = wr.score(wr.parts(each, teams, rules), middle, rules)
        hurt = {
            (player_id, past) for player_id, mine in healthy["QB"].items() for past in range(1, latest + 1)
            if self.listed.get((mine[-1]["gsis_id"], past)) in ("Out", "Doubtful")
            or self.roster[mine[-1]["gsis_id"]].get(past, ("", ""))[1] == "RES"
        }
        starting, targets = qb.starters(games, hurt), qb.good_targets(self.season, games, skipped)
        for player_id, mine in healthy["QB"].items():
            starts = [game for game in mine if qb.started(game, self.scored)]
            if player_id not in starting or not can_rank(player_id, "QB") or len(starts) < MIN_GAMES:
                continue
            value = qb.score([qb.game_parts(game, self.advanced, self.scored) for game in starts])
            # Reports that a teammate is done for the season weren't kept week by week.
            change = qb.teammate_change(starts, statuses[player_id]["nfl_team"], targets, statuses, latest, {})[0]
            scores["QB"][player_id] = qb.BASE + qb.PER_POINT * value + change

        return {
            position: [{
                "player_id": player_id, "gsis_id": healthy[position][player_id][-1]["gsis_id"],
                "name": statuses[player_id]["name"], "nfl_team": statuses[player_id]["nfl_team"],
            } for player_id in sorted(found, key=lambda player_id: -found[player_id])]
            for position, found in scores.items()
        }

    def result(self, player, day, week):
        """His scores after one day, and how many games his team played."""
        mine = self.by_player[player["gsis_id"]]
        team, scores, team_games = player["nfl_team"], [], 0
        for each in range(week, LAST_WEEK + 1):
            row = self.roster[player["gsis_id"]].get(each)
            team, status = row or (team, "")
            played = self.played[team].get(each)
            if not played or played <= day:
                continue
            team_games += 1
            game = mine.get(each)
            if game and game["offense_snaps"] != "0":
                if (game["week"], game["gsis_id"]) not in self.left_hurt:
                    scores.append(number(game["league_points"]))
            elif status in NOT_HURT and (player["gsis_id"], each) not in self.listed:
                scores.append(0.0)  # healthy, but he didn't play
        return scores, team_games


def compare(ours, experts, facts, day, week):
    """One row per player in both lists, with both ranks and his finish."""
    rows = []
    for rank, player in enumerate(ours, 1):
        if player["player_id"] not in experts:
            continue
        scores, team_games = facts.result(player, day, week)
        rows.append({
            **player, "our_list_rank": rank, "expert_list_rank": experts[player["player_id"]],
            "games_counted": len(scores), "team_games": team_games, "scores": scores,
            "counted": "yes" if scores and len(scores) >= MIN_SHARE * team_games else "no",
        })
    counted = [row for row in rows if row["counted"] == "yes"]
    for column, key in (
        ("our_rank", lambda row: row["our_list_rank"]),
        ("expert_rank", lambda row: row["expert_list_rank"]),
        ("finish", lambda row: (-median(row["scores"]), -mean(row["scores"]), row["player_id"])),
    ):
        for rank, row in enumerate(sorted(counted, key=key), 1):
            row[column] = rank
    for row in rows:
        scores = row.pop("scores")
        row["median_points"] = f"{median(scores):.1f}" if row["counted"] == "yes" else ""
    return rows


def main():
    season = current_season()
    if not read_if_there(f"expert_ranks_{season}.csv"):
        print("No expert ranks yet this season, so there's nothing to compare.")
        return
    today = datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    lists = defaultdict(lambda: defaultdict(dict))
    weeks = {}
    for row in read(f"expert_ranks_{season}.csv"):
        weeks[row["rank_date"]] = int(row["week"])
        if row["player_id"]:
            lists[row["rank_date"]][row["position"]][row["player_id"]] = int(row["position_rank"])
    facts, rows = Season(season), []
    history = save_history(season, today, facts.last_day, sorted(lists))
    copies = {row["saved_on"] for row in history}
    for day in sorted(lists):
        if weeks[day] > LAST_WEEK:
            continue
        copy = copy_for(day, copies)
        if copy:
            ours = {position: [row for row in history if row["saved_on"] == copy and row["position"] == position]
                    for position in POSITIONS}
        else:
            ours = facts.rebuild(day, weeks[day], lists[day])
        for position in POSITIONS:
            compared = compare(ours.get(position, []), lists[day][position], facts, day, weeks[day])
            if not copy and sum(row["counted"] == "yes" for row in compared) < MIN_LIST:
                continue  # too early in the season: almost nobody had 3 healthy games
            for row in compared:
                rows.append({
                    **row, "season": season, "week": weeks[day], "list_date": day, "position": position,
                    "kind": "saved" if copy else "rebuilt", "saved_on": copy or "",
                })
    save(DATA / f"accuracy_{season}.csv", COLUMNS, [{c: row.get(c, "") for c in COLUMNS} for row in rows])

    print(f"## How accurate the ranks were\n\nCompared {len({row['list_date'] for row in rows})} lists.\n")
    for kind in ("saved", "rebuilt"):
        mine = [row for row in rows if row["kind"] == kind]
        done = [row for row in mine if row["counted"] == "yes"]
        print(f"- {kind.capitalize()}: {len({row['list_date'] for row in mine})} lists, "
              f"{len(done)} player finishes, {len(mine) - len(done)} left out for missing too many games.")


if __name__ == "__main__":
    main()
