# WR formula

How the wide receiver rankings work, how players get flagged for a manual review, and every assumption behind both, with the reason and whose call it was.

Its companions are the [RB formula](rb-formula.md), the [TE formula](te-formula.md), which reuses these steps with its own numbers, the [data guide](data-guide.md), which explains the columns, and the [build guide](build-guide.md), which covers how the data was built.

**Status on Dec 31, 2026:** the formula is settled. `scripts/wr_ranking.py` builds the ranking and saves it in `data/wr_ranking_<season>.csv`, every day at 3:30 AM Eastern. The [manual reviews](#manual-reviews) update in the same run.

## What it predicts

A receiver's **median weekly score for the rest of the season**, in this league's scoring. It's the same target as for running backs, so the two positions can share one list.

## The formula

> **Score = 30% target share + 40% production + 30% team passing**

| Part | What it is | Why it's there |
|---|---|---|
| Target share | His targets divided by his team's targets | It's the part that lasts. It carried over from the first nine weeks to the rest of a season at 0.70, where 1 is perfect. |
| Production | Points per game from catches, yards and touchdowns | It brings in yardage and big plays |
| Team passing | His team's adjusted yards per attempt: passing yards, plus 20 per touchdown, minus 45 per interception | A good share of a bad passing game is worth less |

**Production is pulled toward the average.** We pretend he also had 50 average targets worth 1.82 points each, so a few big plays can't carry his score:

> Production = targets per game × (his points + 50 × 1.82) ÷ (his targets + 50)

**The three parts are put on one scale first.** Each becomes a count of how far he is from the average relevant receiver. Relevant means the top 48 by points per game, over the season or over the last 5 healthy games. A score of 0 is an average one of those, not an average NFL receiver.

**Example:** Jaxon Smith-Njigba had 37% of Seattle's targets through Week 16 of 2026, 23.4 points of production and the 6th-best passing game around him. That's a score of 1.96, the highest in the league.

**Kept out on purpose:** target competition, the No. 1 or No. 2 receiver label, separation, catch rate, schedule and expected touchdowns. See [what we tested](#what-we-tested).

## Which games count

**Every healthy game this season counts the same.** A healthy game is one he played on offense that isn't marked yes in the `remove` column of `data/skip_games_<season>.csv`. This is different from running backs, who use their last 5, because a receiver's last 5 games predicted worse than his full season.

**Santi can call which games count instead,** one receiver at a time, for a compelling reason. Calls live in `data/game_calls.csv`, next to the running backs' calls.

- **A call only picks the games. The formula sets the rank.** Nobody is placed at a rank by hand.
- A call covers every game from one week onward, plus any earlier weeks he adds.
- A call that depends on a teammate being out ends when that teammate is back. The others last until the row is deleted. The running backs' 5-game limit doesn't apply, because the full season never catches up by itself.

| Receiver | Games that count | Why | Rank without the call | Rank with it |
|---|---|---|---|---|
| Christian Watson | Week 14 on | Tight end Tucker Kraft tore a knee ligament in Week 14 and is out for the season | 8 | 5 |
| Carnell Tate | Week 7 on | Tennessee switched to a no-huddle offense after Week 6 | 22 | 6 |
| Pat Bryant | Week 12 on | His role in Denver grew late in the season | 35 | 18 |
| Antonio Williams | Week 8 on | Terry McLaurin hasn't played since Week 6 | 39 | 28 |

Those ranks are through Week 16 of 2026. Watson's call rests on only three games, and Kraft played in the first of them.

## Points in a typical game

> **Expected points = 12.16 + 3.81 × score**

This was fitted on relevant receivers from 2020 to 2026. It misses by 3.6 points on average and lands within 5 points 73% of the time. A receiver's own season average misses by 4.2.

**Is it fair to sort receivers and running backs together?** Yes, for the players who matter. Over the same seasons, neither position ran high or low overall (running backs +0.04 points, receivers 0.00). Two exceptions:

- At 18 or more expected points, receivers did about 1 point better than expected and running backs about half a point worse.
- For deep bench players, both run high, receivers by about half a point more.

## What we tested

The **ranking score** is 1 for a perfect order and 0 for a guess. It compares the order after a past week with each receiver's median for the rest of that season, among the top 48, from 2020 to 2026.

| After Weeks 4, 7 and 10 | Ranking score |
|---|---|
| The 2026 scorecard, rebuilt | 0.25 |
| Points per game | 0.46 |
| Target share alone | 0.47 |
| The scorecard's own parts with better weights | 0.50 |
| The experts | 0.60 |

The old scorecard gave target share only about 7% of the total. The experts are still ahead of everything we tried.

| Which games count, after Weeks 5 to 13 | Ranking score |
|---|---|
| **Full season, with this page's weights** | **0.527** |
| Full season, touchdowns left out and 40/40/20 weights | 0.528 |
| Only the last 5 in similar conditions (same quarterback and main pass catchers) | 0.487 |
| The last 5, plus earlier games in similar conditions | 0.515 |
| Every game in similar conditions, no others | 0.484 |

So starting over after every change made rankings worse, which is why it's left to one call at a time.

**The weights are close to a coin flip.** Nearby ones score the same. This set was picked from 36 because its list looked most right to Santi, not because it tested best.

- **Short-pass receivers aren't flattered.** Catches and yards brought 1.54 points per target for receivers targeted under 8 yards downfield, and 1.65 for those at 14 yards or more.
- **A star teammate doesn't cap a receiver beyond his share.** No. 1 receivers had a median of 13.4 and No. 2s 10.6, but target share explained all of it.
- **When a top-36 teammate missed games,** receivers went from 7.9 to 9.1 targets and from 15.8 to 17.6 points (92 pairs).
- **Expected touchdowns predict later touchdowns better than past ones** (0.31 against 0.17), but barely changed the order. They're saved in the table for the player page.
- **Separation, catch rate and the No. 1 label** added nothing clear once target share was counted.
- **A separate formula for each receiver role** didn't predict better, so there's one formula. See the [receiver roles](build-guide.md#receiver-roles).

## Manual reviews

`scripts/manual_reviews.py` lists running backs and receivers whose rank Santi may want to check, in `data/manual_reviews_<season>.csv`. **A flag never moves a rank.** Santi decides, and a player he has already made a call on stays off the list.

| Group | Who is in it |
|---|---|
| Share | Ranked below 30th at his position. In **each** of his last two games he had more than 20% of his team's work, at least 4 points above his earlier share. |
| Trade | Joined a new team this season, by trade, waivers or signing, with 5 or fewer healthy games there |
| Teammate | A teammate with a real role is out for weeks or the season, and some of the games that count include that teammate |

- **"Work"** is targets for a receiver. For a running back it's the team's carries plus 1.9 times its targets, as in his workload.
- **"A real role"** is about 15% of the team's targets (14.5% or more) for a receiver or tight end, or a workload of 8 or more for a running back. He needs 3 games with the team.
- **The trade and teammate groups** only list players in our top 60 or the experts'. A missing receiver or tight end flags the receivers, and a missing back flags the backs.
- **Out for weeks** means a reserve list such as injured reserve, or a report typed into `data/teammate_news.csv`. The free data has no return dates, so each report has a source.
- **Big changes come first.** `big_change` is "yes" when his expected points move by 2 or more without the teammate, or when there are fewer than two such games to judge.

Each row also shows his rank and points if only the recent or matching games counted. **Read those as a reason to look, not a new rank.** Numbers from two games tend to run high.

**Two things feed the list.** The data updates it every day. The news check is off until a week before the 2027 season, then runs every day:

| From the data, at 3:30 AM Eastern | From Claude's news check, about 5 AM Eastern once it's on |
|---|---|
| The share group | Whether a player who isn't on injured reserve will miss several weeks |
| The trade group | When anyone is expected back |
| Teammates on injured reserve or another reserve list, and players taken off one | |

Until then, `data/teammate_news.csv` stays as it was on Dec 31, 2026. Once it's on, the check starts after the data run, so it sees that morning's injury statuses. Claude reads the reports, updates that file and runs the review list again. Each data run prints who needs a check: anyone with a real role who is listed as Out or Doubtful, or has missed two games in a row, and has no report yet. A report stops counting once he plays again.

**How good is the share rule?** Flagged players from 2020 to 2026, compared with the usual score for their rank:

| | Flagged per season | Beat their rank's usual score | Normal for unflagged ranks |
|---|---|---|---|
| Receivers | 29 | 59% | about 44% |
| Running backs | 10 | 56% (57 backs) | about 40% |

It's a modest signal. The teammate and trade groups showed no clear edge in tests: they're there because Santi wants to look at those players himself.

## Assumptions

**Who** shows whose call it was:

- **Santi:** he decided it.
- **Agreed:** Claude suggested it and Santi said yes.
- **Default:** Claude picked it. Santi hasn't been asked about it directly, so these are the ones most worth questioning.

### The ranking

| # | Assumption | Why | Who |
|---|---|---|---|
| T1 | The target is the median weekly score for the rest of the season | The same as for running backs | Santi |
| T2 | The score is 30% target share, 40% production and 30% team passing | Its list looked most right, and it tied with the best tests | Agreed |
| T3 | Production includes the touchdowns he scored | Without them, the list rated receivers like Christian Watson too low for Santi. The test was a tie. | Agreed |
| T4 | Production is pulled toward the average with 50 average targets | A few big plays shouldn't decide a rank | Default |
| T5 | A weak passing team pulls a receiver down | It predicts less scoring this season. Producing in a bad offense is a point in his favor for next year's draft, not for this ranking. | Santi |
| T6 | Every healthy game this season counts the same | It beat the last 5 games in tests | Agreed |
| T7 | Santi can call which games count for one receiver, for a compelling reason | New roles and changed offenses need their own set of games | Santi |
| T8 | A call never sets a rank | The formula decides where he lands | Santi |
| T9 | A call that depends on a teammate ends when he's back. Others last until the row is deleted. | The full season never catches up by itself | Default |
| T10 | Bryant's call starts in Week 12, his last five games | Santi asked for his recent games and didn't name the week | Default |
| T11 | Tate's call starts in Week 7 | His games since the no-huddle switch. The team's coach said it came after Week 6. | Santi |
| T12 | Expected touchdowns stay out of the score | They barely changed the order | Agreed |
| T13 | No part for target competition or No. 1 and No. 2 receivers | Target share already shows it | Agreed |
| T14 | One formula for slot, deep and outside receivers | Separate ones didn't predict better | Default |
| T15 | The scale comes from the top 48 by points per game, over the season or the last 5 healthy games, including injured players | It stays steady when someone gets hurt | Default |
| T16 | A receiver needs 3 healthy games, an active roster spot and an expert rank | The same as for running backs | Default |
| T17 | Injured reserve is left out, and so is "Out" once only Week 17 is left | The same as for running backs | Default |
| T18 | Receivers and running backs are sorted together by expected points | Both are the points of a typical game | Santi |

### Manual reviews

| # | Assumption | Why | Who |
|---|---|---|---|
| M1 | The list only suggests; it never moves a rank | Santi wants to make those calls | Santi |
| M2 | There are three groups: a growing share, a new team, and a teammate out for weeks | The formula is slow to see all three | Santi |
| M3 | The share rule needs both of the last two games | One big game isn't a role | Santi |
| M4 | The share rule covers players below 30th with over 20% | Santi's numbers | Santi |
| M5 | Each game must also be 4 points above his earlier share | Otherwise it flags players whose share is always that high. At 5 or 6 points it would have missed Antonio Williams. | Default |
| M6 | Running backs use the same cutoffs, on carries plus 1.9 times targets | It did better than cutoffs on raw workload (56% against about 51%) | Default |
| M7 | "Just traded" covers any new team this season, for 5 healthy games | A signing changes a role as much as a trade does | Default |
| M8 | A teammate's absence counts even if the player's own share didn't grow | Santi set the rule by how serious the absence is | Santi |
| M9 | What counts as a real role: 14.5% of targets, or a workload of 8 | It includes main targets such as Tucker Kraft, who had 14.9% | Default |
| M10 | The trade and teammate groups stop at the top 60 | Deeper players rarely matter in a 12-team league | Default |
| M11 | A player is left out of the teammate group if all the games that count came without that teammate | His score already reflects it | Default |
| M12 | Players with a big change, 2 or more points, are marked | The full group is long: 23 players through Week 16 of 2026 | Default |
| M13 | A script can't judge the news, so a multi-week absence outside injured reserve needs a typed-in report | The free data has no return dates | Default |
| M14 | A player Santi already made a call on stays off, in every group | He has already decided | Santi |
| M15 | Claude checks the news every day, starting a week before the 2027 season | Santi doesn't need it for the rest of 2026 | Santi |
| M16 | The news check runs after the data run, not with it | It needs that morning's statuses, and the data run often starts 45 minutes late | Default |

## Still open

- The date to turn the news check on. The NFL hasn't announced when the 2027 season opens, as far as we could find on Dec 31, 2026.
- How the news check saves: a pull request each time, or straight to the main copy.
- What to do early in a season, before a receiver has 3 healthy games.
- Which coming changes, such as a new quarterback or offense, need a flag of their own. No current group notices one.

## Changed or dropped

| Earlier idea | What happened |
|---|---|
| The 2026 scorecard: skill, target competition, passing quality and team pass volume, plus a schedule nudge | Replaced by T2 |
| 40% target share, 40% production without touchdowns, 20% team passing | Replaced by T2 and T3 |
| Restart a receiver's games after every quarterback or teammate change | Replaced by T7; it made rankings worse |
| The last 5 games in similar conditions, as for running backs | Replaced by T6 |
| Flag a growing share from the average of two games, 6 points up | Replaced by M3 and M5 |
| Flag a missing teammate only if the player's own share grew | Replaced by M8 |

## Keeping this document current

Any pull request that changes how receivers are ranked, or who gets flagged, updates this page too. It describes the current rule, and a replaced one moves to "Changed or dropped".
