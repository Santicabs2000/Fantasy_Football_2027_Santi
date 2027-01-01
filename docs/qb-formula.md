# QB formula

How the quarterback rankings work, and every assumption behind them, with the reason and whose call it was.

Its companions are the [RB formula](rb-formula.md), the [WR formula](wr-formula.md), the [data guide](data-guide.md), which explains the columns, and the [build guide](build-guide.md), which covers how the data was built.

**Status on Jan 1, 2027:** Santi approved the list. `scripts/qb_ranking.py` builds it and saves it in `data/qb_ranking_<season>.csv`, every day at 3:30 AM Eastern.

## What it predicts

A quarterback's **median weekly score for the rest of the season**, in this league's scoring. It's the same target as for running backs and receivers.

## The formula

> **Score = 40% passing points + 40% running points + 20% points his NFL team scores**

All three are per healthy start.

| Part | What it is | Why it's there |
|---|---|---|
| Passing points | 0.04 per yard, 4 per touchdown, minus 1 per interception | Most of a quarterback's points |
| Running points | 0.1 per yard, 6 per touchdown | The part that lasts. It carried over from the first nine weeks to the rest of a season at 0.76, where 1 is perfect, against 0.48 for passing. |
| Team points | Everything his NFL team scored | Good offenses keep giving him chances, even run-first ones |

**Touchdowns count half as scored, half as expected.** Expected touchdowns are what an average player would score on the same throws and runs, given things like the distance to the end zone. This keeps a lucky streak from carrying a quarterback, without ignoring that he did score.

**Every quarterback gets 8 average games mixed in.** An average game is 13 passing points, 2.5 running points and 23 team points. Someone with 4 starts is judged mostly on those, and someone with 15 mostly on his own games.

**The three parts are put on one scale first,** because 20 team points and 3 running points can't be added directly. Each becomes a count of how far he is from the average relevant quarterback. Relevant means the top 24 by points per game, over the season or the last 5 healthy starts, from 2020 to 2026.

**Example:** Spencer Rattler averaged 21.6 points over 4 starts through Week 16 of 2026, but threw 2.0 touchdowns a game on chances worth 1.4. Counting half of each and mixing in 8 average games brings him to 18.6, which ranks 11th.

## Points in a typical game

> **Expected points = 17.85 + 3.83 × score, then the change for missing receivers**

It misses by 3.1 points on average.

## When his receivers are out

A **good receiver** here is a wide receiver or tight end who averaged 14 or more points over at least 3 healthy games with the team this season.

| Out right now | Points off |
|---|---|
| Two or more good receivers | 4 |
| One, and he's done for the season | 1 |
| One, for a shorter time | 0 |

- **Games he already played without them are credited back,** because they already pulled his average down. Each start with two missing gives back 4 points, spread over his starts plus the 8 average games. Matthew Stafford played 6 of 15 starts without Puka Nacua and Davante Adams, so he loses 3.0 and not 4.
- **Points come back by themselves** once the receiver's status clears.
- **Team collapses are Santi's calls.** When a quarterback also loses linemen and his lead back, as Jalen Hurts did in 2026, no rule here fits. We have no data on linemen.

**How the script knows who is out:**

| Question | Where it looks |
|---|---|
| Is he out? | Sleeper's status that morning: Out, IR, PUP, NFI or suspended. Questionable and Doubtful don't count. |
| Is he done for the season? | In the last fantasy week, anyone who is out. Before that, only a report in `data/teammate_news.csv` with the word "season" in it. |

**What it can't see:** a player ruled out after the morning run, including the list that comes out 90 minutes before kickoff, until the next day. It also can't read the news. That file is typed in, and its daily check is off until a week before the 2027 season.

## Which games count

**Every healthy start this season counts the same.** A healthy start is a game with at least half the team's snaps that isn't marked yes in the `remove` column of `data/skip_games_<season>.csv`. A game waits until its snap counts are in, usually by the next day's run.

**Santi can call which games count instead,** for a compelling reason. It works the way it does for [receivers](wr-formula.md#which-games-count): a call only picks the games, and the formula sets the rank.

| Quarterback | Games that count | Why | Rank without the call | Rank with it |
|---|---|---|---|---|
| Cam Ward | Week 7 on | Tennessee switched to a no-huddle offense after Week 6, the same reason as Carnell Tate's call | 21 | 12 |

Those ranks are through Week 16 of 2026.

## Who is on the list

Quarterbacks with 3 or more healthy starts, an active roster spot and an expert rank, who started their team's last game. One who missed it hurt stays on the list, as long as he started the last game he was healthy for.

## What we tested

The **ranking score** is 1 for a perfect order and 0 for a guess. It compares the order after Weeks 4 to 13 with each quarterback's median for the rest of that season, among about 24 relevant ones, from 2020 to 2026. Differences under about 0.01 could be chance.

| Order | Ranking score |
|---|---|
| Running points alone | 0.31 |
| Team points alone | 0.42 |
| Points per game, last 5 starts | 0.47 |
| Points per game | 0.51 |
| The three parts with touchdowns as scored | 0.52 |
| The experts | 0.53 |
| The three parts with expected touchdowns only | 0.53 |
| **The three parts, half and half** | **0.54** |

- **The weights are close to a coin flip.** Team points at 10% to 30% score about the same. At 50% the list gets worse.
- **3 or 8 average games tie.** 8 was picked because Rattler and Anthony Richardson looked too high to Santi.
- **Adjusting for pass attempts** didn't help. Points per game already reward volume.
- **Running isn't a steadier floor.** Two quarterbacks with the same average are equally up and down, whether they run or not. The runner just tends to keep scoring.

**Missing receivers, compared with the same quarterback's other games:**

| Good receivers out | Change | Games |
|---|---|---|
| One | about -1 | 304 |
| Two | about -4 | 19 to 25 |

- **The two-out rule is supported, but thin.** Without it, those quarterbacks were rated 3.6 points too high for the rest of the season. That's 15 cases, and 5 are Stafford's 2026. Without his, it's 1.0.
- **The one-out rule isn't proven.** When the receiver never came back, his quarterback was rated 0.1 too high for the rest of the season and 0.7 too high for the next game (77 cases, 16 quarterback seasons, give or take 1.5). It's in because Santi expects a drop.
- **Neither rule changes the overall ranking score.** Few quarterbacks are affected at any time.
- **Running quarterbacks may lose less** (0.6 against 1.4 with one out), but there are only 51 such games, so one rule covers everyone.

## Assumptions

**Who** shows whose call it was:

- **Santi:** he decided it.
- **Agreed:** Claude suggested it and Santi said yes.
- **Default:** Claude picked it. Santi hasn't been asked about it directly, so these are the ones most worth questioning.

| # | Assumption | Why | Who |
|---|---|---|---|
| Q1 | The target is the median weekly score for the rest of the season | The same as the other positions | Santi |
| Q2 | The score is 40% passing, 40% running and 20% team points | It was among the best tests, and Santi approved its list | Agreed |
| Q3 | Team points count | Santi's theory that the best quarterbacks are on high-scoring teams. It held up. | Santi |
| Q4 | Touchdowns count half as scored, half as expected | It tested slightly better than either one alone | Agreed |
| Q5 | 8 average games are mixed in | A few hot starts shouldn't carry a quarterback | Agreed |
| Q6 | Every healthy start this season counts the same | The last 5 starts predicted worse | Agreed |
| Q7 | 4 points off with two good receivers out | About what it cost in past games | Agreed |
| Q8 | 1 point off with one out, only if he's done for the season | Santi expects Ward to drop if Tate is ruled out. The size is Claude's, and the tests don't prove it. | Default |
| Q9 | In the last fantasy week, being ruled out counts as done for the season | There are no games left for him to return to | Default |
| Q10 | A good receiver averages 14+ points over 3 or more healthy games | It separated the absences that hurt from those that didn't | Default |
| Q11 | Starts already made without them are credited back | Otherwise the same absence counts twice | Agreed |
| Q12 | Questionable and Doubtful don't count as out | They haven't been ruled out yet | Default |
| Q13 | A full team collapse is a manual call | Hurts' 2026 had too many causes for a rule | Santi |
| Q14 | Ward's call starts in Week 7 | Santi wants only his no-huddle games | Santi |
| Q15 | A start is at least half the snaps | Leaves out relief appearances | Default |
| Q16 | Only each team's current starter is ranked, or one who last missed games hurt | A backup's old starts would mislead | Default |
| Q17 | He needs 3 healthy starts, an active roster spot and an expert rank | The same as the other positions | Default |
| Q18 | Injured reserve is left out, and so is "Out" once only Week 17 is left | The same as the other positions | Default |
| Q19 | Lost fumbles and two-point conversions are left out of the score | They're rare and mostly luck | Default |

## Still open

- What to do early in a season, before a quarterback has 3 healthy starts.
- Whether running quarterbacks deserve a smaller drop, once there are more games to check.

## Changed or dropped

| Earlier idea | What happened |
|---|---|
| Count touchdowns only as scored | Replaced by Q4 |
| Mix in 3 average games | Replaced by Q5 |
| No change for missing teammates | Replaced by Q7 and Q8 |
| 1 point off for any one good receiver out | Replaced by Q8 |
| Fill a short season with last season's starts | Dropped; it predicted worse |

## Keeping this document current

Any pull request that changes how quarterbacks are ranked updates this page too. It describes the current rule, and a replaced one moves to "Changed or dropped".
