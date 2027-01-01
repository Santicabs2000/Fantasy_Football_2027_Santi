# Build guide and assumptions

How this project's GitHub setup works, how it was built, and every assumption behind the data, with the reason for each.

Its companions are the [data guide](data-guide.md), which lists every source, table and column, and the [RB formula](rb-formula.md), [WR formula](wr-formula.md), [QB formula](qb-formula.md) and [TE formula](te-formula.md), which explain how players get ranked.

**When a rule changes, this page shows the current rule.** Older versions that matter are under [Changed or dropped](#changed-or-dropped).

## How it works

1. **The repository** is this online folder. It holds the scripts, the data and these documents, and GitHub keeps every past version of each file.
2. **Scripts** are text files of instructions, written in Python. Each one downloads something, tidies it and saves a table.
3. **A workflow** tells GitHub when to run the scripts. GitHub uses its own computers, so nothing runs on a laptop.
4. **The tables** are CSV files in the `data` folder, which open like a simple spreadsheet.
5. **The app** is one web page built from those tables after every run. [The web app](#the-web-app) explains it.

**How a change gets made:** Claude makes it on a separate copy called a *branch* and opens a *pull request*, a page showing exactly what would change. GitHub tests it. Nothing reaches the main copy until Santi presses **Merge**. The one exception is the daily run, which saves fresh data by itself.

### Scripts

The daily run uses the first eighteen, in this order, because later ones read what earlier ones saved.

| Script | What it does |
|---|---|
| `rosters.py` | Saves current rosters, a dated copy, and the player list |
| `stats.py` | Saves player games and injury reports, and checks our points against Sleeper's |
| `history.py` | Saves weekly rosters and every add, drop and trade |
| `weather.py` | Saves each game's weather and marks steady rain |
| `skip_games.py` | Lists the games the rankings should skip |
| `expert_ranks.py` | Saves the experts' newest rest-of-season ranks |
| `advanced_stats.py` | Saves every advanced stat we could get for free, and Next Gen season averages |
| `receiver_roles.py` | Sorts each WR into slot, deep or outside |
| `bailout_points.py` | Splits each player's points into touchdowns, 4th quarter and overtime |
| `rb_ranking.py` | Ranks running backs, applies Santi's calls and suggests backs worth a look |
| `rb_handcuffs.py` | Ranks the backups who would do best if their starter went down |
| `wr_ranking.py` | Ranks wide receivers and applies Santi's calls |
| `qb_ranking.py` | Ranks starting quarterbacks, applies Santi's calls and takes points off for missing receivers |
| `te_ranking.py` | Ranks tight ends with the code in `wr_ranking.py` and its own numbers, and applies Santi's calls |
| `manual_reviews.py` | Lists running backs and receivers whose rank may need a look |
| `practice_reports.py` | Saves how much each player practiced on each day before a game |
| `expected_changes.py` | Lists players whose points should drop when a teammate is back |
| `accuracy.py` | Saves our ranks, and compares them and the experts' with where players finished |
| `standings.py` | Prints the standings; not part of the daily run |
| `sleeper.py` | Shared code for talking to Sleeper; holds the league ID |
| `check_docs.py` | Checks that these two documents match the data, scripts and app files |

The app's own files are in the `app` folder:

| File | What it does |
|---|---|
| `build.py` | Puts the tables into the page, and checks that the page's numbers match the rankings |
| `qb.py` | Splits each quarterback's starts into passing, running and team points |
| `trades.py` | Works out the experts' points and the last-three-games tags for the Trades page |
| `young.py` | Lists the young draft picks on the Stashes page |
| `young_notes.py` | What's holding each young player back, written by hand |
| `kpi.py` | Works out the hit rates, biggest hits and biggest misses on the KPIs page |
| `formulas.py` | Works out the examples on the "How it works" page |
| `template.html` | The page's design, buttons and wording |
| `notes.json` | Hand-written news beside some "Drop expected" labels |
| `draft_picks.csv` | Rounds 1 to 4 of the 2025 and 2026 NFL drafts |
| `icon.png`, `manifest.json` | The Home Screen icon and name |

### Workflows

| Workflow | File | When it runs |
|---|---|---|
| Update league data | `rosters.yml` | Daily at 3:30 AM Eastern, or from its button |
| Publish the app | `app.yml` | After every "Update league data" run, when a change to the app is merged, or from its button |
| League standings | `standings.yml` | Only from its button |
| Check the documents | `docs.yml` | On every pull request |

The first three also run as a test on pull requests that change their files. A test never saves data or publishes the app.

### How it was built

| Pull request | Date | What it added |
|---|---|---|
| [1](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/1) | Dec 29, 2026 | League standings, to prove the Sleeper connection worked |
| [2](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/2) | Dec 29, 2026 | Rosters and the player list |
| [3](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/3) | Dec 29, 2026 | Player games, injury reports and the daily schedule for rosters |
| [4](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/4) | Dec 29, 2026 | One daily run for everything |
| [5](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/5) | Dec 29, 2026 | Daily roster copies, weekly rosters and moves |
| [6](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/6) | Dec 29, 2026 | Separate files for each season |
| [7](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/7) | Dec 29, 2026 | Game weather and the steady-rain rule |
| [8](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/8) | Dec 29, 2026 | Games a player left hurt or never played on offense |
| [9](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/9) | Dec 29, 2026 | Rain games judged like left-hurt games, in one list |
| [10](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/10) | Dec 29, 2026 | These two documents and the check that keeps them current |
| [11](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/11) | Dec 29, 2026 | NFL playoff games left out of player games and injury reports |
| [12](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/12) | Dec 29, 2026 | Expert ranks for 2026 |
| [13](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/13) | Dec 29, 2026 | Advanced stats for 2026 |
| [14](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/14) | Dec 29, 2026 | Receiver roles for 2026 |
| [15](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/15) | Dec 29, 2026 | Each player's age |
| [16](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/16) | Dec 29, 2026 | Seasons 2020 to 2025 |
| [17](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/17) | Dec 29, 2026 | Goal-line touches, 2020 to 2026 |
| [18](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/18) | Dec 29, 2026 | Fixes from a full check of the data and these documents |
| [19](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/19) | Dec 29, 2026 | Bailout points, 2020 to 2026 |
| [20](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/20) | Dec 30, 2026 | The RB formula document |
| [21](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/21) | Dec 30, 2026 | The TD adjustor in the RB formula document |
| [22](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/22) | Dec 30, 2026 | Team environment and coaching left out of the RB formula |
| [23](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/23) | Dec 30, 2026 | The RB ranking, and Santi's calls on which games count |
| [24](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/24) | Dec 30, 2026 | The RB ranking in the daily run |
| [25](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/25) | Dec 30, 2026 | Calls that use last season's games, and players who can't return left out |
| [26](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/26) | Dec 30, 2026 | The workload trend for the web app, shown at 30% |
| [27](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/27) | Dec 30, 2026 | The handcuff ranking |
| [28](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/28) | Dec 30, 2026 | The starter's missed games in the handcuff ranking |
| [29](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/29) | Dec 30, 2026 | Day-by-day practice reports |
| [30](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/30) | Dec 31, 2026 | The WR ranking, Santi's four receiver calls and the manual review list, all in the daily run |
| [31](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/31) | Dec 31, 2026 | The plan for a daily news check on injured teammates, in the documents |
| [32](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/32) | Dec 31, 2026 | The expected changes when a teammate is back, in the daily run |
| [33](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/33) | Jan 1, 2027 | The QB ranking and Santi's call on Cam Ward, in the daily run |
| [34](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/34) | Jan 1, 2027 | The right week on expected changes while a week is under way |
| [35](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/35) | Jan 1, 2027 | The TE ranking and Santi's call on Tyler Warren, in the daily run |
| [36](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/36) | Jan 1, 2027 | Handcuffs ranked only on points, without backs who are already starting |
| [37](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/37) | Jan 1, 2027 | The web app, rebuilt after every data run |
| [38](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/38) | Jan 1, 2027 | The KPIs page with its week-by-week view, and the accuracy check in the daily run |
| [39](https://github.com/Santicabs2000/Fantasy_Football_2027_Santi/pull/39) | Jan 1, 2027 | The app's name, and a new trend arrow for WRs and TEs |

Dates are US Central time.

## Assumptions

**Who** shows whose call it was:

- **Santi:** he decided it.
- **Agreed:** Claude suggested it and Santi said yes.
- **Default:** Claude picked it while building. Santi hasn't been asked about it directly, so these are the ones most worth questioning.

Any of them can be changed. To discuss one, use its code, such as W3.

The test results quoted below came from one-off analyses done while building. Their code isn't saved in this repository, so they can't be re-run from here.

### Setup

| # | Assumption | Why | Who |
|---|---|---|---|
| A1 | The repository is public | GitHub's free web hosting for the app needs it. The tradeoff is that anyone can see the league's team names, usernames and moves. | Santi |
| A2 | Everything runs online | Nothing to install, and the laptop can be off | Agreed |
| A3 | Everything refreshes daily at 3:30 AM Eastern, including each data set added later, the RB, handcuff, WR, QB and TE rankings, the manual reviews and the accuracy check | Moves from the day before show up by morning. The first scheduled run, on Dec 30, 2026, saved its data but started 45 minutes late. | Santi |
| A4 | One run does everything, one at a time | Two runs saving at the same moment could block each other | Default |
| A5 | If one part fails, the rest still saves | One broken source shouldn't cost us the others | Default |
| A6 | Each season has its own files | Santi asked that 2027 never erase 2026. Tested with a pretend 2027 season: all 2026 files stayed the same. | Agreed |
| A7 | A download that's missing saved weeks is rejected | A source having a bad day shouldn't erase good data. It only catches whole missing weeks, not missing players. | Default |
| A8 | Tables are CSV files, and the data scripts use only what comes with Python | GitHub can display them, and there are no add-ons to break. The app is the exception: it also needs numpy, a math add-on, kept at one version. | Default |
| A9 | Missing data gets added one item at a time, each merged before the next | Easier to follow and check | Santi |

### Rosters and moves

| # | Assumption | Why | Who |
|---|---|---|---|
| R1 | Only QBs, RBs, WRs and TEs are saved | The league has no kickers or defenses | Default |
| R2 | History sits in two folders: dated daily copies, and the season by week | They answer different questions: what a day looked like, and what happened each week | Santi |
| R3 | The player list is pulled once a day | Sleeper asks for that. A second run the same day reuses the morning's injury statuses, unless a newly rostered player is missing from the list. | Default |
| R4 | "Today" means the date in US Central time | That's Santi's time zone | Default |
| R5 | A second run on the same day replaces that day's copy | One clean copy per day | Default |
| R6 | A player who loses his NFL team stays on the player list | Old moves keep showing his name | Default |
| R7 | Weekly rosters cover finished weeks only | Lineups can still change in the current week | Default |
| R8 | Past weeks show today's team names, and players' current positions | One name per team is easier to follow | Default |
| R9 | Bench and IR are combined for past weeks | Sleeper doesn't record past IR. Santi was told and is fine with it, since the daily copies show IR from now on. | Agreed |
| R10 | Only completed moves are saved | A losing waiver claim didn't change a roster | Default |

**Checked when built:** starters' points added up to Sleeper's team score for all 192 team-weeks, and all 190 players who changed hands ended up where the rosters said (PR 5).

### Player games and injury reports

| # | Assumption | Why | Who |
|---|---|---|---|
| P1 | Points are calculated from the league's own scoring rules | Rankings should use the scoring he plays with. They matched Sleeper on 2,672 of 2,672 rostered player-weeks in Weeks 1 to 16. | Default |
| P2 | The league's 1-point rules for special-teams forced fumbles and recoveries are left out | They rarely apply to these positions, and none has caused a mismatch so far | Default |
| P3 | Players are matched by ID, never by name, except in the practice reports (P18) | Names repeat and get spelled differently. Three little-used players in 2026 have no Sleeper ID, and none was on a league roster. | Default |
| P4 | If he played on offense but recorded nothing, the game counts as a zero | Leaving it out would make his median look too high | Default |
| P5 | A game he missed has no row | Missing a game isn't the same as playing badly | Default |
| P6 | Sleeper's position wins over nflverse's, and fullbacks count as RBs | Sleeper decides who can start where | Default |
| P7 | A blank stat is saved as 0 | Simpler to calculate with. The catch is that a stat the source is missing looks like a real 0. | Default |
| P8 | A blank snap count stays blank | It isn't known to be 0. Usually it isn't published yet. The one exception so far is Nyheim Hines in Weeks 6 and 7 of 2025, when he only returned kicks, so those two games still count as zeros. | Default |
| P9 | Sleeper's team codes are used everywhere | nflverse calls the Rams LA, and Sleeper calls them LAR | Default |
| P10 | If the game report lists no injury, the practice report's injury is used | It fills blanks for players who were expected to play | Default |
| P11 | Only the NFL regular season is saved, not the playoffs | The fantasy league is over by then, and playoff games would shift players' medians | Default |
| P12 | Age is saved for the rankings to use | Santi wants the rankings to consider it. How much it counts isn't decided. | Santi |
| P13 | Age is measured on the day of each game | A test of an old season then sees how old he was at the time | Default |
| P14 | If nflverse has no Sleeper ID for a player, RotoWire's ID links him | nflverse can be slow to add rookies. Both it and Sleeper list RotoWire's number, and it agreed with the direct link for more than 99% of players who have both. It linked six more players in 2026, such as Matt Hibner. | Default |
| P15 | A player listed twice on one week's injury report keeps only his newest listing | It happens after a trade or a late change, such as Questionable becoming Out. It affected three rows from 2020 to 2026. | Default |
| P16 | A game he played only on defense counts as 0 offensive snaps | Travis Hunter did this in Week 4 of 2026. The skip list then removes it (S6). | Default |
| P17 | Day-by-day practice comes from russellkt's free archive | nflverse only keeps the last practice day of each week, and Santi wants to see all three. The archive allows reuse with credit. One person runs it, so it could stop. If it does, only this table stops updating. | Agreed |
| P18 | Practice reports are matched by name, within one team and one week | The archive has no player numbers. Every QB, RB, WR and TE it listed in Weeks 1 to 16 of 2026 was found on his team's roster. | Default |
| P19 | "Not listed" is saved separately from a full practice, and from "no record" | Not being listed usually means healthy, but doesn't prove he practiced. "No record" means the archive missed that day, so nothing is known. | Default |
| P20 | The three days are the 4th, 3rd and 2nd before a Saturday, Sunday or Monday game, and the last three before any other | Those are the days teams usually report. A Thursday game's first two fall on Monday and Tuesday, which the archive doesn't cover, so they always say "no record". | Default |
| P21 | A copy made before 15:00 UTC (10 or 11 AM Eastern) counts for the day before | The page still shows the previous day's practice overnight. Copies for Sunday to Tuesday are ignored, because the page still shows the week before. | Default |
| P22 | An answer already saved is kept if the archive later loses that day | The archive is outside our control | Default |

**Practice reports, checked when built:** the last practice day matched nflverse for all 1,576 listed players in Weeks 1 to 16 where both had an answer. Across all three days, 97% of 3,563 answers in Weeks 1 to 14 matched a second daily list, which was only used to check and isn't saved here. About 11% of active players' practice days have no record.

**Does age matter?** Some, on top of the usual drop after a good stretch. These are changes in median points for players who were fantasy-relevant (a median of 14 for QBs, 8 for RBs and WRs, 6 for TEs), 2018 to 2026.

| | Next season, under 26 | Next season, 28 and older | Later the same season, under 28 | Later the same season, 28 and older |
|---|---|---|---|---|
| QB | -0.9 | -2.3 | -1.5 | -2.5 |
| RB | -1.3 | -2.8 | -1.5 | -2.3 |
| WR | -1.1 | -2.9 | -1.8 | -2.6 |
| TE | -1.5 | -1.6 | -1.1 | -0.9 |

The next-season numbers leave out players who missed most of that season. The same-season gaps between younger and older players are small enough to be chance.

### Weather

**The rule:** a game counts as steady rain if at least 1 mm (0.04 inches) fell in **each** of its first three hours. Four 2026 games qualified as of Dec 29: Browns at Jets, Falcons at Bucs, Chiefs at Bills and Texans at Eagles.

| # | Assumption | Why | Who |
|---|---|---|---|
| W1 | Only lasting bad weather matters, not a short burst | Santi's idea, and the test backed it (below) | Santi |
| W2 | The cutoff is 1 mm in each of the first three hours | That group had the clearest drop in scoring | Agreed |
| W3 | Wind doesn't count | The drop in dry 20+ mph wind was small and unclear | Santi |
| W4 | Snow counts the same as rain, measured as melted water | Both are steady precipitation. Santi was told he could object. | Default |
| W5 | Cold doesn't count | By itself it showed no clear effect | Default |
| W6 | "The game" means its first three hours | About the length of a game. Rain only at the very end is missed. | Default |
| W7 | An airport near the stadium stands in for the stadium | That's where the hourly gauges are. Rain at the stadium can differ. | Default |
| W8 | The first reading used comes at least 30 minutes after kickoff | Each reading covers the hour before it | Default |
| W9 | A blank rain amount means dry | The airports leave it blank when nothing fell | Default |
| W10 | One hour under 1 mm settles it as "no", even if another hour is missing | Every hour has to qualify | Default |
| W11 | London games use Heathrow; other overseas games stay blank and count normally | No hourly rain amounts were found for Rio or Mexico City, and the other cities haven't been looked up | Default |
| W12 | Once a game has an answer, it isn't looked up again | Past weather rarely changes. A later NOAA correction would be missed. | Default |
| W13 | A neutral-site game counts as overseas unless it was at another NFL team's stadium | nflverse calls some open stadiums abroad domes, and lists every 2025 game abroad at the home team's own stadium. The three 2025 London games are named in the script for that reason. | Default |

**Evidence:** average change in PPR points against a player's own median, compared with dry, calmer outdoor games, 2018 to 2026.

| Weather in the first three hours | QB, WR, TE | RB |
|---|---|---|
| Any rain in only one hour | -1.0 | no clear change |
| Any rain in all three hours | -2.3 | -1.3 |
| At least 1 mm in all three hours | **-3.4** | **-2.1** |
| Dry, wind averaging 20+ mph | -0.7 (unclear) | no clear change |

**What isn't proven:** rain lowers scores, but in an earlier test, leaving out a wider group of bad-weather games didn't make predictions better. They missed by 4.2 points without those games and 4.1 with them.

### Games to skip

**The rules:**

1. **Left hurt** means either of these:
   - He played **half his usual snaps or less**, and there's a sign of injury: a play-by-play note, a new listing on the next injury report or injured reserve, or a repeat listing and a missed next game.
   - He played **50% to 75%** of his usual snaps, the play-by-play says he was injured, and he didn't return.
2. **Left-hurt and steady-rain games** are removed only if he scored **below his usual**. Good games count.
3. **Games with no offensive snaps** are always removed.

| # | Assumption | Why | Who |
|---|---|---|---|
| S1 | Only bad left-hurt games are removed | A good score in a shortened game still says something real; a low one says little | Santi |
| S2 | Rain works the same way as left hurt | One consistent rule | Santi |
| S3 | "Bad" means below the median of his other games | Our reading of Santi's word "bad". He was told and didn't object. | Default |
| S4 | A snap drop needs an injury sign beside it | On snaps alone, 170 games in 2026 would be flagged, and 110 had no injury sign. Most looked like role changes. | Agreed |
| S5 | The cutoffs are 50% and 75% of his usual snaps | Players hurt between those marks scored about 2.5 points below their median. Above 75%, they scored about the same as usual. | Agreed |
| S6 | Games with no offensive snaps never count | They're mostly kick returners, and would drag medians down | Agreed |
| S7 | "Usual" is the median of his other games this season with an offensive snap | One odd game barely moves a median. Those other games can include ones that are also removed. | Default |
| S8 | He needs at least two other games | With fewer, there's no "usual". This left out three injury games in 2026. | Default |
| S9 | The left-hurt check skips players who usually play under 40% of snaps | Part-timers' snaps swing a lot without an injury | Default |
| S10 | A quarterback is checked for left hurt only if he started | Backups finishing a game would be flagged by mistake | Default |
| S11 | Rest, personal and illness listings aren't injuries | They don't show he was hurt in the game | Default |
| S12 | A later pass, run or target means he came back | The play-by-play doesn't always note a return | Default |
| S13 | A player hurt in a rain game is listed once, as left hurt | Both reasons lead to the same test | Default |
| S14 | The latest week can still change | Some signs only appear in the next injury report | Default |
| S15 | The COVID list isn't an injury | In 2020 and 2021, players went on a reserve list for the virus. We read nflverse's code R59 as that list, because it only appears in those two seasons. | Default |

**What isn't proven:** removing left-hurt games didn't clearly improve predictions, and the samples were small. The case for it is fairness. Keeping the good ones raised medians by less than 0.1 points (2022 to 2026).

### Expert ranks

**What they're for:** showing exactly how far our rank for a player is from the experts'. Two spots is little; ten is a lot.

| # | Assumption | Why | Who |
|---|---|---|---|
| E1 | The ranks are saved here, in the public repository | The project is personal and non-commercial, and the ranks are already public. FantasyPros' terms allow personal use but require a commercial plan to redistribute, so this is a gray area Santi knows about. If FantasyPros or DynastyProcess objects, take the file down. | Santi |
| E2 | The source is DynastyProcess's free copy of FantasyPros' consensus | It's free, has history back to 2020, and matched 159 of the 164 players on league rosters. The other five were on IR. | Agreed |
| E3 | We use rest-of-season ranks, not weekly ones | Our rankings predict the rest of the season | Default |
| E4 | The full PPR lists are used | The league gives 1 point per catch | Default |
| E5 | Kickers and defenses are taken out before numbering the overall list | The league has neither | Default |
| E6 | Players are numbered by the experts' average rank | That's what "consensus" means here | Default |
| E7 | A set belongs to the first week that isn't finished on its date | Friday's ranks are made for that weekend's games. The Thursday game may already be over. | Default |
| E8 | Every weekly set is kept | Testing needs to know what experts thought at the time | Default |
| E9 | Our gap will be measured in exact spots | A yes-or-no label hides whether it's two spots or ten | Santi |
| E10 | A player the experts ranked at two positions keeps both rows | Both ranks are real. It only happened in 2021 and 2022, to Cordarrelle Patterson and Demetric Felton Jr., as RB and WR. | Default |

**The score to beat:** how well each method's order matched players' later medians, on a scale where 1 is perfect and 0 is no better than guessing. Checked after Weeks 4, 7 and 10 of 2020 to 2026.

| | Experts | A player's median so far |
|---|---|---|
| QB | 0.48 | 0.42 |
| RB | 0.58 | 0.48 |
| WR | 0.52 | 0.38 |
| TE | 0.43 | 0.31 |

### Advanced stats

| # | Assumption | Why | Who |
|---|---|---|---|
| V1 | Save every stat we can get now, and choose later which ones the rankings use | A wide net first. What's useful gets decided with testing. | Santi |
| V2 | They get their own file, with the same rows as player games | Player games stays small enough to read | Default |
| V3 | A stat a source doesn't have stays blank, not 0 | Otherwise a missing drop count would look like perfect hands | Default |
| V4 | "Deep" means 20 or more yards downfield | A common cutoff | Default |
| V5 | A play is "successful" if it raised the team's expected points | It's nflverse's own definition, and accounts for down and distance | Default |
| V6 | "Stuffed" means no gain or a loss. Kneel-downs are left out, and scrambles count as runs. | A kneel-down isn't a real run | Default |
| V7 | Two-point tries are left out of the stats we count ourselves | Box scores leave them out too | Default |
| V8 | A "stacked box" is 8 or more defenders near the line | The NFL's own Next Gen Stats uses 8 | Default |
| V9 | Expected points use this league's scoring | So they compare directly with his real points | Default |
| V10 | Next Gen season averages are saved beside the weekly numbers | Weekly separation is missing for over half of WR games | Default |
| V11 | Pro Football Reference stats are saved here, in the public repository | It's the only free source we found for broken tackles and yards before or after contact. Its terms restrict using its data to build databases or tools, so this is a gray area Santi knows about. If it objects, take the `pfr_` columns out. | Santi |
| V12 | Chances near the end zone are saved | Santi wants goal-line touches in the RB formula. How much they count gets decided later. | Santi |
| V13 | They're counted from 20, 10 and 5 yards out | Three cutoffs let testing pick one. The 20 is what people call the red zone. | Default |
| V14 | Quarterback runs count in the team's goal-line total | A QB who runs it in himself takes those chances from the RB | Default |
| V15 | Each player's row also has his team's total | It's needed to work out his share | Default |

**Checked when built:** FTN's targets matched the box score for every player in every charted game. Average expected points came to 8.7 a game, against 8.6 actually scored. The two sources for drops, FTN and Pro Football Reference, counted 591 and 592 in the games both had. Yards before and after contact add up to total rushing yards.

Runs from inside the 5 matched a separate count of the play-by-play in every season.

**What goal-line runs are worth:** a run from inside the 5 scored a touchdown about 42% of the time, 2020 to 2026. An RB's share of them carries over somewhat from the first half of a season to the second (0.40 on the scale below). That's about the same as his rushing touchdowns per game (0.38).

**Which ones say something about the player?** A stat that's similar from one year to the next is more likely skill or role, and one that jumps around is mostly luck. On this scale 1 is identical and 0 is no link, 2022 to 2026.

| Stat | Year to year |
|---|---|
| WR target depth | 0.75 |
| WR target share | 0.70 |
| WR separation | 0.63 |
| WR yards after the catch over expected | 0.33 |
| RB yards before contact | 0.21 |
| Drops | 0.14 |
| RB fumbles per touch | 0.14 |
| RB broken tackles per run | 0.10 |
| RB yards after contact | 0.05 |
| RB rushing yards over expected | 0.05 |

### Receiver roles

**The rule,** checked in this order:

1. **Slot:** the NFL tagged him as a slot receiver in at least a quarter of his games.
2. **Deep:** his targets average 13 or more yards downfield.
3. **Outside:** everyone else.

| # | Assumption | Why | Who |
|---|---|---|---|
| L1 | WRs are sorted into slot, deep and outside | Closest to the X, slot and deep threat split Santi described | Santi |
| L2 | Slot means tagged slot in 25% of his games | Santi picked the roles with a 50% cutoff. The check below showed it missed many slot receivers, so Claude lowered it and told him. | Default |
| L3 | Deep means an average target 13+ yards downfield | It picks out about a quarter of the regular WRs, such as Rome Odunze and Christian Watson | Agreed |
| L4 | Deep needs at least 10 targets | With fewer, one long throw decides the average | Default |
| L5 | A slot receiver stays slot even if his targets are deep | Each WR needs one role | Default |
| L6 | Each week's role uses only the games up to then | A test of an old week shouldn't see the future | Default |
| L7 | Games without a slot or outside tag are left out of the slot count | We don't know where he lined up. In 2026, about one game in eight has neither tag, mostly little-used players. From 2020 to 2025 it was 3% to 4%. | Default |

**Checked when built:** compared with the slot percentages ESPN printed for 96 WRs in its Week 17 matchup sheet, counting 45% or more as a slot receiver. ESPN's numbers were only used to check, and aren't saved here.

| Slot cutoff | Same answer as ESPN | Slot receivers found, of 30 |
|---|---|---|
| 50% of games | 86% | 17 |
| 25% of games | 92% | 26 |

The 25% was picked using this same list, so it may do a little worse on other seasons. It still misses Ladd McConkey, Parker Washington, Luther Burden III and Deebo Samuel.

**What isn't proven:** a separate formula for each role didn't predict players' later medians better. It missed by 3.46 points, against 3.43 for one formula (2018 to 2026). The WR ranking uses one formula for every role (T14 in the [WR formula](wr-formula.md)).

### Bailout points

**What they're for:** Santi sees a game saved by touchdowns, overtime or a late comeback as a reason to sell a player, not to expect more.

| # | Assumption | Why | Who |
|---|---|---|---|
| B1 | Points from touchdowns, the 4th quarter and overtime are saved for every game | Santi wants to spot bailout games | Santi |
| B2 | Only the points are saved, with no cutoff or label | Santi suggested 40% of points from touchdowns for WRs and RBs. The final cutoffs aren't settled. | Default |
| B3 | Touchdown points leave out the yards and the catch on the same play | Those are earned like any others | Default |
| B4 | A "comeback" play starts with his team 9 or more behind in the 4th quarter | Nine points takes more than one score | Default |
| B5 | A short touchdown starts 5 yards or less from the end zone | It matches the goal-line touches | Default |

**Checked when built:** adding up every play gave the player's real points in 46,886 of 46,916 games. The other 30 are off by 2 points or less, mostly from fumbles and plays with several laterals.

**Do bailout games come before a drop?** This compares WR and RB games of 15 or more points with other games of about the same score, by players with a similar median before it. It shows the difference in points per game over his next four games, 2020 to 2026.

| In that game | Games | Next four games |
|---|---|---|
| Touchdowns were over 40% of his points | 496 | **-1.2** |
| The same, with most of those points from inside the 5 | 312 | -1.5 |
| The same, with most of them from farther out | 184 | -0.7 |
| Overtime was over 25% | 32 | **-2.3** (few games) |
| 4th quarter was over 40% | 780 | no difference |
| Comeback points were over 25% | 419 | -0.4 (unclear) |

The gap between short and long touchdowns could be chance.

### Earlier seasons

| # | Assumption | Why | Who |
|---|---|---|---|
| H1 | 2020 to 2025 are loaded | Six seasons to test formulas on, and the free expert ranks start in 2020 | Agreed |
| H2 | Player rankings will use only 2025 and 2026; older seasons are for testing | Santi doubts a player who was irrelevant for two years comes back. Of 858 relevant player-seasons from 2021 to 2026, 29 were a comeback like that. | Santi |
| H3 | Older seasons use this league's 2026 scoring | Points then compare fairly across seasons | Default |
| H4 | They follow the same rules and cutoffs as 2026 | A test only counts if the data is built the same way | Default |
| H5 | They were loaded once and aren't in the daily run | Finished seasons rarely change. A later correction would be missed. | Default |
| H6 | A player's position is his current one on Sleeper, if he's on its list | The same rule as 2026 (P6). A player who changed positions shows his new one in old seasons. | Default |

**To load one again,** run each script with the year after it, such as `python3 scripts/stats.py 2025`, in this order: `stats.py`, `weather.py`, `skip_games.py`, `advanced_stats.py`, `receiver_roles.py`, `bailout_points.py`. Expert ranks are the exception: the older ones came from DynastyProcess's archive with a one-off script that isn't saved here.

**Checked when built:** every season has all its games and no duplicates. FTN's targets add up to the box score's in every season it covers. Changing the scripts left every 2026 table the same.

**Things to know when testing:**

- **Slot receivers were tagged more often in older seasons.** The NFL tagged a WR as slot in 29% of games in 2020 and 17% in 2026. The 25% cutoff was only checked on 2026.
- **Before 2024, some left-hurt games may be wrong.** Without a note saying a player returned, one who came back but never touched the ball looks like he stayed out.

### RB ranking

The formula and its assumptions are in the [RB formula](rb-formula.md). Santi's calls live in `data/game_calls.csv`, which is typed in rather than downloaded, so no script changes it.

**Checked when built:** without the call, the scores match the separate code used for testing, back by back.

The handcuff ranking is a second list. It uses the same data and points formula as the RB ranking. Its rules and test are in the [same document](rb-formula.md#handcuff-ranking).

### WR ranking and manual reviews

The formula, the review rules and their assumptions are in the [WR formula](wr-formula.md). The WR ranking reads the same `data/game_calls.csv` as the RB ranking, and each script uses only the calls for its own position.

`data/teammate_news.csv` is typed in from news reports, because no free source we use gives return dates. It holds a few words and a link for each report, not the article.

**Checked when built:** the ranks and points matched the separate code used for testing, receiver by receiver, and so did the review list. Reading only the running backs' calls left the RB ranking exactly as it was.

### QB ranking

The formula and its assumptions are in the [QB formula](qb-formula.md). It reads the same `data/game_calls.csv`, and it gets each team's points from nflverse's schedule. It also reads `data/teammate_news.csv` to learn whether a missing receiver is done for the season.

**Checked when built:** the 27 quarterbacks came out in the order Santi approved on Jan 1, 2027, and pretending Carnell Tate was ruled out moved Cam Ward from 12th to 14th.

### TE ranking

The formula and its assumptions are in the [TE formula](te-formula.md). It reads the same `data/game_calls.csv`. The steps are the receivers' steps, so `te_ranking.py` holds only the tight ends' numbers and `wr_ranking.py` does the work.

**Checked when built:** the top ten came out in the order Santi approved on Jan 1, 2027, apart from his call, which moves Tyler Warren from 8th to 4th. The WR ranking file didn't change at all.

### Expected changes

The script starts from the teammates. It finds every running back, receiver and tight end with a real role who is hurt or just came back. Then it checks who on that team is ranked on games without him.

- **Running backs:** change = 1 - 0.38 x the teammate's workload per game x the share of counted games he missed. Workload is carries plus 1.9 x targets. A drop of 3 to 5 points or of 5+ gets a label; anything smaller doesn't.
- **Receivers:** "size unknown" when a teammate with a real share of the targets missed at least 60% of the counted games.

| # | Assumption | Why | Who |
|---|---|---|---|
| C1 | Labels are for changes of 3 to 5 points and of 5 or more | Smaller changes are noise | Santi |
| C2 | The list is found by a script every day, starting from the absent teammates | The first list was put together by hand and missed receivers such as Harrison Wallace III, and backs on waivers | Santi |
| C3 | A back's drop comes from the teammate's workload, not from games they played together | Many pairs have hardly played together. Fitted on 2020 to 2026; the test is below. | Agreed |
| C4 | Receivers get a label with no size | They did drop, but nothing we tried predicted how much. Comparing a receiver's games with and without the teammate had no link to what happened next. | Agreed |
| C5 | For receivers, the teammate must have missed at least 60% of the counted games | Their ranking counts the whole season, so a short absence barely shows in it | Agreed |
| C6 | A real role is a workload of 8+ for a back, or 14.5% of team targets for a receiver or tight end, over at least three games with the team | The same cutoffs as the manual reviews | Default |
| C7 | The teammate must have been hurt | A healthy player who was benched isn't coming back to his old role | Default |
| C8 | A teammate who is out "could be back" next week if he practiced, or if he isn't ruled out and isn't listed as missing practice. "Already back" means he played the last game after missing at least two in a row. | A script can see these signs. It can't read the news. | Default |
| C9 | There are no labels for a boost | When a teammate went down, others usually gained less than 3 points. The exception, a lead back's backup, is covered by the handcuff ranking. | Agreed |
| C10 | Only players expected to score at least 5 points are listed | The test only covered them | Default |
| C11 | If several teammates qualify, only one sets the size | Adding them up wasn't tested. The others are named in the table. | Default |
| C12 | While a week is under way, teams that haven't played yet still have that week ahead | Before this, one Thursday game moved every label on to the next week, so "Week 17" became "Week 18" on Jan 1, 2027 | Default |

**The test, 2020 to 2026.** We rebuilt each week's list using only what was known then. Then we compared a player's expected points with what he scored in his next two to four games beside the returning teammate. Each player and teammate count once per season.

| Label at the return | Cases | We said | Average change | Scored less |
|---|---|---|---|---|
| RB, 5+ | 25 | -6.6 | -5.5 | 23 |
| RB, 3 to 5 | 30 | -3.9 | -2.8 | 21 |
| RB, no label | 89 | under 3 | -0.8 | 57 |
| WR, size unknown | 50 | no number | -2.0 | 38 |

Averages run about a point above a typical game, because big games pull them up. Expected points describe a typical game. Measured that way, the two labeled groups of backs fell 5.9 and 3.6. Backs whose label was showing held steady for as long as the teammate stayed out.

**What isn't proven:** the label misses things. Of 47 backs who averaged 5 or more below their expected points after a return, 25 had no label. For 16 of them, the teammate's role was under 15 in workload, and for another 8 he had missed no more than half of the counted games. About 7 of the 25 would be expected by chance. Labeling drops of 2 or more would have caught 10 more, but added 36 labels, and 16 of those backs fell by less than a point or scored more. For receivers, 17 of the 50 with a label fell 5 or more, against about 5 expected by chance. Of 197 without one, 23 did, close to the 19 expected by chance. Lowering the 60% cutoff to 50% added 52 labels whose average change was zero. About four in ten labels for backs only appeared the week before the return. Nothing was tested across an offseason, so "next season" assumes both players stay on the team with similar roles.

### KPIs

**The rule:** each Friday's expert list is paired with our ranks from the same day. Both are compared with where players finished from then through Week 17. The app shows how often each came close.

| # | Assumption | Why | Who |
|---|---|---|---|
| K1 | RBs and WRs: within 3 spots for the top 20, 5 for the top 40 and 10 for the top 80. QBs and TEs: the same spots for the top 5, 10 and 20. | Santi's cutoffs. Using the same 3, 5 and 10 spots for QBs and TEs is our reading. | Santi |
| K2 | The groups overlap: the top 40 includes the top 20 | The plain meaning of "top 40" | Default |
| K3 | A player's finish is his rank by median weekly score for the rest of the season | It's what our rankings predict, and the experts' lists are rest-of-season too. One week's finish would mostly be luck. | Default |
| K4 | Only games after the day of the experts' list count | Their list comes out on Friday, after the Thursday game. Ours is from the same day, so neither side knows more. | Default |
| K5 | A list counts once it has four full weeks of games. Until a real list gets there, the app shows the real ones that have any. | With fewer, one odd game decides the finish. Lists from Week 15 on never get there. | Default |
| K6 | Games he missed hurt, or left hurt with a low score, don't count. He needs to count in at least half his team's games. | We're checking how well he was ranked, not guessing injuries. Everyone on reserve or on the final injury report counts as hurt. | Default |
| K7 | A game he missed while healthy counts as 0, and so does being released | Losing his job is a real miss for whoever ranked him high | Default |
| K8 | Only players on both lists count, and both lists and the finish are numbered again without the ones left out | It's the same test for both. Otherwise one injury would push everyone below him up a spot. | Default |
| K9 | Each side's top 20 is its own | The question is how good a top-20 rank from us is, next to a top-20 rank from them | Default |
| K10 | Weeks before we saved ranks are rebuilt from the games played by then, without Santi's calls, and shown apart from real ones | The calls were made late in the season. The formulas were also chosen with this season in view, so rebuilt results flatter us. | Default |
| K11 | A gap is called luck unless it holds up in 95% of redraws of the players | The same players are in many lists, so 400 tries aren't 400 separate tests. With under four weeks of games, it's always called luck. | Default |
| K12 | A big hit is a player one side had inside its cutoff while the other was far off. A big miss is the furthest from his finish. Both need four games and a rank or finish in the middle group, and each player shows once. | A close rank both sides had isn't news, and neither is a deep bench player | Default |
| K13 | The page opens on the overall numbers, and a second view shows a bar chart by week with each week's own hits and misses | Santi asked for both | Santi |
| K14 | A week means the week the ranking was made, scored on the rest of the season as in K3 | The weeks then add up to the overall numbers. The other reading is that week's games alone, which would mostly show luck. | Default |

**What the rebuilt lists show** (Weeks 4 to 13 of 2026, scored through Week 16):

| | Us | Experts |
|---|---|---|
| RB, top 20 / 40 / 80 | 32% / 37% / 64% | 26% / 39% / 66% |
| WR, top 20 / 40 / 80 | 24% / 29% / 43% | 32% / 36% / 48% |
| QB, top 5 / 10 / 20 | 52% / 59% / 95% | 46% / 56% / 90% |
| TE, top 5 / 10 / 20 | 82% / 72% / 78% | 76% / 71% / 73% |

None of the gaps is big enough to rule out luck. Receivers are the weak spot: the experts were ahead in all three groups.

**What isn't perfect:** the rebuilt lists use injury reports and rosters by week, but not the news about which absent receivers were done for the season. Whether a player left a game hurt is also judged with the whole season in view. Run on the newest data, the rebuild put every player without a call in the same order as the real rankings.

### The web app

One page with four tabs: Rankings, Reviews, Trades and Stashes. The KPIs and "How it works" pages open from buttons on Rankings. It reads the tables in `data` and changes none of them.

| Code | What we assume | Why | Whose call |
|---|---|---|---|
| D1 | GitHub Pages hosts it | It's free, it updates in the same run as the data, and it needs no new account | Agreed |
| D2 | It's rebuilt after every data run, even if one step of the run failed | A table that failed keeps its last good version, so the page still works | Default |
| D3 | If the page's numbers don't match the rankings, nothing is published and the older page stays up | An old page with its date showing is better than a wrong one | Default |
| D4 | The time of the last build is at the top of the rankings | An old page is then easy to spot | Default |
| D5 | Saved trade ideas and stars stay on his device | The repository and the page are public. They don't carry over to another device. | Default |
| D6 | A news note about one week disappears once that week is over | It would be wrong by then | Default |
| D7 | The notes on young players are written by hand, and show their date | They need judgment. Santi will have Claude redo them every three weeks during the season. | Santi |
| D8 | A young player with no note yet still shows, without a label | One missing note shouldn't stop the page | Default |
| D9 | A flagged player who isn't ranked is left out of Reviews | He has no player page to open | Default |
| D10 | If a player in a "How it works" example isn't ranked any more, the next best on Santi's team takes his place | The example always uses real, current numbers | Default |
| D11 | Search engines are asked not to list the page | It's for one league | Default |
| D12 | The app is called Trust Me Bro | Santi picked the name | Santi |
| D13 | The trend arrow for WRs and TEs compares his share of the targets in his last 3 healthy games with the median of his earlier ones this season | It's the rule Santi chose for QBs, so one odd earlier game can't set the bar. He needs 3 earlier games. RBs keep [their own rule](rb-formula.md#ideas-for-the-web-app). | Agreed |
| D14 | That arrow shows at a change of 40% or more, and of at least 5 points of share | On Jan 1, 2027 it flagged 16 of our top 60 WRs and 5 of our top 24 TEs. The 5 points keep out players who barely get targets. Shuffling each player's games gave a 40% change about 18% of the time, so an arrow is a reason to look, not proof. | Default |

**Typed by hand, so it can go out of date:** `young_notes.py`, `notes.json`, and the rules and source list on the "How it works" page, which are in `template.html`. Any pull request that changes a formula, a rule or a source also changes that page.

## Changed or dropped

| Earlier idea | What happened |
|---|---|
| Bad-weather games don't count at all | Replaced by W1, then by S2 |
| Bad weather means any rain or snow, or 15+ mph wind | Replaced by steady rain, since lasting rain is what hurt scoring |
| Remove games with 20+ mph average wind | Dropped by Santi; the evidence was weak |
| Remove QB games with under 20 passes | Dropped by Santi. In QB games since 2018 with at least 90% of the snaps, 111 of 4,212 fit. Removing them didn't help predictions. |
| Remove every left-hurt game | Replaced by S1 |
| Remove every steady-rain game | Replaced by S2 |
| A WR or TE trend arrow from his last 2 healthy games against the 3 before, at 50% | Replaced by D13 and D14 |
| Size an expected change from a player's games with and without the teammate, with at least three together | Replaced by C3 and C4. It was only used in the web app's mock-up. |
| Use the expert ranks without saving them, or save them in a private repository | Replaced by E1 |

## Open questions and known gaps

- **Injury tags in the app are from the morning.** A player ruled out 90 minutes before kickoff still shows his morning tag. Pressing the button again the same day doesn't change that (R3).
- **The app is set up for 2026.** Its file names and rules name the season, so it needs an update before the 2027 season.
- **Week 18:** it's after the league's championship, and many starters rest. For now it counts like any other week.
- **A missed week of expert ranks:** each run only sees the newest set. If the daily run fails for a whole week, that set has to be added by hand from DynastyProcess's archive.
- **Teammate news goes stale:** the data run can't read the news. From a week before the 2027 season, Claude will check it once a day as a scheduled task outside GitHub ([the steps](wr-formula.md#manual-reviews)). It's off until then, so the rows in `data/teammate_news.csv` date from Dec 31, 2026. The QB ranking uses them too. A row stops counting by itself only once that teammate plays again.
- **New season:** Sleeper gives the league a new ID each year. Update `LEAGUE_ID` in `scripts/sleeper.py` for 2027. The stats step will show an error until nflverse publishes that season's files.

## Keeping these documents current

- Any pull request that changes the data or a rule updates both documents in the same pull request.
- The **Check the documents** workflow fails if a table, column, script or workflow is missing from them, or if they list a table or column that no longer exists.
- The check can't read meaning. If a cutoff or a reason changes, someone still has to update the words here. `CLAUDE.md` tells Claude to do that every time.
