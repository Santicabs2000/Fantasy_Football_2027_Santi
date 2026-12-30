"""Split each player's points into touchdowns, 4th quarter and overtime.

data/bailout_points_2026.csv    one row per player per game, matching player_games

It only counts points. Nothing here marks a game as a bailout.

Points use the league's own scoring. The touchdown columns hold only what the
touchdowns themselves were worth, not the yards or the catch. The 4th quarter
and overtime columns hold everything he scored then, minus lost fumbles and
interceptions, so they can be negative.

Run it with: python scripts/bailout_points.py (after scripts/stats.py)
For an earlier season: python scripts/bailout_points.py 2025
"""

from collections import defaultdict

from rosters import DATA, save_season
from skip_games import read_plays, read_saved
from sleeper import LEAGUE_ID, chosen_season, fetch
from stats import SCORING, number, tidy

CLOSE = 5  # yards from the end zone
TRAILING = 9  # points behind, which is more than one score
KEYS = [
    "season", "week", "game_id", "player_id", "gsis_id", "name", "position", "nfl_team",
    "opponent", "league_points",
]
FROM_PLAYS = ["td_points_inside_5", "fourth_quarter_points", "comeback_points", "overtime_points"]
COLUMNS = [*KEYS, "td_points", *FROM_PLAYS]
OFFENSIVE_TDS = ("pass_td", "rec_td", "rush_td")
TOUCHDOWNS = [rule for rule in SCORING if rule.endswith("_td")]


def yes(text):
    return text in ("1", "1.0")


def score_play(play):
    """List what each player did on a play: (player, scoring rule, amount)."""
    passer, receiver, rusher = (
        play[f"{role}_player_id"] for role in ("passer", "receiver", "rusher")
    )
    if yes(play["two_point_attempt"]):
        if play["two_point_conv_result"] != "success":
            return []
        found = [(passer, "pass_2pt", 1), (receiver, "rec_2pt", 1)] if yes(play["pass_attempt"]) else []
        return found or [(rusher, "rush_2pt", 1)]

    scorer = play["td_player_id"]
    found = []
    if yes(play["complete_pass"]):
        found += [
            (receiver, "rec", 1), (receiver, "rec_yd", number(play["receiving_yards"])),
            (play["lateral_receiver_player_id"], "rec_yd", number(play["lateral_receiving_yards"])),
            (passer, "pass_yd", number(play["passing_yards"])),
        ]
    if yes(play["rush_attempt"]):
        found += [
            (rusher, "rush_yd", number(play["rushing_yards"])),
            (play["lateral_rusher_player_id"], "rush_yd", number(play["lateral_rushing_yards"])),
        ]
    if yes(play["interception"]):
        found.append((passer, "pass_int", 1))

    if scorer not in ("", "NA"):
        if yes(play["pass_touchdown"]):
            found += [(passer, "pass_td", 1), (scorer, "rec_td", 1)]
        elif yes(play["rush_touchdown"]):
            found.append((scorer, "rush_td", 1))
        elif scorer in (play["fumble_recovery_1_player_id"], play["fumble_recovery_2_player_id"]):
            found.append((scorer, "fum_rec_td", 1))
        else:
            found.append((scorer, "st_td", 1))

    if yes(play["fumble_lost"]):
        lost = [
            play[f"fumbled_{n}_player_id"] for n in (1, 2)
            if play[f"fumble_recovery_{n}_team"] not in ("", "NA", play[f"fumbled_{n}_team"])
        ]
        # Nobody recovers a ball lost through the end zone.
        found += [(player, "fum_lost", 1) for player in lost or [play["fumbled_1_player_id"]]]
    return found


def count_points(season, scoring):
    """Add up each player's points by game, and the parts we save."""
    totals = defaultdict(lambda: defaultdict(float))
    for play in read_plays(season):
        if play["season_type"] != "REG":
            continue
        quarter = int(number(play["qtr"]))
        behind = -number(play["score_differential"])  # his team's, before the play
        for player, rule, amount in score_play(play):
            points = scoring.get(rule, 0) * amount
            total = totals[play["game_id"], player]
            total["all"] += points
            if rule in OFFENSIVE_TDS and number(play["yardline_100"]) <= CLOSE:
                total["td_points_inside_5"] += points
            if quarter == 4:
                total["fourth_quarter_points"] += points
                if behind >= TRAILING:
                    total["comeback_points"] += points
            elif quarter > 4:
                total["overtime_points"] += points
    return totals


def main():
    scoring = fetch(f"league/{LEAGUE_ID}")["scoring_settings"]
    season = chosen_season()
    games = read_saved(f"player_games_{season}.csv")
    totals = count_points(season, scoring)
    played = {game for game, _ in totals}

    rows, different = [], []
    for game in games:
        total = totals.get((game["game_id"], game["gsis_id"]), {})
        known = game["game_id"] in played
        rows.append({
            **{column: game[column] for column in KEYS},
            "td_points": tidy(sum(scoring.get(r, 0) * number(game[SCORING[r]]) for r in TOUCHDOWNS)),
            **{c: tidy(total.get(c, 0) + 0.0) if known else "" for c in FROM_PLAYS},
        })
        if known and abs(total.get("all", 0) - number(game["league_points"])) > 0.05:
            different.append((game["week"], game["name"], round(total.get("all", 0), 2), game["league_points"]))
    save_season(DATA / f"bailout_points_{season}.csv", COLUMNS, rows)

    print(f"Saved {len(rows)} player games.")
    print(f"Points check: {len(rows) - len(different)} of {len(rows)} add up to the player's real points.")
    for line in different[:15]:
        print(f"- week {line[0]}, {line[1]}: {line[2]} from plays, {line[3]} in the box score")


if __name__ == "__main__":
    main()
