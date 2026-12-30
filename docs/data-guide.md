# Data guide

Every data source and table in this project: where it comes from, how often it refreshes, what one row is, and what each column means.

Its companion is the [build guide](build-guide.md), which covers how the project was built and every assumption behind these tables. Codes such as W1 or S3 below point to the assumptions there.

## How refreshing works

Everything refreshes in one run, **every day at 3:30 AM Eastern**. GitHub starts one of its own computers, runs the scripts, and saves whatever changed. It can start a few minutes late.

- **To update sooner,** open [Update league data](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/actions/workflows/rosters.yml) and press **Run workflow**.
- **If part of a run fails,** that page shows a red X. The table that failed keeps its last good version, and the others still save.
- **A daily run doesn't mean daily changes.** A table only changes when its source has something new. Anything a source posts after 3:30 AM arrives with the next day's run.

## Tables at a glance

In file names, `<season>` is a year such as 2026, and `<date>` is a day such as 2026-12-29.

| Table | One row is | What the daily run does | When you'll see changes |
|---|---|---|---|
| [Current rosters](#current-rosters-and-daily-copies) | One player on one fantasy team right now | Replaces the file | After a move, a lineup change or a new injury status |
| [Daily copies](#current-rosters-and-daily-copies) | The same, frozen on one date | Adds a new file | Every day |
| [Player list](#player-list) | One NFL player | Replaces the file | Every day |
| [Player games](#player-games) | One player in one NFL game | Rebuilds the season from Week 1 | After games are played, and when a stat is corrected |
| [Injury reports](#injury-reports) | One player on one week's injury report | Rebuilds the season from Week 1 | During game weeks |
| [Weekly rosters](#weekly-rosters) | One player on one fantasy team in one week | Rebuilds the season from Week 1 | Once a week, after Sleeper finishes scoring it |
| [Moves](#moves) | One player changing hands | Rebuilds the season from Week 1 | The morning after an add, drop or trade goes through |
| [Game weather](#game-weather) | One finished NFL game | Adds games it doesn't have yet | A few days after each game |
| [Games to skip](#games-to-skip) | One game that may mislead a player's ranking | Rebuilds the season from Week 1 | After new stats, injury reports or weather |
| [Expert ranks](#expert-ranks) | One player in one week's set of expert ranks | Adds the newest set, keeps the older ones | Fridays or Saturdays during the season |

"Rebuilds" means the run downloads every week again, so corrections to old weeks come through. If the new download is missing a week we already have, the run keeps the old file and stops with an error.

## Sources

All of them are free and need no password.

| Source | What we take from it | How often the source updates | Used by |
|---|---|---|---|
| [Sleeper](https://docs.sleeper.com) | Teams, rosters, lineups, weekly points, moves, scoring rules, player list, today's injury status | Live. Sleeper asks for the full player list to be pulled at most once a day. | `rosters.py`, `history.py`, `stats.py`, `standings.py` |
| nflverse player stats | Box-score stats | After each group of games during the season. NFL corrections are usually in by Thursday. | `stats.py` |
| nflverse snap counts | Plays each player was on the field for (originally from Pro Football Reference) | Several times a day during the season | `stats.py` |
| nflverse injuries | The NFL's weekly injury reports | Daily during the season | `stats.py` |
| nflverse weekly rosters and player IDs | Links between ID systems, jersey numbers, injured reserve | Weekly rosters daily; player IDs regularly | `stats.py`, `skip_games.py` |
| nflverse schedules | Kickoff times, scores, stadiums, roofs | Every few minutes on game days | `weather.py`, `expert_ranks.py` |
| nflverse play-by-play | Notes such as "was injured during the play", and who touched the ball | After each group of games during the season | `skip_games.py` |
| [NOAA hourly records](https://www.ncei.noaa.gov/products/global-historical-climatology-network-hourly) | Rain, wind and temperature at airports (US government) | We've seen it run 2 to 3 days behind | `weather.py` |
| [DynastyProcess](https://github.com/dynastyprocess/data) | [FantasyPros](https://www.fantasypros.com) expert consensus ranks, and links between ID systems | Fridays during the season | `expert_ranks.py` |

nflverse is a volunteer project that publishes NFL data [on GitHub](https://github.com/nflverse/nflverse-data). Its update times above come from [its own schedule page](https://github.com/nflverse/nflreadr/blob/main/vignettes/articles/nflverse_data_schedule.Rmd), read on Dec 30, 2026.

## Columns that appear in many tables

These mean the same thing wherever they appear. Each table below still lists all of its columns.

- **`player_id`** is Sleeper's number for a player. Use it to link tables, never the name.
- **`gsis_id`** is the NFL's own number for a player. nflverse uses it.
- **`game_id`** names a game as season, week, away team, home team, such as `2026_05_CLE_NYJ`.
- **`roster_id`** is a fantasy team's number in the league, 1 to 12.

## The tables

### Current rosters and daily copies

**Files:** `data/rosters.csv` and `data/roster_history/<date>.csv`
**Source:** Sleeper. **Script:** `scripts/rosters.py`

**One row is** one player on one of the 12 fantasy teams. `rosters.csv` is only the current state. The folder keeps one dated copy per day, starting Dec 29, 2026, with the same columns.

| Column | Meaning |
|---|---|
| `roster_id` | The fantasy team's number |
| `team` | Fantasy team name |
| `manager` | Manager's Sleeper username |
| `slot` | Where he is: QB, RB, WR, TE, FLEX, BENCH or IR |
| `player_id` | Sleeper's player number |
| `name` | Player name |
| `position` | QB, RB, WR or TE |
| `nfl_team` | NFL team; blank if he has none |
| `injury_status` | Sleeper's status that day, such as Questionable, Out or IR; blank if none |
| `injury_body_part` | Injured body part; blank if none |
| `as_of` | Date of the player's details |

**Good to know:** the current rosters can't tell you the past. Use the daily copies for a given day, or the weekly rosters for a given week.

### Player list

**Files:** `data/players.csv`
**Source:** Sleeper. **Script:** `scripts/rosters.py`

**One row is** one QB, RB, WR or TE who is on an NFL team or a fantasy roster. This is how we'll see who is available.

| Column | Meaning |
|---|---|
| `player_id` | Sleeper's player number |
| `name` | Player name |
| `position` | QB, RB, WR or TE; more than one is split by a slash |
| `nfl_team` | NFL team; blank if he has none now |
| `injury_status` | Sleeper's status that day; blank if none |
| `injury_body_part` | Injured body part; blank if none |
| `as_of` | Date the list was pulled |

**Good to know:** Sleeper's list includes some junk, such as retired players still shown on a team. Filter those out before suggesting waiver adds.

### Player games

**Files:** `data/player_games_<season>.csv`
**Source:** nflverse, with the league's scoring rules from Sleeper. **Script:** `scripts/stats.py`

**One row is** one QB, RB, WR or TE in one regular-season NFL game he played in. A game he missed has no row, so it isn't counted as a zero.

| Column | Meaning |
|---|---|
| `season` | Season year |
| `week` | NFL week |
| `game_id` | The game |
| `player_id` | Sleeper's player number; blank for a few little-used players |
| `gsis_id` | The NFL's player number |
| `name` | Player name |
| `position` | QB, RB, WR or TE; fullbacks count as RB |
| `nfl_team` | His team in that game |
| `opponent` | The other team |
| `offense_snaps` | Offensive plays he was on the field for; blank if no count was available |
| `offense_snap_pct` | Share of his team's offensive plays, where 0.67 is 67% |
| `league_points` | Fantasy points in this league's scoring |
| `targets` | Passes thrown to him |
| `receptions` | Catches |
| `receiving_yards` | Receiving yards |
| `receiving_tds` | Receiving touchdowns |
| `receiving_air_yards` | How far downfield his targets traveled in total, caught or not; can be negative |
| `receiving_yards_after_catch` | Yards gained after the catch |
| `carries` | Rushing attempts |
| `rushing_yards` | Rushing yards |
| `rushing_tds` | Rushing touchdowns |
| `attempts` | Passes thrown |
| `completions` | Passes completed |
| `passing_yards` | Passing yards |
| `passing_tds` | Passing touchdowns |
| `passing_interceptions` | Interceptions thrown |
| `sacks_suffered` | Times sacked |
| `passing_2pt_conversions` | Two-point conversions thrown |
| `rushing_2pt_conversions` | Two-point conversions run in |
| `receiving_2pt_conversions` | Two-point conversions caught |
| `fumbles_lost_total` | Fumbles lost |
| `special_teams_tds` | Return touchdowns |
| `fumble_recovery_tds` | Touchdowns from recovering a fumble |
| `target_share` | Share of his team's targets, where 0.25 is 25% |
| `air_yards_share` | Share of his team's air yards |

**Good to know:** some rows have 0 offensive snaps, mostly kick returners. They stay here so points match Sleeper, and the games-to-skip table removes them from rankings.

### Injury reports

**Files:** `data/injury_reports_<season>.csv`
**Source:** nflverse. **Script:** `scripts/stats.py`

**One row is** one QB, RB, WR or TE on his team's official injury report for one regular-season week.

| Column | Meaning |
|---|---|
| `season` | Season year |
| `week` | NFL week |
| `player_id` | Sleeper's player number; blank for a few little-used players |
| `gsis_id` | The NFL's player number |
| `name` | Player name |
| `position` | QB, RB, WR or TE |
| `nfl_team` | NFL team |
| `game_status` | Questionable, Doubtful or Out; blank means listed without one of those |
| `injury` | Main injury, or a reason such as rest |
| `second_injury` | Second injury; usually blank |
| `practice` | How much he practiced: full, limited or not at all |

**Good to know:** this is the NFL's weekly report. The `injury_status` in the roster tables is Sleeper's own status for that day, so the two can differ.

### Weekly rosters

**Files:** `data/weekly_history/rosters_<season>.csv`
**Source:** Sleeper. **Script:** `scripts/history.py`

**One row is** one player on one fantasy team in one finished week.

| Column | Meaning |
|---|---|
| `season` | Season year |
| `week` | Fantasy week |
| `roster_id` | The fantasy team's number |
| `team` | Fantasy team name as it is today |
| `manager` | Manager's Sleeper username |
| `slot` | Starting spot, or BENCH_OR_IR |
| `player_id` | Sleeper's player number |
| `name` | Player name |
| `position` | QB, RB, WR or TE |
| `points` | Points Sleeper gave him that week |

**Good to know:** Sleeper doesn't say who was on IR in past weeks, so bench and IR are combined. The daily copies do show IR, from Dec 29, 2026 on.

### Moves

**Files:** `data/weekly_history/moves_<season>.csv`
**Source:** Sleeper. **Script:** `scripts/history.py`

**One row is** one player changing hands. A trade or an add with a drop takes several rows that share a `transaction_id`.

| Column | Meaning |
|---|---|
| `season` | Season year |
| `week` | Fantasy week |
| `processed_central` | When it went through, in US Central time |
| `type` | free_agent, waiver or trade |
| `transaction_id` | Sleeper's number for the whole move |
| `player_id` | Sleeper's player number |
| `name` | Player name |
| `position` | QB, RB, WR or TE |
| `from_roster_id` | Team that gave him up; blank if he was a free agent |
| `from_manager` | That team's manager |
| `to_roster_id` | Team that got him; blank if he was dropped |
| `to_manager` | That team's manager |

**Good to know:** waiver claims that lost aren't here, and neither are traded draft picks.

### Game weather

**Files:** `data/game_weather_<season>.csv`
**Source:** NOAA for weather, nflverse for the schedule. **Script:** `scripts/weather.py`

**One row is** one finished regular-season NFL game.

| Column | Meaning |
|---|---|
| `season` | Season year |
| `week` | NFL week |
| `game_id` | The game |
| `home_team` | Home team |
| `away_team` | Away team |
| `setting` | outdoors, indoors (including a closed roof) or overseas |
| `temp_f` | Average temperature in Fahrenheit; for reference only |
| `avg_wind_mph` | Average wind in miles per hour; for reference only |
| `rain_mm_hour_1` | Millimeters of rain or melted snow in the first hour |
| `rain_mm_hour_2` | The same for the second hour |
| `rain_mm_hour_3` | The same for the third hour |
| `steady_rain` | yes if every one of those hours had at least 1 mm, otherwise no; blank if unknown |
| `station` | NOAA's code for the airport used |

**Good to know:** weather columns are blank for indoor games, for games NOAA hasn't published yet, and for overseas games outside London.

### Games to skip

**Files:** `data/skip_games_<season>.csv`
**Source:** our own rules, using the three tables above for games, injuries and weather, plus nflverse play-by-play and weekly rosters. **Script:** `scripts/skip_games.py`

**One row is** one player's game that he left hurt, played in steady rain, or spent with no offensive snaps. **Being listed doesn't mean it's removed:** the `remove` column decides.

| Column | Meaning |
|---|---|
| `season` | Season year |
| `week` | NFL week |
| `game_id` | The game |
| `player_id` | Sleeper's player number; blank for a few little-used players |
| `gsis_id` | The NFL's player number |
| `name` | Player name |
| `position` | QB, RB, WR or TE |
| `nfl_team` | His team in that game |
| `reason` | left hurt, steady rain or no offensive snaps |
| `offense_snap_pct` | Share of his team's offensive plays in this game |
| `usual_snap_pct` | His usual share: the median of his other games |
| `league_points` | Points he scored in this game |
| `usual_points` | His usual points: the median of his other games |
| `injury_sign` | How we know he was hurt; blank for the other reasons |
| `remove` | yes if the rankings should skip this game, no if it still counts |

**Good to know:** nothing is deleted from player games. The rankings aren't built yet; they will read this list and skip the rows marked yes.

### Expert ranks

**Files:** `data/expert_ranks_<season>.csv`
**Source:** FantasyPros expert consensus ranks, collected by DynastyProcess. **Script:** `scripts/expert_ranks.py`

**One row is** one QB, RB, WR or TE in one weekly set of rest-of-season ranks, for full PPR. There is one set per week, starting Sep 11, 2026.

| Column | Meaning |
|---|---|
| `season` | Season year |
| `week` | The NFL week the ranks lead into |
| `rank_date` | Date the ranks were collected |
| `player_id` | Sleeper's player number; blank for a few little-used players |
| `gsis_id` | The NFL's player number; blank for a few players |
| `name` | Player name, as FantasyPros writes it |
| `position` | QB, RB, WR or TE |
| `nfl_team` | NFL team; blank if he has none |
| `position_rank` | His place at his position, where 1 is best |
| `overall_rank` | His place among all QBs, RBs, WRs and TEs; blank if he isn't on the overall list |
| `average_rank` | Average of the experts' ranks at his position |
| `best_rank` | The highest any expert ranked him at his position |
| `worst_rank` | The lowest any expert ranked him at his position |
| `rank_spread` | How much the experts disagree (standard deviation); 0 means they all agree |

**Good to know:** these are the experts' ranks, not ours. The exact gap between the two gets added when our rankings exist. Players out for the season are often missing.

## Printed, not saved

The [League standings](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/actions/workflows/standings.yml) button runs `scripts/standings.py`, which prints the regular-season standings from Sleeper. It has no schedule and saves no table.

## Not in the data yet

Receiver roles, seasons before 2026, advanced stats (such as drops and separation) and goal-line touches. Each one gets added here when it's built.
