"""List the running backs and receivers whose points should drop when a teammate is back.

data/expected_changes_2026.csv    one row per player

It starts from the teammates, not the players. Every running back, receiver and
tight end with a real role who is hurt, or has just come back, is checked against
everyone whose ranking rests on games without him.

Running backs get a size. In past seasons a back gave up 0.38 points for every point
of the returning teammate's workload, times the share of his counted games that
teammate missed, less 1. Receivers only get "size unknown": they did drop, but by
amounts nothing we tried could predict. docs/build-guide.md explains both.

A label never changes a player's points or rank. It only covers the current season,
because the injury statuses it reads are today's.

Run it with: python scripts/expected_changes.py (after the two rankings and the
practice reports)
"""

from collections import defaultdict

from manual_reviews import MATE_GAMES, MATE_SHARE, MATE_WORKLOAD, played, share
from rb_handcuffs import points as rb_points
from rb_ranking import LAST_WEEK, Teams, average, is_out, load, number, read
from rosters import DATA, save
from sleeper import current_season

PER_WORKLOAD = 0.38  # points a back loses per point of the teammate's workload he had without him
ALWAYS = 1.0  # taken off that loss
SMALL, BIG = 3, 5  # Santi's two label sizes
WR_MISSED = 0.6  # share of a receiver's counted games the teammate missed
MIN_POINTS = 5  # the test only covered players worth at least this
JUST_BACK = 2  # games in a row he must have missed, if he has already returned
COLUMNS = [
    "season", "through_week", "player_id", "gsis_id", "name", "position", "nfl_team", "when", "label",
    "points_now", "points_then", "change", "games_counted", "games_without", "teammate_id", "teammate",
    "teammate_position", "teammate_status", "teammate_last_week", "teammate_role", "other_teammates",
]
ORDER = ["already back", "could be back", "out"]


def next_weeks(season, games):
    """Each team's next week. In a week that's under way, teams yet to play still have it ahead."""
    latest = max(int(game["week"]) for game in games)
    done = {game["nfl_team"] for game in games if int(game["week"]) == latest}
    # Teams on a bye aren't in that week's practice reports.
    playing = {row["nfl_team"] for row in read(f"practice_reports_{season}.csv") if int(row["week"]) == latest}
    return defaultdict(lambda: latest + 1, {team: latest for team in playing - done})


def returning(season, games, teams, statuses, upcoming):
    """Teammates with a real role who are out or just back, by team and position."""
    hurt = {
        (row["player_id"], int(row["week"])) for row in read(f"injury_reports_{season}.csv")
        if row["game_status"] in ("Out", "Doubtful")
    }
    practice = {}
    for row in read(f"practice_reports_{season}.csv"):
        if row["roster_status"] == "reserve list":
            hurt.add((row["player_id"], int(row["week"])))
        if int(row["week"]) == upcoming[row["nfl_team"]]:
            practice[row["player_id"]] = [row[f"practice_{day}"] for day in (1, 2, 3)]
    by_player = defaultdict(list)
    for game in games:
        if game["position"] in ("RB", "WR", "TE") and game["player_id"] and played(game):
            by_player[game["player_id"]].append(game)
    found = defaultdict(list)
    for player_id, his in by_player.items():
        now = statuses.get(player_id)
        his = [game for game in his if now and game["nfl_team"] == now["nfl_team"]]
        if len(his) < MATE_GAMES:
            continue
        team, side = now["nfl_team"], "RB" if his[-1]["position"] == "RB" else "WR"
        role = average(map(load, his)) if side == "RB" else share(his, "WR", teams)
        if role < (MATE_WORKLOAD if side == "RB" else MATE_SHARE):
            continue
        weeks = {int(game["week"]) for game in his}
        team_weeks = sorted(int(week) for _, week in teams.weeks[team])
        status, missed = now["injury_status"], [week for week in team_weeks if week > max(weeks)]
        if missed or is_out(status):
            days = practice.get(player_id, [])
            # On the field this week, or nothing holding him back. A reserve list needs the practice.
            ready = {"full", "limited"} & set(days) or (not is_out(status) and "none" not in days)
            state = "could be back" if ready else "out"
        else:
            state = "already back"
            for week in reversed(team_weeks[:-1]):
                if week in weeks or week < min(weeks):
                    break
                missed.append(week)
            if len(missed) < JUST_BACK:
                continue
        # A healthy player who was benched isn't coming back to his old role.
        if not is_out(status) and not any((player_id, week) in hurt for week in missed):
            continue
        found[team, side].append({
            "player_id": player_id, "name": now["name"], "position": his[-1]["position"], "status": status,
            "weeks": weeks, "last": max(weeks), "role": role, "state": state,
        })
    return found


def label(position, role, missed):
    """The label and, for a running back, the change in points. None if it's too small."""
    if position == "WR":
        return ("size unknown", None) if missed >= WR_MISSED else None
    change = round(ALWAYS - PER_WORKLOAD * role * missed, 1)
    if change > -SMALL:
        return None
    return "5+" if change <= -BIG else "3 to 5", change


def main():
    season = current_season()
    before = str(int(season) - 1)
    games = read(f"player_games_{season}.csv")
    teams = Teams(season, games)
    latest = max(int(game["week"]) for game in games)
    statuses = {row["player_id"]: row for row in read("players.csv")}
    upcoming = next_weeks(season, games)
    mates = returning(season, games, teams, statuses, upcoming)
    # A call can count games from last season, when the teammate may have been out too.
    last_season = {
        (game["player_id"], game["nfl_team"], int(game["week"]))
        for game in read(f"player_games_{before}.csv") if played(game)
    }
    rows = []
    for position in ("RB", "WR"):
        for ours in read(f"{position.lower()}_ranking_{season}.csv"):
            points = number(ours["expected_points"]) if position == "WR" else rb_points(number(ours["score"]))
            if points < MIN_POINTS:
                continue
            counted, team = ours["weeks_used"].split(), ours["nfl_team"]
            reasons = []
            for mate in mates[team, position]:
                if mate["player_id"] == ours["player_id"]:
                    continue
                without = sum(
                    (mate["player_id"], team, int(week.split("-")[1])) not in last_season if "-" in week
                    else int(week) not in mate["weeks"] for week in counted
                )
                result = label(position, mate["role"], without / len(counted))
                if result:
                    reasons.append((ORDER.index(mate["state"]), -mate["role"] * without, mate, without, *result))
            if not reasons:
                continue
            # The teammate who can be back first, then the one with the bigger role.
            reasons.sort(key=lambda reason: reason[:2])
            _, _, mate, without, size, change = reasons[0]
            week = upcoming[team]
            if week > LAST_WEEK or mate["state"] == "out" and week == LAST_WEEK:
                when = "next season"
            else:
                when = "no sign yet" if mate["state"] == "out" else f"Week {week}"
            rows.append({
                "season": season, "through_week": latest, "player_id": ours["player_id"],
                "gsis_id": ours["gsis_id"], "name": ours["name"], "position": position, "nfl_team": team,
                "when": when, "label": size, "points_now": f"{points:.1f}",
                "points_then": "" if change is None else f"{max(0, points + change):.1f}",
                "change": "" if change is None else f"{max(-points, change):.1f}",
                "games_counted": len(counted), "games_without": without,
                "teammate_id": mate["player_id"], "teammate": mate["name"],
                "teammate_position": mate["position"],
                "teammate_status": mate["state"] if mate["state"] != "out" else mate["status"] or "not practicing",
                "teammate_last_week": mate["last"],
                "teammate_role": f"{mate['role']:.1f}" if position == "RB" else f"{mate['role']:.3f}",
                "other_teammates": " / ".join(reason[2]["name"] for reason in reasons[1:]),
            })
    rows.sort(key=lambda row: (not row["when"].startswith("Week"), row["position"] == "WR",
                               float(row["change"] or 0), -float(row["points_now"])))
    save(DATA / f"expected_changes_{season}.csv", COLUMNS, rows)
    print(f"## Expected changes through Week {latest}\n\nSaved {len(rows)} players.\n")
    for row in rows:
        size = f"{row['points_now']} to {row['points_then']}" if row["change"] else f"{row['points_now']}, size unknown"
        print(f"- {row['name']} ({row['nfl_team']} {row['position']}), {row['when']}: {size}. "
              f"{row['teammate']} missed {row['games_without']} of the {row['games_counted']} games that count.")


if __name__ == "__main__":
    main()
