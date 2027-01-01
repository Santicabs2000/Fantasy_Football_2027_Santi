# Data guide

Every data source and table in this project: where it comes from, how often it refreshes, what one row is, and what each column means.

Its companion is the [build guide](build-guide.md), which covers how the project was built and every assumption behind these tables. Codes such as W1 or S3 below point to the assumptions there.

## How refreshing works

Everything refreshes in one run, **every day at 3:30 AM Eastern**. GitHub starts one of its own computers, runs the scripts, and saves whatever changed. It can start late, sometimes by most of an hour. The exceptions are [game calls](#game-calls) and [teammate news](#teammate-news), which are typed in.

- **To update sooner,** open [Update league data](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/actions/workflows/rosters.yml) and press **Run workflow**.
- **The web app** is rebuilt from these tables at the end of every run.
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
| [Practice reports](#practice-reports) | One player in one week, with his three practice days | Rebuilds the season from Week 1 | Thursday to Sunday mornings during the season |
| [Weekly rosters](#weekly-rosters) | One player on one fantasy team in one week | Rebuilds the season from Week 1 | Once a week, after Sleeper finishes scoring it |
| [Moves](#moves) | One player changing hands | Rebuilds the season from Week 1 | The morning after an add, drop or trade goes through |
| [Game weather](#game-weather) | One finished NFL game | Adds games it doesn't have yet | A few days after each game |
| [Games to skip](#games-to-skip) | One game that may mislead a player's ranking | Rebuilds the season from Week 1 | After new stats, injury reports or weather |
| [Expert ranks](#expert-ranks) | One player in one week's set of expert ranks | Adds the newest set, keeps the older ones | Fridays or Saturdays during the season |
| [Advanced stats](#advanced-stats) | One player in one NFL game | Rebuilds the season from Week 1 | After games are played; some sources take a few days |
| [Next Gen season averages](#next-gen-season-averages) | One player's season so far | Replaces the file | After games are played |
| [Receiver roles](#receiver-roles) | One WR in one NFL game | Rebuilds the season from Week 1 | After games are played |
| [Bailout points](#bailout-points) | One player in one NFL game | Rebuilds the season from Week 1 | After games are played |
| [Game calls](#game-calls) | One of Santi's calls on which games count | Nothing; it's typed in | When Santi makes or ends a call |
| [RB ranking](#rb-ranking) | One running back | Replaces the season's file | After new stats, expert ranks, injury statuses or calls |
| [RB handcuffs](#rb-handcuffs) | One backup running back | Replaces the season's file | After new stats, injury statuses or roster moves |
| [WR ranking](#wr-ranking) | One wide receiver | Replaces the season's file | After new stats, expert ranks, injury statuses or calls |
| [QB ranking](#qb-ranking) | One starting quarterback | Replaces the season's file | After new stats, expert ranks, injury statuses, calls or teammate news |
| [TE ranking](#te-ranking) | One tight end | Replaces the season's file | After new stats, expert ranks, injury statuses or calls |
| [Manual reviews](#manual-reviews) | One player flagged for one reason | Replaces the season's file | After new stats, injury statuses, calls or teammate news |
| [Expected changes](#expected-changes) | One player whose points should drop when a teammate is back | Replaces the season's file | After new stats, injury statuses, practice reports or calls |
| [Ranking history](#ranking-history) | One player in our ranks on one date | Adds today's ranks, drops copies no expert list will use | Every day during the season |
| [Accuracy](#accuracy) | One player in one week's lists, ours and the experts' | Rebuilds the season from its first list | After each full week of games, and when new expert ranks arrive |
| [Teammate news](#teammate-news) | One report on an absent player | Nothing; Claude's daily news check will update it from a week before the 2027 season | Not until then |

"Rebuilds" means the run downloads every week again, so corrections to old weeks come through. If the new download is missing a week we already have, the run keeps the old file and stops with an error.

### Which seasons we have

Current rosters, daily copies, the player list, weekly rosters, moves, practice reports, game calls, the RB ranking, the RB handcuffs, the WR ranking, the QB ranking, the TE ranking, the manual reviews, the expected changes and the teammate news cover 2026 only. The other tables have a file for **each season from 2020 to 2026**.

The daily run only updates the current season. 2020 to 2025 were loaded once, on Dec 29, 2026, and don't change. Some things are missing in those older files:

| What's missing | Seasons |
|---|---|
| All `ftn_` stats, which start in 2022 | 2020 and 2021 |
| Expert ranks before Week 2 | 2022, 2023 and 2025 |
| Expert ranks before Week 4 | 2024 |
| Expert ranks after Week 16 | 2020 |
| Play-by-play notes saying a hurt player returned, which start in 2024 | 2020 to 2023 |
| Next Gen numbers for one game, Bears at Packers in Week 2 | 2022 |
| Bills at Bengals in Week 17, which was called off | 2022 |

The NFL played 17 weeks in 2020 and 18 since.

## Sources

All of them are free and need no password.

| Source | What we take from it | How often the source updates | Used by |
|---|---|---|---|
| [Sleeper](https://docs.sleeper.com) | Teams, rosters, lineups, weekly points, moves, scoring rules, player list, today's injury status | Live. Sleeper asks for the full player list to be pulled at most once a day. | `rosters.py`, `history.py`, `stats.py`, `standings.py` |
| nflverse player stats | Box-score stats | After each group of games during the season. NFL corrections are usually in by Thursday. | `stats.py`, `advanced_stats.py` |
| nflverse snap counts | Plays each player was on the field for (originally from Pro Football Reference) | Several times a day during the season | `stats.py` |
| nflverse injuries | The NFL's weekly injury reports | Daily during the season | `stats.py` |
| nflverse weekly rosters and player IDs | Links between ID systems, birth dates, jersey numbers, injured reserve, and where each WR lined up | Weekly rosters daily; player IDs regularly | `stats.py`, `skip_games.py`, `receiver_roles.py`, `rb_ranking.py`, `rb_handcuffs.py`, `wr_ranking.py`, `qb_ranking.py`, `te_ranking.py`, `practice_reports.py` |
| nflverse schedules | Kickoff times, scores, stadiums, roofs | Every few minutes on game days | `stats.py`, `weather.py`, `expert_ranks.py`, `qb_ranking.py`, `practice_reports.py` |
| nflverse play-by-play | Notes such as "was injured during the play", who touched the ball, and how each play went | After each group of games during the season | `skip_games.py`, `advanced_stats.py`, `bailout_points.py`, `rb_handcuffs.py` |
| [practice-report-archive](https://github.com/russellkt/practice-report-archive) | Who practiced on each day, copied from the NFL's injury page | Evenings, Wednesday to Saturday, during the season. Some days are missing. | `practice_reports.py` |
| [NOAA hourly records](https://www.ncei.noaa.gov/products/global-historical-climatology-network-hourly) | Rain, wind and temperature at airports (US government) | We've seen it run 2 to 3 days behind | `weather.py` |
| [DynastyProcess](https://github.com/dynastyprocess/data) | [FantasyPros](https://www.fantasypros.com) expert consensus ranks, and links between ID systems | Fridays during the season | `expert_ranks.py` |
| [NFL Next Gen Stats](https://nextgenstats.nfl.com) | Player tracking, such as separation, through nflverse | Every night during the season | `advanced_stats.py` |
| [Pro Football Reference](https://www.pro-football-reference.com) | Broken tackles, yards before and after contact, drops, bad throws and pressure, through nflverse | Several times a day, once the site has a game. On Dec 29 ten Week 16 games were missing. | `advanced_stats.py` |
| [FTN](https://ftnfantasy.com) | Hand-charted plays, such as drops, through nflverse | Several times a day, once FTN has charted a game. On Dec 29 only Monday's game was missing. | `advanced_stats.py` |
| ESPN | Quarterback rating (QBR), through nflverse | Not listed on nflverse's schedule page | `advanced_stats.py` |
| [ffopportunity](https://github.com/ffverse/ffopportunity) | What an average player would do with the same chances | It had every 2026 game on Dec 29 | `advanced_stats.py` |
| News sites, each named and linked in its row | A few words on how long an injured player is out | Read by Claude; daily from a week before the 2027 season | `manual_reviews.py` and `qb_ranking.py`, through `teammate_news.csv` |

**Credit:** `pfr_` stats are from Pro Football Reference, through nflverse. Charting is FTN Data via nflverse, and expected stats are from ffopportunity by ffverse. FTN and ffopportunity data are shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), and we changed them by adding plays up by player and rescoring points for this league. That license also covers the `ftn_` and `exp_` columns here.

nflverse is a volunteer project that publishes NFL data [on GitHub](https://github.com/nflverse/nflverse-data). Its update times above come from [its own schedule page](https://github.com/nflverse/nflreadr/blob/main/vignettes/articles/nflverse_data_schedule.Rmd), read on Dec 30, 2026.

The web app also uses nflverse's draft picks for 2025 and 2026. They were saved once, in `app/draft_picks.csv`, and don't refresh. They need replacing after the 2027 draft.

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
| `rotowire_id` | RotoWire's number for him, used to link players nflverse has no Sleeper number for; blank if none |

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
| `age` | His age on game day, in years, such as 26.4 |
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
| `practice` | How much he practiced: full, limited or not at all; blank if the report doesn't say |

**Good to know:** this is the NFL's weekly report. The `injury_status` in the roster tables is Sleeper's own status for that day, so the two can differ.

### Practice reports

**Files:** `data/practice_reports_<season>.csv`
**Source:** [practice-report-archive](https://github.com/russellkt/practice-report-archive) by russellkt, shared under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), which copies the NFL's injury page. We rearranged it by player and week. Rosters and game dates are from nflverse. **Script:** `scripts/practice_reports.py`

**One row is** one QB, RB, WR or TE on an NFL roster for one week his team played. Bye weeks have no row.

| Column | Meaning |
|---|---|
| `season` | Season year |
| `week` | NFL week |
| `game_date` | The day of his team's game |
| `player_id` | Sleeper's player number; blank for a few little-used players |
| `gsis_id` | The NFL's player number |
| `name` | Player name |
| `position` | QB, RB, WR or TE |
| `nfl_team` | NFL team that week |
| `roster_status` | Active, reserve list or practice squad. The reserve list is mostly injured reserve, but also covers other time away, such as the NFL's exempt list. |
| `practice_1` | First practice day: full, limited, none, not listed or no record |
| `practice_2` | Second practice day, with the same answers |
| `practice_3` | Last practice day, with the same answers |

**What the answers mean:**

- **Full, limited, none:** what his team reported that day.
- **Not listed:** his team sent in a report and he wasn't on it. That usually means healthy, but not for players on the reserve list, who are left off it.
- **No record:** the archive has no copy of his team's report for that day, so we don't know.
- **Blank:** that practice hasn't happened yet, or its report hasn't arrived.

**Good to know:** the first two days before a Thursday game always say no record, because the archive doesn't cover Mondays and Tuesdays. The three days are explained in P20.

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
| `setting` | outdoors, indoors (including a closed roof) or overseas, which covers every game played abroad |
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

**One row is** one QB, RB, WR or TE in one weekly set of rest-of-season ranks, for full PPR. In 2021 and 2022, two players ranked as both RB and WR have a row for each. There is usually one set per week. The 2026 sets start on Sep 11.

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

**Good to know:** these are the experts' ranks, not ours. The exact gap for running backs is in the [RB ranking](#rb-ranking). Players out for the season are often missing.

### Advanced stats

**Files:** `data/advanced_stats_<season>.csv`
**Source:** nflverse box scores and play-by-play, Pro Football Reference, NFL Next Gen Stats, FTN, ESPN and ffopportunity. **Script:** `scripts/advanced_stats.py`

**One row is** one player in one game, with exactly the same rows as [player games](#player-games). This is a wide net: 154 stats to choose from later, and being here doesn't mean a stat is useful.

The start of a column's name says where it comes from: `pfr_` is Pro Football Reference, `ngs_` is the NFL's player tracking, `ftn_` is people charting every play, `qbr_` is ESPN and `exp_` is ffopportunity. The rest come from nflverse.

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
| `opponent` | The other team |
| `receiving_first_downs` | Catches that gained a first down |
| `receiving_epa` | Expected points added (EPA) on his targets: how much those plays helped or hurt his team's chances of scoring |
| `receiving_10` | Catches of 10 yards or more |
| `receiving_16` | Catches of 16 yards or more |
| `receiving_20` | Catches of 20 yards or more |
| `receiving_40` | Catches of 40 yards or more |
| `receiving_fumbles` | Fumbles after a catch, lost or not |
| `rushing_first_downs` | Runs that gained a first down |
| `rushing_epa` | EPA on his runs |
| `rushing_10` | Runs of 10 yards or more |
| `rushing_12` | Runs of 12 yards or more |
| `rushing_20` | Runs of 20 yards or more |
| `rushing_40` | Runs of 40 yards or more |
| `rushing_fumbles` | Fumbles on runs, lost or not |
| `passing_air_yards` | How far downfield his passes traveled in total, caught or not |
| `passing_yards_after_catch` | Yards his receivers gained after the catch |
| `passing_first_downs` | Passes that gained a first down |
| `passing_epa` | EPA on his passes and sacks |
| `passing_10` | Completions of 10 yards or more |
| `passing_16` | Completions of 16 yards or more |
| `passing_20` | Completions of 20 yards or more |
| `passing_40` | Completions of 40 yards or more |
| `sack_yards_lost` | Yards lost on sacks, as a negative number |
| `sack_fumbles` | Fumbles on sacks, lost or not |
| `fumbles_total` | All his fumbles, lost or not |
| `penalties` | Penalties called on him |
| `racr` | Receiving yards divided by his air yards |
| `wopr` | Weighted opportunity: 1.5 times target share plus 0.7 times air yards share |
| `passing_cpoe` | Completion rate above what was expected for his throws, in percentage points |
| `pacr` | Passing yards divided by his air yards |
| `deep_targets` | Targets 20 or more yards downfield |
| `targets_behind_line` | Targets behind the line of scrimmage |
| `successful_targets` | Targets that raised his team's expected points |
| `yards_after_catch_over_expected` | Total yards after the catch above what was expected on those catches |
| `successful_carries` | Runs that raised his team's expected points |
| `stuffed_carries` | Runs for no gain or a loss |
| `dropbacks` | Plays where he dropped back to pass: throws, sacks and scrambles |
| `successful_dropbacks` | Dropbacks that raised his team's expected points |
| `scrambles` | Dropbacks he turned into a run |
| `deep_attempts` | Passes thrown 20 or more yards downfield |
| `hits_taken` | Dropbacks where he was hit or sacked |
| `inside_20_carries` | Runs that started 20 yards or less from the end zone |
| `inside_10_carries` | Runs that started 10 yards or less from the end zone |
| `inside_5_carries` | Runs that started 5 yards or less from the end zone |
| `inside_20_targets` | Targets that started 20 yards or less from the end zone |
| `inside_10_targets` | Targets that started 10 yards or less from the end zone |
| `inside_5_targets` | Targets that started 5 yards or less from the end zone |
| `inside_20_attempts` | Passes he threw that started 20 yards or less from the end zone |
| `inside_10_attempts` | Passes he threw that started 10 yards or less from the end zone |
| `inside_5_attempts` | Passes he threw that started 5 yards or less from the end zone |
| `end_zone_targets` | Targets where the ball reached the end zone |
| `inside_20_rushing_tds` | Rushing touchdowns on plays that started 20 yards or less from the end zone |
| `inside_10_rushing_tds` | Rushing touchdowns on plays that started 10 yards or less from the end zone |
| `inside_5_rushing_tds` | Rushing touchdowns on plays that started 5 yards or less from the end zone |
| `inside_20_receiving_tds` | Receiving touchdowns on plays that started 20 yards or less from the end zone |
| `inside_10_receiving_tds` | Receiving touchdowns on plays that started 10 yards or less from the end zone |
| `inside_5_receiving_tds` | Receiving touchdowns on plays that started 5 yards or less from the end zone |
| `team_inside_20_carries` | His whole team's `inside_20_carries` in that game |
| `team_inside_10_carries` | His whole team's `inside_10_carries` in that game |
| `team_inside_5_carries` | His whole team's `inside_5_carries` in that game |
| `team_inside_20_targets` | His whole team's `inside_20_targets` in that game |
| `team_inside_10_targets` | His whole team's `inside_10_targets` in that game |
| `team_inside_5_targets` | His whole team's `inside_5_targets` in that game |
| `team_end_zone_targets` | His whole team's `end_zone_targets` in that game |
| `pfr_drops` | Drops, by Pro Football Reference's count |
| `pfr_drop_pct` | Share of his targets he dropped, where 0.05 is 5% |
| `pfr_receiving_broken_tackles` | Tackles he broke after a catch |
| `pfr_interceptions_when_targeted` | Interceptions on passes thrown to him |
| `pfr_rating_when_targeted` | The quarterback's passer rating on passes thrown to him |
| `pfr_rushing_broken_tackles` | Tackles he broke on runs |
| `pfr_yards_before_contact` | Rushing yards before a defender touched him |
| `pfr_yards_before_contact_avg` | The same, per run |
| `pfr_yards_after_contact` | Rushing yards after a defender touched him |
| `pfr_yards_after_contact_avg` | The same, per run |
| `pfr_dropped_passes` | His passes that were dropped |
| `pfr_dropped_pass_pct` | Share of his passes that were dropped |
| `pfr_bad_throws` | Passes he threw badly |
| `pfr_bad_throw_pct` | Share of his passes that were bad throws |
| `pfr_times_blitzed` | Times he was blitzed |
| `pfr_times_hurried` | Times he was hurried |
| `pfr_times_hit` | Times he was hit |
| `pfr_times_pressured` | Times he was pressured |
| `pfr_times_pressured_pct` | Share of his dropbacks under pressure |
| `ngs_separation` | Average yards to the nearest defender when the ball arrived |
| `ngs_cushion` | Average yards the defender lined up off him |
| `ngs_target_depth` | Average distance downfield of his targets |
| `ngs_team_air_yards_pct` | Percent of his team's air yards |
| `ngs_catch_pct` | Percent of targets caught |
| `ngs_yac` | Average yards after the catch |
| `ngs_expected_yac` | Average yards after the catch expected |
| `ngs_yac_over_expected` | The difference between those two |
| `ngs_rush_efficiency` | Yards he ran in total for each yard gained; lower means more direct |
| `ngs_stacked_box_pct` | Percent of his runs against 8 or more defenders near the line |
| `ngs_time_behind_line` | Average seconds before he crossed the line of scrimmage |
| `ngs_expected_rush_yards` | Rushing yards an average back would have had |
| `ngs_rush_yards_over_expected` | His rushing yards above that |
| `ngs_rush_yards_over_expected_per_carry` | The same, per run |
| `ngs_carries_over_expected_pct` | Share of runs that beat what was expected, where 0.40 is 40% |
| `ngs_time_to_throw` | Average seconds from snap to throw |
| `ngs_completed_air_yards` | Average distance downfield of his completions |
| `ngs_intended_air_yards` | Average distance downfield of all his passes |
| `ngs_air_yards_differential` | Completed minus intended air yards |
| `ngs_tight_window_pct` | Percent of passes with a defender within a yard of the receiver |
| `ngs_air_yards_to_sticks` | Average distance of his passes past the first-down marker; negative means short of it |
| `ngs_passer_rating` | NFL passer rating |
| `ngs_expected_completion_pct` | Completion percent expected for his throws |
| `ngs_completion_pct_over_expected` | His completion percent above that |
| `ftn_targets` | Targets FTN charted |
| `ftn_catchable_targets` | Targets he could have caught |
| `ftn_contested_targets` | Targets with a defender contesting the ball |
| `ftn_drops` | Drops |
| `ftn_created_catches` | Catches FTN credits to an exceptional play by the receiver |
| `ftn_screen_targets` | Targets on screen passes |
| `ftn_play_action_targets` | Targets after a fake handoff |
| `ftn_motion_targets` | Targets on plays where someone moved before the snap |
| `ftn_contested_catches` | Contested targets he caught |
| `ftn_first_read_targets` | Targets when he was the quarterback's first read |
| `ftn_carries` | Runs FTN charted, without scrambles or kneel-downs |
| `ftn_motion_carries` | Runs on plays where someone moved before the snap |
| `ftn_rpo_carries` | Runs on plays where the quarterback could run or pass (RPO) |
| `ftn_no_huddle_carries` | Runs without a huddle |
| `ftn_box_defenders_faced` | Defenders near the line, added up over his runs; divide by `ftn_carries` for the average |
| `ftn_stacked_box_carries` | Runs against 8 or more defenders near the line |
| `ftn_dropbacks` | Dropbacks FTN charted |
| `ftn_catchable_passes` | Passes that could have been caught |
| `ftn_dropped_passes` | His passes that were dropped |
| `ftn_interception_worthy` | Passes that deserved to be intercepted |
| `ftn_throwaways` | Passes thrown away on purpose |
| `ftn_out_of_pocket` | Dropbacks where he left the pocket |
| `ftn_play_action_dropbacks` | Dropbacks with a fake handoff |
| `ftn_screen_dropbacks` | Screen passes |
| `ftn_rpo_dropbacks` | Dropbacks on RPO plays |
| `ftn_no_huddle_dropbacks` | Dropbacks without a huddle |
| `ftn_sacks_his_fault` | Sacks FTN blames on him |
| `ftn_first_read_passes` | Passes thrown to his first read |
| `ftn_blitzed_dropbacks` | Dropbacks where the defense blitzed |
| `qbr_total` | ESPN's quarterback rating, 0 to 100, where 50 is average |
| `qbr_plays` | Plays ESPN counted |
| `qbr_points_added` | Points he added compared with an average quarterback, by ESPN's count |
| `exp_points` | Fantasy points an average player would have scored with the same chances, in this league's scoring |
| `exp_receiving_points` | The receiving part of that |
| `exp_rushing_points` | The rushing part |
| `exp_passing_points` | The passing part |
| `exp_receptions` | Catches expected |
| `exp_receiving_yards` | Receiving yards expected |
| `exp_receiving_tds` | Receiving touchdowns expected |
| `exp_receiving_first_downs` | Receiving first downs expected |
| `exp_rushing_yards` | Rushing yards expected |
| `exp_rushing_tds` | Rushing touchdowns expected |
| `exp_rushing_first_downs` | Rushing first downs expected |
| `exp_completions` | Completions expected |
| `exp_passing_yards` | Passing yards expected |
| `exp_passing_tds` | Passing touchdowns expected |
| `exp_interceptions` | Interceptions expected |

**Good to know:**

- **Blank and 0 are different here.** Blank means the source has nothing for that player and game. For the counts, 0 means there were none.
- **Weekly Next Gen numbers have big gaps.** The NFL only publishes players with enough chances that week. That's 44% of games for WRs with a target, 29% for TEs, 44% for RBs with a run, and none of the receiving numbers for RBs. The season averages below fill some of that in.
- **For his share of the goal-line work, divide by the team's count.** For example, `inside_5_carries` divided by `team_inside_5_carries`. Add up both over several games first, because one game has very few.
- **To get a rate, divide.** Drop rate is `ftn_drops` divided by `ftn_targets`. Fumble rate is `fumbles_total` divided by catches plus runs.

### Next Gen season averages

**Files:** `data/next_gen_season_<season>.csv`
**Source:** NFL Next Gen Stats, through nflverse. **Script:** `scripts/advanced_stats.py`

**One row is** one player's average for the season so far. A finished season shows his full-season average. Only players with enough chances are listed: in 2026, 84 WRs, 36 TEs, 47 RBs and 41 QBs as of Dec 29, 2026. Columns for another role are blank, such as separation for a QB.

| Column | Meaning |
|---|---|
| `season` | Season year |
| `player_id` | Sleeper's player number |
| `gsis_id` | The NFL's player number |
| `name` | Player name |
| `position` | QB, RB, WR or TE |
| `nfl_team` | NFL team Next Gen Stats lists for him |
| `ngs_targets` | Targets this season |
| `ngs_separation` | Average yards to the nearest defender when the ball arrived |
| `ngs_cushion` | Average yards the defender lined up off him |
| `ngs_target_depth` | Average distance downfield of his targets |
| `ngs_team_air_yards_pct` | Percent of his team's air yards |
| `ngs_catch_pct` | Percent of targets caught |
| `ngs_yac` | Average yards after the catch |
| `ngs_expected_yac` | Average yards after the catch expected |
| `ngs_yac_over_expected` | The difference between those two |
| `ngs_carries` | Runs this season |
| `ngs_rush_efficiency` | Yards he ran in total for each yard gained; lower means more direct |
| `ngs_stacked_box_pct` | Percent of his runs against 8 or more defenders near the line |
| `ngs_time_behind_line` | Average seconds before he crossed the line of scrimmage |
| `ngs_expected_rush_yards` | Rushing yards an average back would have had |
| `ngs_rush_yards_over_expected` | His rushing yards above that |
| `ngs_rush_yards_over_expected_per_carry` | The same, per run |
| `ngs_carries_over_expected_pct` | Share of runs that beat what was expected, where 0.40 is 40% |
| `ngs_attempts` | Passes thrown this season |
| `ngs_time_to_throw` | Average seconds from snap to throw |
| `ngs_completed_air_yards` | Average distance downfield of his completions |
| `ngs_intended_air_yards` | Average distance downfield of all his passes |
| `ngs_air_yards_differential` | Completed minus intended air yards |
| `ngs_tight_window_pct` | Percent of passes with a defender within a yard of the receiver |
| `ngs_air_yards_to_sticks` | Average distance of his passes past the first-down marker; negative means short of it |
| `ngs_passer_rating` | NFL passer rating |
| `ngs_expected_completion_pct` | Completion percent expected for his throws |
| `ngs_completion_pct_over_expected` | His completion percent above that |

**Good to know:** each run replaces this file, so it only shows the season so far, not how it looked after an earlier week.

### Receiver roles

**Files:** `data/receiver_roles_<season>.csv`
**Source:** the NFL's weekly lineup tag, from nflverse weekly rosters, plus our player games. **Script:** `scripts/receiver_roles.py`

**One row is** one WR in one regular-season game he played on offense. The role on each row uses only the games up to that week, so his newest row is his current role.

| Column | Meaning |
|---|---|
| `season` | Season year |
| `week` | NFL week |
| `game_id` | The game |
| `player_id` | Sleeper's player number; blank for a few little-used players |
| `gsis_id` | The NFL's player number |
| `name` | Player name |
| `nfl_team` | His team in that game |
| `lined_up` | The NFL's tag for him that week: slot or outside; blank if it gave neither |
| `games_tagged` | Games so far with a slot or outside tag |
| `slot_games` | Games so far tagged slot |
| `targets` | Targets so far |
| `target_depth` | Average yards downfield of those targets; blank if he has none |
| `role` | slot, deep or outside; blank if the NFL hasn't tagged him yet |

**Good to know:** this is a sorting by role, not an exact slot percentage, which no free source we can save here provides. Receivers who split their time, such as Ladd McConkey, can land in outside. Early in the season, roles rest on very few games.

### Bailout points

**Files:** `data/bailout_points_<season>.csv`
**Source:** nflverse play-by-play and our player games, with the league's scoring rules from Sleeper. **Script:** `scripts/bailout_points.py`

**One row is** one player in one game, with exactly the same rows as [player games](#player-games). It shows how much of his score came from touchdowns, the 4th quarter and overtime.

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
| `opponent` | The other team |
| `league_points` | All his fantasy points in that game |
| `td_points` | Points from touchdowns alone, such as 6 for a rushing touchdown |
| `td_points_inside_5` | The part of that from plays that started 5 yards or less from the end zone |
| `fourth_quarter_points` | Everything he scored in the 4th quarter |
| `comeback_points` | The part of that from plays that started with his team behind by 9 or more |
| `overtime_points` | Everything he scored in overtime |

**Good to know:** the columns overlap, so don't add them up. A touchdown in overtime counts in both `td_points` and `overtime_points`. The 4th quarter and overtime columns can be negative, because of interceptions and lost fumbles. No game is marked as a bailout here.

### Game calls

**Files:** `data/game_calls.csv`
**Source:** Santi's decisions, typed in by hand. **Script:** none; `scripts/rb_ranking.py`, `scripts/wr_ranking.py`, `scripts/qb_ranking.py`, `scripts/te_ranking.py` and `scripts/manual_reviews.py` read it

**One row is** one call on which of a player's games count, made for a compelling reason. For a running back it replaces his last 5 healthy games, and for a receiver, quarterback or tight end his full season. See the rule for [running backs](rb-formula.md#when-something-big-changes), [receivers](wr-formula.md#which-games-count), [quarterbacks](qb-formula.md#which-games-count) and [tight ends](te-formula.md#which-games-count).

| Column | Meaning |
|---|---|
| `season` | Season the call is for |
| `player_id` | Sleeper's player number |
| `name` | Player name |
| `from_week` | Count his games from this week onward |
| `earlier_weeks` | Earlier weeks that count too, split by spaces, such as `5 6 7`; blank if none |
| `last_season_weeks` | Weeks from the season before that count too, split by spaces; blank if none |
| `while_out` | Sleeper's number for the teammate whose return ends the call; blank if it doesn't depend on one |
| `kind` | `situation change` or `eyeball test` |
| `reason` | Why the call was made; required |
| `made_on` | Date of the call |

### RB ranking

**Files:** `data/rb_ranking_<season>.csv`
**Source:** our own tables, plus nflverse weekly rosters for who is active. **Script:** `scripts/rb_ranking.py`

**One row is** one running back, ranked for the rest of the season. The [RB formula](rb-formula.md) explains the score. The expert ranks are FantasyPros', through DynastyProcess.

| Column | Meaning |
|---|---|
| `season` | Season year |
| `through_week` | The last week of games included |
| `rank` | Our rank, where 1 is best |
| `player_id` | Sleeper's player number |
| `gsis_id` | The NFL's player number |
| `name` | Player name |
| `nfl_team` | The team he plays for now |
| `injury_status` | Sleeper's status when the script ran; blank if none |
| `healthy_games` | His healthy games this season; at least 3 unless Santi made a call on him, and under 5 means the score is less reliable |
| `weeks_used` | The weeks that counted; one from the season before shows its year, such as `2025-11` |
| `workload` | Carries plus 1.9 times targets, per game |
| `expected_tds` | Touchdowns we'd expect per game |
| `score` | Workload plus 10 times expected touchdowns |
| `expert_rank` | The experts' rank at running back |
| `expert_date` | Date of those expert ranks |
| `gap` | Expert rank minus ours; a plus means we're higher on him |
| `your_call` | "yes" if one of Santi's calls is in force |
| `call_kind` | The kind of reason, from the call; blank without one |
| `call_reason` | Why, from the call; blank without one |
| `score_without_call` | His score on his last 5 healthy games; blank without a call |
| `rank_without_call` | His rank if no back had a call; blank without a call |

### RB handcuffs

**Files:** `data/rb_handcuffs_<season>.csv`
**Source:** our own tables, plus nflverse weekly rosters and play-by-play. **Script:** `scripts/rb_handcuffs.py`

**One row is** the next back up on one NFL team, ranked by how he should do if the starter goes down. The [RB formula](rb-formula.md#handcuff-ranking) explains the estimate. A team has no row if its next back already does too much beside the starter, or if the starter is out and the backup is starting now.

| Column | Meaning |
|---|---|
| `season` | Season year |
| `through_week` | The last week of games included |
| `rank` | Our rank among handcuffs, where 1 is the most expected points |
| `player_id` | Sleeper's player number |
| `gsis_id` | The NFL's player number |
| `name` | Player name |
| `nfl_team` | The team he plays for now |
| `injury_status` | Sleeper's status when the script ran; blank if none |
| `starter_id` | Sleeper's player number for the starter |
| `starter` | The starter he'd replace |
| `starter_status` | The starter's status on Sleeper; blank if none |
| `starter_workload` | The starter's workload in his last 5 healthy games |
| `workload_with_starter` | The handcuff's workload in the last 5 healthy games they both played |
| `shares_work` | "yes" if that is 10 or more |
| `games_without_starter` | His healthy games this season without the starter, leaving out any he left hurt |
| `workload_without_starter` | His workload in the last 5 of those; blank if none |
| `backup_share` | His share of the backups' work, where 0.60 is 60% |
| `takeover_workload` | Workload we'd expect if he takes over |
| `takeover_tds` | Touchdowns per game we'd expect if he takes over |
| `takeover_score` | Workload plus 10 times expected touchdowns |
| `expected_points` | Points in a typical game if he takes over |
| `next_back` | The back we'd expect to get the next most work; blank if none |
| `next_back_workload` | The workload we'd expect that back to get |

### WR ranking

**Files:** `data/wr_ranking_<season>.csv`
**Source:** our own tables, plus nflverse weekly rosters for who is active. **Script:** `scripts/wr_ranking.py`

**One row is** one wide receiver, ranked for the rest of the season. The [WR formula](wr-formula.md) explains the score. The expert ranks are FantasyPros', through DynastyProcess.

| Column | Meaning |
|---|---|
| `season` | Season year |
| `through_week` | The last week of games included |
| `rank` | Our rank, where 1 is best |
| `player_id` | Sleeper's player number |
| `gsis_id` | The NFL's player number |
| `name` | Player name |
| `nfl_team` | The team he plays for now |
| `injury_status` | Sleeper's status when the script ran; blank if none |
| `healthy_games` | His healthy games this season, at least 3 |
| `weeks_used` | The weeks that counted: all his healthy games, unless Santi made a call |
| `target_share` | His share of his team's targets, where 0.369 is 36.9% |
| `production` | Points per game from catches, yards and touchdowns, pulled toward the average |
| `team_pass` | His team's adjusted yards per attempt in those games |
| `team_pass_rank` | Where that would rank among the 32 teams, where 1 is best |
| `expected_tds` | Team passing touchdowns per game times his target share; not part of the score |
| `actual_tds` | Receiving touchdowns he scored per game |
| `score` | 30% target share, 40% production and 30% team passing, where 0 is an average relevant receiver |
| `expected_points` | Points in a typical game |
| `expert_rank` | The experts' rank at wide receiver |
| `expert_date` | Date of those expert ranks |
| `gap` | Expert rank minus ours; a plus means we're higher on him |
| `your_call` | "yes" if one of Santi's calls is in force |
| `call_kind` | The kind of reason, from the call; blank without one |
| `call_reason` | Why, from the call; blank without one |
| `rank_without_call` | His rank if no receiver had a call; blank without a call |
| `points_without_call` | His expected points on all his healthy games; blank without a call |

### QB ranking

**Files:** `data/qb_ranking_<season>.csv`
**Source:** our own tables, plus nflverse's schedule for team points and its weekly rosters for who is active. **Script:** `scripts/qb_ranking.py`

**One row is** one starting quarterback, ranked for the rest of the season. The [QB formula](qb-formula.md) explains the score. The expert ranks are FantasyPros', through DynastyProcess.

| Column | Meaning |
|---|---|
| `season` | Season year |
| `through_week` | The last week of games included |
| `rank` | Our rank, where 1 is best |
| `player_id` | Sleeper's player number |
| `gsis_id` | The NFL's player number |
| `name` | Player name |
| `nfl_team` | The team he plays for now |
| `injury_status` | Sleeper's status when the script ran; blank if none |
| `healthy_starts` | His healthy starts this season, at least 3 |
| `weeks_used` | The weeks that counted: all his healthy starts, unless Santi made a call |
| `passing_points` | Passing points per start, with touchdowns counted half as scored and half as expected; before average games are mixed in |
| `running_points` | Running points per start, counted the same way |
| `team_points` | Points his NFL team scored per start, from every source |
| `passing_tds` | Passing touchdowns he threw per start |
| `expected_passing_tds` | What an average quarterback would throw on the same passes |
| `rushing_tds` | Rushing touchdowns he scored per start |
| `expected_rushing_tds` | What an average runner would score on the same runs |
| `score` | 40% passing, 40% running and 20% team points, where 0 is an average relevant quarterback |
| `points_before_injuries` | Points in a typical game, before missing receivers count |
| `teammates_out` | Good receivers and tight ends who are out now, split by `;`; blank if none |
| `teammate_change` | Points taken off for them, less the credit for starts he already made without them |
| `expected_points` | Points in a typical game: `points_before_injuries` plus `teammate_change`. This sets the rank. |
| `expert_rank` | The experts' rank at quarterback |
| `expert_date` | Date of those expert ranks |
| `gap` | Expert rank minus ours; a plus means we're higher on him |
| `your_call` | "yes" if one of Santi's calls is in force |
| `call_kind` | The kind of reason, from the call; blank without one |
| `call_reason` | Why, from the call; blank without one |
| `rank_without_call` | His rank if no quarterback had a call; blank without a call |
| `points_without_call` | His expected points on all his healthy starts; blank without a call |

### TE ranking

**Files:** `data/te_ranking_<season>.csv`
**Source:** our own tables, plus nflverse weekly rosters for who is active. **Script:** `scripts/te_ranking.py`, using the code in `scripts/wr_ranking.py`

**One row is** one tight end, ranked for the rest of the season. The [TE formula](te-formula.md) explains the score. The expert ranks are FantasyPros', through DynastyProcess.

| Column | Meaning |
|---|---|
| `season` | Season year |
| `through_week` | The last week of games included |
| `rank` | Our rank, where 1 is best |
| `player_id` | Sleeper's player number |
| `gsis_id` | The NFL's player number |
| `name` | Player name |
| `nfl_team` | The team he plays for now |
| `injury_status` | Sleeper's status when the script ran; blank if none |
| `healthy_games` | His healthy games this season, at least 3 |
| `weeks_used` | The weeks that counted: all his healthy games, unless Santi made a call |
| `target_share` | His share of his team's targets, where 0.274 is 27.4% |
| `production` | Points per game from catches, yards and touchdowns, pulled toward the average |
| `team_pass` | His team's adjusted yards per attempt in those games |
| `team_pass_rank` | Where that would rank among the 32 teams, where 1 is best |
| `expected_tds` | Team passing touchdowns per game times his target share; not part of the score |
| `actual_tds` | Receiving touchdowns he scored per game |
| `score` | 35% target share, 50% production and 15% team passing, where 0 is an average relevant tight end |
| `expected_points` | Points in a typical game |
| `expert_rank` | The experts' rank at tight end |
| `expert_date` | Date of those expert ranks |
| `gap` | Expert rank minus ours; a plus means we're higher on him |
| `your_call` | "yes" if one of Santi's calls is in force |
| `call_kind` | The kind of reason, from the call; blank without one |
| `call_reason` | Why, from the call; blank without one |
| `rank_without_call` | His rank if no tight end had a call; blank without a call |
| `points_without_call` | His expected points on all his healthy games; blank without a call |

### Manual reviews

**Files:** `data/manual_reviews_<season>.csv`
**Source:** our own tables. **Script:** `scripts/manual_reviews.py`

**One row is** one running back or receiver flagged for one reason, for Santi to look at. A player flagged for two reasons has two rows. It never moves a rank. See [the rules](wr-formula.md#manual-reviews).

| Column | Meaning |
|---|---|
| `season` | Season year |
| `through_week` | The last week of games included |
| `group` | `share`, `trade` (any new team) or `teammate` |
| `order` | Order within the group, biggest change first |
| `player_id` | Sleeper's player number |
| `gsis_id` | The NFL's player number |
| `name` | Player name |
| `position` | RB or WR |
| `nfl_team` | The team he plays for now |
| `weeks_flagged` | The weeks behind the flag, split by spaces |
| `reason` | Why he was flagged, in a sentence |
| `rank_now` | His rank at his position; blank if he isn't ranked |
| `points_now` | His expected points in a typical game; blank if he isn't ranked |
| `expert_rank` | The experts' rank at his position; blank if they don't rank him |
| `recent_weeks` | The recent or matching games: his last two, his games with the new team, or his games without the teammate |
| `rank_recent` | His rank if only those games counted; blank with fewer than two |
| `points_recent` | His expected points if only those games counted; blank with fewer than two |
| `big_change` | For the teammate group: "yes" if his points move by 2 or more, or there are too few games to tell |
| `teammate` | Who is out; two names are split by ` / `, and the columns after this follow the same order |
| `teammate_status` | His status when the script ran |
| `expected_return` | How long he's expected to be out, from the news; blank if none is typed in |
| `source_name` | Who reported it |
| `source_url` | Link to the report |
| `source_date` | Date of the report |

### Expected changes

**Files:** `data/expected_changes_<season>.csv`
**Source:** our own tables. **Script:** `scripts/expected_changes.py`

**One row is** one running back or receiver whose points should drop because a teammate is coming back, or just did. It never changes his points or rank. See [the rules](build-guide.md#expected-changes).

| Column | Meaning |
|---|---|
| `season` | Season year |
| `through_week` | The last week of games included |
| `player_id` | Sleeper's player number |
| `gsis_id` | The NFL's player number |
| `name` | Player name |
| `position` | RB or WR |
| `nfl_team` | The team he plays for now |
| `when` | The team's next week, such as `Week 17`; `no sign yet` if the teammate isn't close; `next season` if only Week 17 is left and the teammate isn't close, or if the team has already played in Week 17 |
| `label` | `5+`, `3 to 5` or `size unknown`. Receivers always get `size unknown`. |
| `points_now` | His expected points in a typical game |
| `points_then` | His expected points with the teammate back; blank for receivers |
| `change` | The difference between the two; blank for receivers |
| `games_counted` | How many games his rank is based on |
| `games_without` | How many of those the teammate missed |
| `teammate_id` | The teammate's Sleeper player number |
| `teammate` | The teammate. If several qualify, the one closest to returning, then the one with the most work in the missed games. |
| `teammate_position` | RB, WR or TE |
| `teammate_status` | `already back`, `could be back`, or his injury status when the script ran |
| `teammate_last_week` | The last week he played |
| `teammate_role` | A back's workload per game, or a receiver's or tight end's share of team targets (0.20 is 20%) |
| `other_teammates` | Others who also qualify, split by ` / ` |

### Ranking history

**Files:** `data/ranking_history_<season>.csv`
**Source:** our own four rankings. **Script:** `scripts/accuracy.py`

**One row is** one player in our ranks, as they stood on one date. Santi's calls are included, because that's what the app showed. The first copy is from Jan 1, 2027.

| Column | Meaning |
|---|---|
| `season` | Season year |
| `saved_on` | The date the ranks were saved, US Eastern time |
| `position` | RB, WR, QB or TE |
| `rank` | His rank at his position that day |
| `player_id` | Sleeper's player number |
| `gsis_id` | The NFL's player number |
| `name` | Player name |
| `nfl_team` | His team that day |

### Accuracy

**Files:** `data/accuracy_<season>.csv`
**Source:** our own tables, the FantasyPros expert ranks by way of DynastyProcess, and nflverse's schedule and weekly rosters. **Script:** `scripts/accuracy.py`

**One row is** one player who was in both our ranks and the experts' on one Friday, with where he finished. See [the rules](build-guide.md#kpis).

| Column | Meaning |
|---|---|
| `season` | Season year |
| `week` | The week the lists were for |
| `list_date` | The date of the experts' list. Only games after it count. |
| `kind` | `saved` if our ranks were stored before the games, `rebuilt` if the formula was run later on the games played by then |
| `saved_on` | The date our ranks were saved; blank if rebuilt |
| `position` | RB, WR, QB or TE |
| `player_id` | Sleeper's player number |
| `gsis_id` | The NFL's player number |
| `name` | Player name |
| `nfl_team` | His team when the list came out |
| `our_list_rank` | His rank in our full list |
| `expert_list_rank` | His rank in the experts' full list |
| `counted` | "yes" if he counted in at least half of his team's games after that date |
| `our_rank` | Our rank for him among the players who counted; blank if he didn't |
| `expert_rank` | The experts' rank for him among the same players |
| `finish` | His rank by median weekly score among the same players |
| `median_points` | His median weekly score after that date |
| `games_counted` | Games that went into it, including 0s for games he sat out healthy |
| `team_games` | Games his team played after that date, in finished weeks |

### Teammate news

**Files:** `data/teammate_news.csv`
**Source:** news reports, read by Claude and typed in. **Script:** none; `scripts/manual_reviews.py` and `scripts/qb_ranking.py` read it

**One row is** one report on how long an injured player is expected to be out.

| Column | Meaning |
|---|---|
| `season` | Season of the injury |
| `player_id` | Sleeper's player number |
| `name` | Player name |
| `last_played` | The last week he had played when the row was typed in; the report stops counting if he plays after that |
| `out_for_weeks` | "yes" if he may miss several weeks or the season, "no" if someone checked and he isn't hurt that badly. A player on injured reserve counts either way. |
| `expected_return` | How long he's expected to be out, in a few words. The QB ranking looks for the word "season" here, so use it only when he's done for the season. |
| `source_name` | Who reported it |
| `source_url` | Link to the report |
| `source_date` | Date of the report |

## Printed, not saved

`scripts/rb_ranking.py` also prints the backs who may be worth a call. `scripts/manual_reviews.py` prints the absent players whose news needs a check.


The [League standings](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/actions/workflows/standings.yml) button runs `scripts/standings.py`, which prints the regular-season standings from Sleeper. It has no schedule and saves no table.

## Not in the data yet

Nothing is waiting. Every item on Santi's list of missing data has been added.
