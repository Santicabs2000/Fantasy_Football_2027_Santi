"""Save the experts' rest-of-season ranks each week, to compare with ours.

data/expert_ranks_2026.csv    one row per player for each weekly set of ranks

These are FantasyPros' expert consensus ranks for full PPR, collected by
DynastyProcess, a free public project that updates every Friday. Each run adds
the newest set and keeps the older ones.

Run it with: python scripts/expert_ranks.py
"""

import csv
import io
import urllib.error
import urllib.request

from rosters import DATA, save_season
from sleeper import LEAGUE_ID, fetch
from stats import nflverse

DYNASTYPROCESS = "https://raw.githubusercontent.com/dynastyprocess/data/master/files"
# The FantasyPros page for each position, and the one that mixes them all.
PAGES = {"ros-qb": "QB", "ros-ppr-rb": "RB", "ros-ppr-wr": "WR", "ros-ppr-te": "TE"}
OVERALL = "ros-ppr-overall"
TEAM_CODES = {"JAC": "JAX", "FA": ""}  # use Sleeper's codes in every file
COLUMNS = [
    "season", "week", "rank_date", "player_id", "gsis_id", "name", "position", "nfl_team",
    "position_rank", "overall_rank", "average_rank", "best_rank", "worst_rank", "rank_spread",
]


def download(name):
    try:
        with urllib.request.urlopen(f"{DYNASTYPROCESS}/{name}", timeout=60) as response:
            rows = list(csv.DictReader(io.TextIOWrapper(response, "utf-8")))
    except urllib.error.HTTPError as error:
        raise SystemExit(f"DynastyProcess has no {name} ({error.code}).") from None
    if not rows:
        raise SystemExit(f"DynastyProcess returned an empty {name}.")
    return rows


def clean(value):
    """The source writes a missing value as NA."""
    return "" if value in (None, "NA") else value


def page_name(row):
    """Turn /nfl/rankings/ros-ppr-rb.php into ros-ppr-rb."""
    return row["fp_page"].rsplit("/", 1)[-1].removesuffix(".php")


def in_order(rows):
    """Number the players 1, 2, 3 by the experts' average rank."""
    ranked = sorted(rows, key=lambda r: float(r["ecr"]))
    return {row["id"]: number for number, row in enumerate(ranked, start=1)}


def build(ranks, ids, season, last_days):
    """Turn one or more sets of ranks into our rows."""
    rows = []
    for date in sorted({r["scrape_date"] for r in ranks}):
        # The week these ranks lead into: the first one not finished by then.
        week = next((w for w, last_day in sorted(last_days.items()) if date <= last_day), None)
        if not week:
            continue  # the season is over
        today = [r for r in ranks if r["scrape_date"] == date]
        # The league has no kickers or defenses, so number everyone without them.
        overall = in_order(
            r for r in today if page_name(r) == OVERALL and r["pos"] in PAGES.values()
        )
        for page, position in PAGES.items():
            players = [r for r in today if page_name(r) == page]
            order = in_order(players)
            for r in players:
                link = ids.get(r["id"], {})
                rows.append({
                    "season": season,
                    "week": week,
                    "rank_date": date,
                    "player_id": clean(link.get("sleeper_id")),
                    "gsis_id": clean(link.get("gsis_id")),
                    "name": r["player"],
                    "position": position,
                    "nfl_team": TEAM_CODES.get(r["team"], clean(r["team"])),
                    "position_rank": order[r["id"]],
                    "overall_rank": overall.get(r["id"], ""),
                    "average_rank": clean(r["ecr"]),
                    "best_rank": clean(r["best"]),
                    "worst_rank": clean(r["worst"]),
                    "rank_spread": clean(r["sd"]),
                })
    return rows


def main():
    season = fetch(f"league/{LEAGUE_ID}")["season"]
    last_days = {}
    for game in nflverse("schedules/games.csv"):
        if game["season"] == season and game["game_type"] == "REG":
            week = int(game["week"])
            last_days[week] = max(game["gameday"], last_days.get(week, ""))

    ids = {row["fantasypros_id"]: row for row in download("db_playerids.csv")}
    ranks = [
        r for r in download("db_fpecr_latest.csv")
        if page_name(r) in (*PAGES, OVERALL) and r["scrape_date"] >= f"{season}-08-01"
    ]
    new = build(ranks, ids, season, last_days)
    if not new:
        print("No new rest-of-season ranks. The experts only post them during the season.")
        return

    path = DATA / f"expert_ranks_{season}.csv"
    saved = []
    if path.exists():
        with path.open(newline="", encoding="utf-8") as file:
            saved = list(csv.DictReader(file))
    dates = {r["rank_date"] for r in new}
    rows = [r for r in saved if r["rank_date"] not in dates] + new
    rows.sort(key=lambda r: (r["rank_date"], list(PAGES.values()).index(r["position"]), int(r["position_rank"])))
    save_season(path, COLUMNS, rows)

    print(f"Newest expert ranks: {max(dates)}, {len(new)} players.")
    print(f"Sets saved this season: {len({r['rank_date'] for r in rows})}.")
    top = [r["name"] for r in new if not r["player_id"] and r["position_rank"] <= 60]
    print(f"Ranked in the top 60 at a position without a Sleeper ID: {top}")


if __name__ == "__main__":
    main()
