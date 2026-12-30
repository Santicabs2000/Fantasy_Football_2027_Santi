"""Save the weather for each game, and mark the games played in steady rain.

data/game_weather_2026.csv    one row per finished game

Steady rain means at least 1 mm of rain or melted snow fell in each of the first
three hours. A short downpour, wind and cold don't count. scripts/skip_games.py
decides which players' games to skip because of it.

Readings come from NOAA, the US government's weather records, at the airport
near each stadium. Schedules come from nflverse. Games indoors can't be rained
on. Overseas games are left blank, except in London, because we found no hourly
rain for the others.

Run it with: python scripts/weather.py
For an earlier season: python scripts/weather.py 2025
"""

import csv
import io
import urllib.error
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from rosters import DATA, save_season
from sleeper import chosen_season
from stats import TEAM_CODES, nflverse, number, tidy

NOAA = "https://www.ncei.noaa.gov/oa/global-historical-climatology-network/hourly/access/by-year"
STEADY_RAIN_MM = 1.0  # in every one of the first three hours
HOURS = 3
MPH = 2.23694  # miles per hour in one meter per second

# The NOAA airport station near each stadium that can be open to the weather.
STATIONS = {
    "ATL97": "USW00013874", "BAL00": "USW00093721", "BOS00": "USW00014739",
    "BUF00": "USW00014733", "CAR00": "USW00013881", "CHI98": "USW00094846",
    "CIN00": "USW00093814", "CLE00": "USW00014820", "DAL00": "USW00003927",
    "DEN00": "USW00003017", "GNB00": "USW00014898", "HOU00": "USW00012918",
    "IND00": "USW00093819", "JAX00": "USW00013889", "KAN00": "USW00003947",
    "LAX97": "USW00023174", "LAX99": "USW00023174", "MIA00": "USW00012839",
    "NAS00": "USW00013897", "NYC01": "USW00014734", "OAK00": "USW00023230",
    "PHI00": "USW00013739", "PHO00": "USW00023183", "PIT00": "USW00094823",
    "SEA00": "USW00024233", "SFO01": "USW00023293", "TAM00": "USW00012842",
    "WAS00": "USW00013743",
}
LONDON = "UKI0000EGLL"
LONDON_STADIUMS = ("Wembley", "Tottenham")
# nflverse lists these London games under the home team's usual stadium.
LONDON_GAMES = ("2025_05_MIN_CLE", "2025_06_DEN_NYJ", "2025_07_LA_JAX")
RAIN_COLUMNS = [f"rain_mm_hour_{hour + 1}" for hour in range(HOURS)]
COLUMNS = [
    "season", "week", "game_id", "home_team", "away_team", "setting",
    "temp_f", "avg_wind_mph", *RAIN_COLUMNS, "steady_rain", "station",
]


def kickoff(game):
    """The kickoff in UTC, the clock NOAA uses. nflverse lists Eastern time."""
    local = datetime.fromisoformat(f"{game['gameday']}T{game['gametime']}")
    return local.replace(tzinfo=ZoneInfo("America/New_York")).astimezone(timezone.utc)


def find_overseas(games):
    """Return the games played abroad.

    nflverse marks them neutral, but so are games moved to another team's
    stadium, which are in the US. A neutral game listed at the home team's own
    stadium was really abroad.
    """
    owners = defaultdict(set)
    for game in games:
        if game["location"] == "Home":
            owners[game["stadium_id"]].add(game["home_team"])
    return {
        game["game_id"] for game in games
        if game["location"] == "Neutral"
        and (not owners[game["stadium_id"]] or game["home_team"] in owners[game["stadium_id"]])
    }


def setting(game, overseas):
    # Checked first, because nflverse lists some open stadiums abroad as domes.
    if game["game_id"] in overseas:
        return "overseas"
    return "indoors" if game["roof"] in ("dome", "closed") else "outdoors"


def station_for(game, where):
    """The airport to read, or None for a game indoors or without one."""
    if where == "outdoors":
        return STATIONS[game["stadium_id"]]
    in_london = game["stadium"].startswith(LONDON_STADIUMS) or game["game_id"] in LONDON_GAMES
    if where == "overseas" and in_london:
        return LONDON
    return None


def read_station(station, year, starts):
    """Return the readings from one airport's year that fall inside our games.

    A reading reports the rain of the hour before it, so the first one used
    comes at least 30 minutes after kickoff.
    """
    found = defaultdict(list)
    url = f"{NOAA}/{year}/psv/GHCNh_{station}_{year}.psv"
    try:
        with urllib.request.urlopen(url, timeout=120) as response:
            lines = csv.DictReader(io.TextIOWrapper(response, "utf-8"), delimiter="|")
            days = {(s + timedelta(hours=h)).date().isoformat() for s in starts.values() for h in (0, 5)}
            for row in lines:
                if row["DATE"][:10] not in days:
                    continue
                time = datetime.fromisoformat(row["DATE"]).replace(tzinfo=timezone.utc)
                for game_id, start in starts.items():
                    hour = (time - start - timedelta(minutes=30)) // timedelta(hours=1)
                    if 0 <= hour < HOURS:
                        found[game_id].append((hour, row))
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        print(f"NOAA has no {year} file for {station} yet.")
    return found


def average(values):
    return sum(values) / len(values) if values else None


def summarize(readings, station):
    """Turn one game's readings into columns. Return None if we can't tell yet."""
    # The regular hourly report. Others cover different lengths of time.
    hourly = "FM94" if station == LONDON else "FM15"
    wind, temperature, rain = [], [], []
    for hour in range(HOURS):
        rows = [row for h, row in readings if h == hour]
        winds = [number(row["wind_speed"]) for row in rows if row["wind_speed"]]
        if not winds:
            rain.append(None)  # the airport's report for this hour is missing
            continue
        wind.append(average(winds))
        temperature += [number(row["temperature"]) for row in rows if row["temperature"]]
        # The airports leave the amount blank when it was dry.
        rain.append(max(
            (number(row["precipitation"]) for row in rows
             if row["precipitation"] and row["precipitation_Report_Type"].startswith(hourly)),
            default=0.0,
        ))
    known = [mm for mm in rain if mm is not None]
    steady = len(known) == HOURS and min(known) >= STEADY_RAIN_MM
    # One hour without enough rain settles it, even if another hour is missing.
    if not steady and all(mm >= STEADY_RAIN_MM for mm in known):
        return None
    return {
        "temp_f": f"{average(temperature) * 1.8 + 32:.0f}" if temperature else "",
        "avg_wind_mph": f"{average(wind) * MPH:.0f}",
        **{column: "" if mm is None else tidy(mm) for column, mm in zip(RAIN_COLUMNS, rain)},
        "steady_rain": "yes" if steady else "no",
    }


def load_saved(path):
    if not path.exists():
        return {}
    with path.open(newline="", encoding="utf-8") as file:
        return {row["game_id"]: row for row in csv.DictReader(file)}


def main():
    season = chosen_season()
    path = DATA / f"game_weather_{season}.csv"
    schedule = [
        g for g in nflverse("schedules/games.csv") if g["season"] == season and g["game_type"] == "REG"
    ]
    overseas = find_overseas(schedule)
    games = [g for g in schedule if g["home_score"] not in ("", "NA")]
    if not games:
        print(f"No finished {season} games yet.")
        return

    # Weather in the past doesn't change, so only look up games not saved yet.
    saved = load_saved(path)
    wanted = defaultdict(dict)
    for game in games:
        done = saved.get(game["game_id"], {}).get("steady_rain")
        station = station_for(game, setting(game, overseas))
        if station and not done:
            start = kickoff(game)
            for year in {start.year, (start + timedelta(hours=HOURS + 1)).year}:
                wanted[station, year][game["game_id"]] = start
    readings = defaultdict(list)
    with ThreadPoolExecutor(4) as pool:
        for found in pool.map(lambda item: read_station(*item[0], item[1]), wanted.items()):
            for game_id, rows in found.items():
                readings[game_id] += rows

    rows, pending = [], []
    for game in games:
        game_id, where = game["game_id"], setting(game, overseas)
        station = station_for(game, where)
        if saved.get(game_id, {}).get("steady_rain"):
            rows.append(saved[game_id])
            continue
        row = {
            "season": season,
            "week": game["week"],
            "game_id": game_id,
            "home_team": TEAM_CODES.get(game["home_team"], game["home_team"]),
            "away_team": TEAM_CODES.get(game["away_team"], game["away_team"]),
            "setting": where,
        }
        if where == "indoors":
            row["steady_rain"] = "no"
        elif station:
            row["station"] = station
            weather = summarize(readings[game_id], station)
            row.update(weather or {})
            if not weather:
                pending.append(game_id)
        rows.append(row)
    rows.sort(key=lambda r: (int(r["week"]), r["game_id"]))
    save_season(path, COLUMNS, rows)

    print(f"Saved the weather for {len(rows)} games in {season}.")
    print(f"Steady rain: {[r['game_id'] for r in rows if r.get('steady_rain') == 'yes']}")
    no_station = [r["game_id"] for r in rows if not r.get("station") and r["setting"] == "overseas"]
    print(f"Overseas, no rain reading: {no_station}")
    if pending:
        print(f"Waiting for NOAA to publish: {pending}")


if __name__ == "__main__":
    main()
