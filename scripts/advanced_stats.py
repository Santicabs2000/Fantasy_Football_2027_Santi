"""Save every advanced stat the free sources offer, to choose from later.

data/advanced_stats_2026.csv     one row per player per game, matching player_games
data/next_gen_season_2026.csv    one row per player, NFL tracking averages so far

Column names start with where the number comes from:
  pfr_  Pro Football Reference      ngs_  NFL Next Gen Stats (player tracking)
  ftn_  FTN, people charting games  qbr_  ESPN
  exp_  ffopportunity, what an average player would do with the same chances
Columns without one of those come from nflverse's box scores and play-by-play.

A blank means the source has nothing for that player and game, or hasn't
published it yet. A 0 means it was counted and there were none.

Run it with: python scripts/advanced_stats.py (after scripts/stats.py)
For an earlier season: python scripts/advanced_stats.py 2025
"""

import csv
import gzip
import io
import urllib.error
import urllib.request
from collections import defaultdict

from rosters import DATA, POSITIONS, save, save_season
from skip_games import read_plays, read_saved
from sleeper import LEAGUE_ID, chosen_season, fetch
from stats import NFLVERSE, TEAM_CODES, nflverse, number, tidy

OPPORTUNITY = "https://github.com/ffverse/ffopportunity/releases/download/latest-data"
KEYS = [
    "season", "week", "game_id", "player_id", "gsis_id", "name", "position", "nfl_team", "opponent",
]

# nflverse box scores. Counts are 0 when a player did nothing; rates are blank.
BOX_COUNTS = [
    "receiving_first_downs", "receiving_epa", "receiving_10", "receiving_16", "receiving_20",
    "receiving_40", "receiving_fumbles", "rushing_first_downs", "rushing_epa", "rushing_10",
    "rushing_12", "rushing_20", "rushing_40", "rushing_fumbles", "passing_air_yards",
    "passing_yards_after_catch", "passing_first_downs", "passing_epa", "passing_10", "passing_16",
    "passing_20", "passing_40", "sack_yards_lost", "sack_fumbles", "fumbles_total", "penalties",
]
BOX_RATES = ["racr", "wopr", "passing_cpoe", "pacr"]

# Counted here from the play-by-play.
PLAY_COUNTS = [
    "deep_targets", "targets_behind_line", "successful_targets", "yards_after_catch_over_expected",
    "successful_carries", "stuffed_carries", "dropbacks", "successful_dropbacks", "scrambles",
    "deep_attempts", "hits_taken",
]
DEEP = 20  # yards downfield
# Chances close to the end zone, by how many yards away the play started.
ZONES = (20, 10, 5)
CLOSE_COUNTS = [f"inside_{yards}_{kind}" for kind in ("carries", "targets", "attempts") for yards in ZONES]
CLOSE_COUNTS.append("end_zone_targets")
CLOSE_TDS = [f"inside_{yards}_{kind}_tds" for kind in ("rushing", "receiving") for yards in ZONES]
# The whole team's count in that game, to work out his share.
TEAM_COUNTS = [f"team_{c}" for c in CLOSE_COUNTS if not c.endswith("attempts")]

# FTN charts each play. Counted here for each player.
FTN_FLAGS = {  # plays charted: {our column: FTN's column}
    "ftn_targets": {
        "ftn_catchable_targets": "is_catchable_ball", "ftn_contested_targets": "is_contested_ball",
        "ftn_drops": "is_drop", "ftn_created_catches": "is_created_reception",
        "ftn_screen_targets": "is_screen_pass", "ftn_play_action_targets": "is_play_action",
        "ftn_motion_targets": "is_motion",
    },
    "ftn_carries": {
        "ftn_motion_carries": "is_motion", "ftn_rpo_carries": "is_rpo",
        "ftn_no_huddle_carries": "is_no_huddle",
    },
    "ftn_dropbacks": {
        "ftn_catchable_passes": "is_catchable_ball", "ftn_dropped_passes": "is_drop",
        "ftn_interception_worthy": "is_interception_worthy", "ftn_throwaways": "is_throw_away",
        "ftn_out_of_pocket": "is_qb_out_of_pocket", "ftn_play_action_dropbacks": "is_play_action",
        "ftn_screen_dropbacks": "is_screen_pass", "ftn_rpo_dropbacks": "is_rpo",
        "ftn_no_huddle_dropbacks": "is_no_huddle", "ftn_sacks_his_fault": "is_qb_fault_sack",
    },
}
FTN_COLUMNS = [
    "ftn_targets", *FTN_FLAGS["ftn_targets"], "ftn_contested_catches", "ftn_first_read_targets",
    "ftn_carries", *FTN_FLAGS["ftn_carries"], "ftn_box_defenders_faced", "ftn_stacked_box_carries",
    "ftn_dropbacks", *FTN_FLAGS["ftn_dropbacks"], "ftn_first_read_passes", "ftn_blitzed_dropbacks",
]
STACKED_BOX = 8
NFLVERSE_CODES = {ours: theirs for theirs, ours in TEAM_CODES.items()}
FTN_START = 2022  # the first season FTN charted

PFR = {  # file: {our column: their column}
    "rec": {
        "pfr_drops": "receiving_drop", "pfr_drop_pct": "receiving_drop_pct",
        "pfr_receiving_broken_tackles": "receiving_broken_tackles",
        "pfr_interceptions_when_targeted": "receiving_int",
        "pfr_rating_when_targeted": "receiving_rat",
    },
    "rush": {
        "pfr_rushing_broken_tackles": "rushing_broken_tackles",
        "pfr_yards_before_contact": "rushing_yards_before_contact",
        "pfr_yards_before_contact_avg": "rushing_yards_before_contact_avg",
        "pfr_yards_after_contact": "rushing_yards_after_contact",
        "pfr_yards_after_contact_avg": "rushing_yards_after_contact_avg",
    },
    "pass": {
        "pfr_dropped_passes": "passing_drops", "pfr_dropped_pass_pct": "passing_drop_pct",
        "pfr_bad_throws": "passing_bad_throws", "pfr_bad_throw_pct": "passing_bad_throw_pct",
        "pfr_times_blitzed": "times_blitzed", "pfr_times_hurried": "times_hurried",
        "pfr_times_hit": "times_hit", "pfr_times_pressured": "times_pressured",
        "pfr_times_pressured_pct": "times_pressured_pct",
    },
}
NEXT_GEN = {
    "receiving": {
        "ngs_separation": "avg_separation", "ngs_cushion": "avg_cushion",
        "ngs_target_depth": "avg_intended_air_yards",
        "ngs_team_air_yards_pct": "percent_share_of_intended_air_yards",
        "ngs_catch_pct": "catch_percentage", "ngs_yac": "avg_yac",
        "ngs_expected_yac": "avg_expected_yac", "ngs_yac_over_expected": "avg_yac_above_expectation",
    },
    "rushing": {
        "ngs_rush_efficiency": "efficiency",
        "ngs_stacked_box_pct": "percent_attempts_gte_eight_defenders",
        "ngs_time_behind_line": "avg_time_to_los",
        "ngs_expected_rush_yards": "expected_rush_yards",
        "ngs_rush_yards_over_expected": "rush_yards_over_expected",
        "ngs_rush_yards_over_expected_per_carry": "rush_yards_over_expected_per_att",
        "ngs_carries_over_expected_pct": "rush_pct_over_expected",
    },
    "passing": {
        "ngs_time_to_throw": "avg_time_to_throw", "ngs_completed_air_yards": "avg_completed_air_yards",
        "ngs_intended_air_yards": "avg_intended_air_yards",
        "ngs_air_yards_differential": "avg_air_yards_differential",
        "ngs_tight_window_pct": "aggressiveness",
        "ngs_air_yards_to_sticks": "avg_air_yards_to_sticks",
        "ngs_passer_rating": "passer_rating",
        "ngs_expected_completion_pct": "expected_completion_percentage",
        "ngs_completion_pct_over_expected": "completion_percentage_above_expectation",
    },
}
NEXT_GEN_VOLUME = {
    "receiving": ("ngs_targets", "targets"), "rushing": ("ngs_carries", "rush_attempts"),
    "passing": ("ngs_attempts", "attempts"),
}
ESPN = {"qbr_total": "qbr_total", "qbr_plays": "qb_plays", "qbr_points_added": "pts_added"}
EXPECTED = {
    "exp_receptions": "receptions_exp", "exp_receiving_yards": "rec_yards_gained_exp",
    "exp_receiving_tds": "rec_touchdown_exp", "exp_receiving_first_downs": "rec_first_down_exp",
    "exp_rushing_yards": "rush_yards_gained_exp", "exp_rushing_tds": "rush_touchdown_exp",
    "exp_rushing_first_downs": "rush_first_down_exp", "exp_completions": "pass_completions_exp",
    "exp_passing_yards": "pass_yards_gained_exp", "exp_passing_tds": "pass_touchdown_exp",
    "exp_interceptions": "pass_interception_exp",
}
# The league's scoring rules, applied to the expected numbers.
EXPECTED_SCORING = {
    "exp_receiving_points": {
        "rec": "receptions_exp", "rec_yd": "rec_yards_gained_exp", "rec_td": "rec_touchdown_exp",
        "rec_2pt": "rec_two_point_conv_exp",
    },
    "exp_rushing_points": {
        "rush_yd": "rush_yards_gained_exp", "rush_td": "rush_touchdown_exp",
        "rush_2pt": "rush_two_point_conv_exp",
    },
    "exp_passing_points": {
        "pass_yd": "pass_yards_gained_exp", "pass_td": "pass_touchdown_exp",
        "pass_int": "pass_interception_exp", "pass_2pt": "pass_two_point_conv_exp",
    },
}


def columns_of(groups):
    return [column for group in groups.values() for column in group]


COLUMNS = [
    *KEYS, *BOX_COUNTS, *BOX_RATES, *PLAY_COUNTS, *CLOSE_COUNTS, *CLOSE_TDS, *TEAM_COUNTS, *columns_of(PFR), *columns_of(NEXT_GEN),
    *FTN_COLUMNS, *ESPN, "exp_points", *EXPECTED_SCORING, *EXPECTED,
]
SEASON_COLUMNS = [
    "season", "player_id", "gsis_id", "name", "position", "nfl_team",
    *[c for kind in NEXT_GEN for c in (NEXT_GEN_VOLUME[kind][0], *NEXT_GEN[kind])],
]


def download(url):
    """Download a table, unzipping it if needed."""
    try:
        with urllib.request.urlopen(url, timeout=120) as response:
            data = response.read()
    except urllib.error.HTTPError as error:
        raise SystemExit(f"Couldn't download {url} ({error.code}).") from None
    data = gzip.decompress(data) if url.endswith(".gz") else data
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8"))))
    if not rows:
        raise SystemExit(f"{url} is empty.")
    return rows


def value(text):
    """Tidy a number, keeping a missing one blank."""
    return "" if text in ("", "NA", None) else tidy(float(text))


def pick(row, wanted):
    return {ours: value(row[theirs]) for ours, theirs in wanted.items()}


def yes(text):
    """FTN writes TRUE or FALSE. Play-by-play writes 1 or 0."""
    return text in ("TRUE", "True", "1", "1.0")


def count_plays(season, charted):
    """Add up play-by-play and FTN charting for each player and game.

    Team totals sit beside the players, under the team's code.
    """
    totals = defaultdict(lambda: defaultdict(float))
    for play in read_plays(season):
        if play["season_type"] != "REG" or yes(play["two_point_attempt"]):
            continue
        game, chart = play["game_id"], charted.get((play["game_id"], int(float(play["play_id"]))))
        air = number(play["air_yards"])
        success = yes(play["success"])

        def credit(player, kind):
            """Return his totals, with FTN's flags for this play added."""
            total = totals[game, player]
            if chart:
                total[kind] += 1
                for ours, theirs in FTN_FLAGS[kind].items():
                    total[ours] += yes(chart[theirs])
            return total

        def credit_close(player, kind, touchdown=None):
            """Count a chance near the end zone, and its touchdown if he scored."""
            for yards in ZONES:
                if number(play["yardline_100"]) <= yards:
                    totals[game, player][f"inside_{yards}_{kind}"] += 1
                    totals[game, play["posteam"]][f"team_inside_{yards}_{kind}"] += 1
                    if touchdown and play["td_player_id"] == player:
                        totals[game, player][f"inside_{yards}_{touchdown}_tds"] += 1

        receiver, rusher = play["receiver_player_id"], play["rusher_player_id"]
        passer = rusher if yes(play["qb_scramble"]) else play["passer_player_id"]
        is_pass = yes(play["pass_attempt"]) and not yes(play["sack"])
        if is_pass and receiver not in ("", "NA"):
            total = credit(receiver, "ftn_targets")
            credit_close(receiver, "targets", "receiving")
            if air >= number(play["yardline_100"]):  # the ball reached the end zone
                total["end_zone_targets"] += 1
                totals[game, play["posteam"]]["team_end_zone_targets"] += 1
            caught = yes(play["complete_pass"])
            total["deep_targets"] += air >= DEEP
            total["targets_behind_line"] += air < 0
            total["successful_targets"] += success
            if caught and play["xyac_mean_yardage"] not in ("", "NA"):
                total["yards_after_catch_over_expected"] += (
                    number(play["yards_after_catch"]) - number(play["xyac_mean_yardage"])
                )
            if chart:
                total["ftn_contested_catches"] += caught and yes(chart["is_contested_ball"])
                total["ftn_first_read_targets"] += chart["read_thrown"] == "1"
        if yes(play["rush_attempt"]) and rusher not in ("", "NA") and not yes(play["qb_kneel"]):
            total = credit(rusher, "ftn_carries") if not yes(play["qb_scramble"]) else totals[game, rusher]
            credit_close(rusher, "carries", "rushing")
            total["successful_carries"] += success
            total["stuffed_carries"] += number(play["rushing_yards"]) <= 0
            if chart and not yes(play["qb_scramble"]):
                box = number(chart["n_defense_box"])
                total["ftn_box_defenders_faced"] += box
                total["ftn_stacked_box_carries"] += box >= STACKED_BOX
        if is_pass and play["passer_player_id"] not in ("", "NA"):
            credit_close(play["passer_player_id"], "attempts")
        if yes(play["qb_dropback"]) and play["play_type"] != "no_play" and passer not in ("", "NA"):
            total = credit(passer, "ftn_dropbacks")
            total["dropbacks"] += 1
            total["successful_dropbacks"] += success
            total["scrambles"] += yes(play["qb_scramble"])
            total["deep_attempts"] += is_pass and air >= DEEP
            total["hits_taken"] += yes(play["qb_hit"]) or yes(play["sack"])
            if chart:
                total["ftn_first_read_passes"] += chart["read_thrown"] == "1"
                total["ftn_blitzed_dropbacks"] += number(chart["n_blitzers"]) > 0
    return totals


def expected_points(row, scoring):
    points = {
        ours: sum(scoring.get(rule, 0) * number(row[theirs]) for rule, theirs in rules.items())
        for ours, rules in EXPECTED_SCORING.items()
    }
    return {"exp_points": tidy(sum(points.values())), **{c: tidy(p) for c, p in points.items()}}


def main():
    league = fetch(f"league/{LEAGUE_ID}")
    season = chosen_season()
    games = read_saved(f"player_games_{season}.csv")

    box = {(r["game_id"], r["player_id"]): r for r in nflverse(f"stats_player/stats_player_week_{season}.csv")}
    charting = nflverse(f"ftn_charting/ftn_charting_{season}.csv") if int(season) >= FTN_START else []
    charted = {(r["nflverse_game_id"], int(float(r["nflverse_play_id"]))): r for r in charting}
    charted_games = {game for game, _ in charted}
    plays = count_plays(season, charted)
    played = {game for game, _ in plays}

    extra = defaultdict(dict)  # everything that joins by game and player
    gsis = {p["pfr_id"]: p["gsis_id"] for p in nflverse("players/players.csv") if p["pfr_id"]}
    for kind, wanted in PFR.items():
        for row in nflverse(f"pfr_advstats/advstats_week_{kind}_{season}.csv"):
            if row["pfr_player_id"] in gsis:
                extra[row["game_id"], gsis[row["pfr_player_id"]]].update(pick(row, wanted))
    for row in nflverse("espn_data/qbr_week_level.csv"):
        if row["season"] == season and row["season_type"] == "Regular":
            extra[row["nflverse_game_id"], row["gsis_id"]].update(pick(row, ESPN))
    for row in download(f"{OPPORTUNITY}/ep_weekly_{season}.csv"):
        extra[row["game_id"], row["player_id"]].update(
            {**pick(row, EXPECTED), **expected_points(row, league["scoring_settings"])}
        )

    by_week, so_far = {}, defaultdict(dict)  # Next Gen Stats: week 0 is the season so far
    for kind, wanted in NEXT_GEN.items():
        for row in download(f"{NFLVERSE}/nextgen_stats/ngs_{kind}.csv.gz"):
            if row["season"] != season or row["season_type"] != "REG":
                continue
            player, week = row["player_gsis_id"], int(row["week"])
            if week:
                by_week.setdefault((week, player), {}).update(pick(row, wanted))
            else:
                ours, theirs = NEXT_GEN_VOLUME[kind]
                so_far[player].update({
                    "name": row["player_display_name"], "position": row["player_position"],
                    "nfl_team": TEAM_CODES.get(row["team_abbr"], row["team_abbr"]),
                    ours: value(row[theirs]), **pick(row, wanted),
                })

    rows = []
    for game in games:
        key = game["game_id"], game["gsis_id"]
        line, counted = box.get(key, {}), plays.get(key, {})
        team = plays.get((key[0], NFLVERSE_CODES.get(game["nfl_team"], game["nfl_team"])), {})
        rows.append({
            **{column: game[column] for column in KEYS},
            **{c: tidy(number(line.get(c))) for c in BOX_COUNTS},
            **{c: value(line.get(c)) for c in BOX_RATES},
            **{c: tidy(counted.get(c, 0)) if key[0] in played else "" for c in PLAY_COUNTS + CLOSE_COUNTS + CLOSE_TDS},
            **{c: tidy(team.get(c, 0)) if key[0] in played else "" for c in TEAM_COUNTS},
            **{c: tidy(counted.get(c, 0)) if key[0] in charted_games else "" for c in FTN_COLUMNS},
            **by_week.get((int(game["week"]), key[1]), {}),
            **extra.get(key, {}),
        })
    save_season(DATA / f"advanced_stats_{season}.csv", COLUMNS, rows)

    known = {g["gsis_id"]: g for g in games}
    season_rows = [
        {**stats, "season": season, "gsis_id": player, "player_id": known[player]["player_id"],
         "position": known[player]["position"]}
        for player, stats in so_far.items()
        if player in known and any(p in POSITIONS for p in known[player]["position"].split("/"))
    ]
    season_rows.sort(key=lambda r: (r["position"], r["name"], r["gsis_id"]))
    save(DATA / f"next_gen_season_{season}.csv", SEASON_COLUMNS, season_rows)

    print(f"Saved {len(rows)} player games with {len(COLUMNS) - len(KEYS)} advanced stats.")
    print(f"Saved Next Gen season averages for {len(season_rows)} players.")
    everyone = {g["game_id"] for g in games}
    for source, column in (
        ("FTN", "ftn_targets"), ("Pro Football Reference", "pfr_drops"), ("Next Gen Stats", "ngs_separation"),
        ("ESPN", "qbr_total"), ("Expected points", "exp_points"),
    ):
        missing = sorted(everyone - {r["game_id"] for r in rows if r.get(column, "") != ""})
        print(f"{source}: {len(everyone) - len(missing)} of {len(everyone)} games. Not published: {missing}")


if __name__ == "__main__":
    main()
