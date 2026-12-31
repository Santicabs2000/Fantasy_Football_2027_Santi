# RB formula

How the running back rankings work: each part, and every assumption behind it, with the reason and whose call it was.

Its companions are the [data guide](data-guide.md), which explains the columns used here, and the [build guide](build-guide.md), which covers how the data was built.

**Status on Dec 30, 2026:** both parts are settled, and so is how much each one counts. `scripts/rb_ranking.py` builds the ranking and saves it in `data/rb_ranking_<season>.csv`, every day at 3:30 AM Eastern.

## What it predicts

A back's **median weekly score for the rest of the season**, in this league's scoring. A median is the middle score, so one huge game barely moves it.

## The parts

| Part | What it covers | Status |
|---|---|---|
| 1. Workload | How much the back is used | Settled |
| 2. TD adjustor | How many touchdowns we should expect from him | Settled |

> **Score = workload + 10 × expected TDs per game**

An expected TD counts as 10 carries, because a TD is worth 6 points and an average carry 0.62. The tests agree, but they can't separate anything from 5 to 15:

| Carries per expected TD | After Weeks 4, 7 and 10 | After Weeks 5, 7, 9, 11 and 13 |
|---|---|---|
| 0 (workload only) | 0.572 | 0.558 |
| 5 | 0.584 | 0.566 |
| **10** | **0.588** | **0.569** |
| 15 | 0.586 | 0.567 |
| 20 | 0.578 | 0.560 |

On the same backs, the experts score 0.644 and 0.632, so they're still ahead.

**Kept out on purpose:**

- **Individual talent.** Santi judges it by eye, one back at a time.
- **Team environment**, meaning the blocking and quarterback play around him. The logic is sound, but it didn't rank backs better. See [what we tested](#why-team-environment-is-out).
- **Coaching.**

Handcuffs, the backups who take over if a starter gets hurt, have [their own ranking](#handcuff-ranking).

## Part 1: Workload

> **Workload = carries per game + 1.9 × targets per game, over his last 5 healthy games**

**Example:** a back who averaged 15 carries and 4 targets over those games has a workload of 15 + 1.9 × 4 = 22.6.

**Where the numbers come from:** `carries` and `targets` in `data/player_games_<season>.csv`. A healthy game is one he played that isn't marked yes in the `remove` column of `data/skip_games_<season>.csv`. Games he missed have no row, so they're passed over.

### Why a target counts 1.9

The league gives 1 point per catch, and a target also brings yards and touchdowns. These are averages for all RBs, 2020 to 2026:

| | Catch | Yards | Touchdowns | Total points |
|---|---|---|---|---|
| One carry | none | 0.43 | 0.19 | 0.62 |
| One target | 0.78 | 0.57 | 0.18 | 1.54 |

In points, a target is worth about 2.5 carries, and that barely changed from season to season (2.35 to 2.57). Fitting carries and targets to what backs scored *later* gave 1.9. The likely range is 1.3 to 2.7, so the exact number is less certain than it looks.

| Carries per target | Ranking score |
|---|---|
| 1 | 0.556 |
| 1.5 | 0.567 |
| 2 | 0.569 |
| 2.5 | 0.567 |
| 3 | 0.557 |

Those scores use full-season averages. With the last 5 games the answer is the same: 1.9 and 2 tie for the best score.

[How ranking scores work](#how-we-test) is explained below.

### Why the last 5 healthy games

**This is Santi's judgment call.** A full-season average is slow to notice that a back has won or lost a job. His example is Blake Corum, who took over as the Rams' lead back during 2026: his workload ranks 34th over the full season and 12th over his last 5.

The tests didn't favor it, but the gaps are small enough to be chance:

| Games used | After Weeks 4, 7 and 10 | After Weeks 7 to 13 |
|---|---|---|
| Full season | 0.586 | 0.565 |
| Last 3 | 0.546 | 0.526 |
| **Last 5** | **0.572** | **0.548** |
| Half full season, half last 5 | 0.585 | 0.568 |
| Last 5 only if his workload changed by 25% or more, otherwise full season | 0.571 | 0.543 |

This test also included backs in the top 48 over their last 5 games, so new starters weren't missed. That's why its scores are a little higher than the ones above.

**The main risk is a back who is only filling in.** When a workload jumped by 5 or more, what happened next depended on why:

| Why it jumped | Cases | Before | Last 5 | Rest of season |
|---|---|---|---|---|
| He passed a lead back who was still playing | 26 | 11.5 | 19.8 | 19.4 |
| The lead back was mostly out | 49 | 8.6 | 19.3 | 14.7 |

A case is one back in one season. A job he won tended to last, which supports the choice. A job he borrowed often didn't, so the last 5 games will rate some fill-ins too high.

### When something big changes

**This is Santi's decision.** Everyone uses the last 5 healthy games. When there's a **compelling reason**, Santi can call which of a back's games count instead, one back at a time. There are two kinds:

- **Situation change:** something known changed, such as a new team or a lead back getting hurt.
- **Eyeball test:** Santi has watched him, and the normal ranking doesn't match what he sees.

A jump or drop in the numbers isn't enough by itself. Each call is labeled with its kind, so the two can be checked separately later.

- Each call is one row in `data/game_calls.csv`, which also holds the [receivers' calls](wr-formula.md#which-games-count): the back, the games that count, the kind of reason, the reason and the date. The script stops if the kind or the reason is missing. A call covers every game from one week onward, and can add earlier weeks that fit too, including weeks from the season before.
- Both parts of the formula use those games for his workload and his share of the team's work. His share always comes from what his team did in those same games. Team scoring still uses this season, because that's the offense he plays in now.
- The ranking marks him with "yes" in `your_call`, and shows his score and rank without the call.
- **A call ends by itself** once he has 5 healthy games since the change, because the normal rule has caught up by then. A call that depends on a teammate being out also ends when that teammate is no longer listed as out or on injured reserve. If the teammate leaves the team instead, it carries on. To end one sooner, delete its row.

**Example:** Sean Tucker had 4 carries or fewer in Weeks 12 and 14, then became Tampa Bay's lead back in Week 15 while Bucky Irving and Kenny Gainwell were out. His call counts his games from Week 15 on, plus Weeks 11 and 12 of 2025, when he led the team's backs in carries. That takes his workload from 15.1 to 25.2. The call ends when Irving is back.

**When a call is about a split,** both backs are judged on the same games. Derrick Henry's call is an eyeball test, so Justice Hill is scored on Week 15 onward too.

**The script suggests, Santi decides.** It lists backs in our top 50 or the experts' top 50 when:

- his workload in his last 2 games is at least 8 above or below the 3 games before, or
- a teammate with a real role is now out, and the back's workload without that teammate differs by 4 or more from his last 5 games.

There's also a list of [manual reviews](wr-formula.md#manual-reviews), which flags backs and receivers in three other situations.

**A big jump isn't enough of a reason by itself.** This is what happened after changes of 8 or more, 2020 to 2026:

| Change | Times | 3 games before | Last 2 | Last 5 | Rest of season |
|---|---|---|---|---|---|
| Up | 318 | 12.2 | 23.8 | 16.8 | 16.9 |
| Down | 248 | 22.5 | 11.5 | 18.1 | 15.5 |

After a jump, the last 5 games were the better guide. After a drop, the truth was in between. That's why a call needs a compelling reason. It's riskiest when the back is only filling in.

## Part 2: TD adjustor

> **Expected TDs per game = team rushing TDs per game × his share of the carries + team passing TDs per game × his share of the targets**

This is how many touchdowns a back *should* score, given how often his team scores and how much of the work is his. The touchdowns he has actually scored aren't an ingredient.

**Example:** Detroit averaged 1.53 rushing and 1.67 passing TDs a game through Week 16 of 2026. Over his last 5 healthy games, Jahmyr Gibbs had 74% of the carries and 17% of the targets. That's 1.53 × 0.74 + 1.67 × 0.17 = about 1.4 expected TDs a game.

**Where the numbers come from:** everything is in `data/player_games_<season>.csv`. Team totals add up `rushing_tds`, `receiving_tds`, `carries` and `targets` for all QBs, RBs, WRs and TEs on the team, so a quarterback's runs count.

### Does it predict later touchdowns?

Each number shows how well the order matched backs' TDs per game for the rest of the season:

| | After Weeks 4, 7 and 10 | After Weeks 5, 7, 9, 11 and 13 |
|---|---|---|
| TDs he already scored, per game | 0.36 | 0.38 |
| **Expected TDs** | **0.44** | **0.42** |
| Expected TDs, using an average team's scoring | 0.42 | 0.38 |
| Expected TDs, with goal-line share as half of his share of the carries | 0.44 | 0.44 |

Expected TDs beat past TDs in 5 of the 7 seasons.

### Does it improve the order of backs?

A little, but it isn't proven. Counting each expected TD as its 6 points moved the ranking score from 0.572 for workload alone to 0.588, and it helped in 5 of 7 seasons. A gain that size could be chance. Adding past TDs instead did about as well: up to 0.584 here, and slightly better after Weeks 5 to 13 (0.579 against 0.570). So the case for expected TDs is that they predict touchdowns better and show who has been lucky, not that they clearly improve the order.

## Why team environment is out

**This is Santi's call.** A good line and a good quarterback should help a back, so it was planned as a third part. We tested it two ways, on 2020 to 2026.

**1. How good the line and quarterback have been.** We tried 21 measures, such as yards before contact, sacks and quarterback efficiency, over the full season and the last 5 games. None moved the ranking score by more than 0.004, which is too small to trust.

**2. What happens right after a change.** These are lead backs' points in the next game, compared with similar backs whose team didn't change:

| Change | Points | Back-games |
|---|---|---|
| A much worse quarterback started | -1.2 | 164 |
| One of the usual five linemen was out | -0.7 | 1,427 |
| Two or more were out | -1.1 | 488 |
| Linemen came back | no clear gain | 81 |

So changes do matter a little, but most of the effect was gone after about three games. Adding them left the ranking score for the rest of the season where it was (0.558 with and without).

The likely reason is that a team's quality already shows up in the other two parts, through how often a back is used and how often his team scores.

## Handcuff ranking

This is a separate list, saved in `data/rb_handcuffs_<season>.csv` by `scripts/rb_handcuffs.py`. It asks one question: **if the starter goes down, which backup should do best?** It never changes the main ranking.

**Who counts:** the next back up on each team, as long as his workload stays under 15 a game while the starter plays. A back at 10 or more is marked as already sharing the work.

**How the estimate works**

1. **Work he'd take over** = 5.4 + 0.35 × his own workload + 0.64 × the starter's workload × his share of the backups' work.
2. **Games he has played without the starter this season** are mixed in. Each one counts once, and the estimate counts as four games.
3. **Expected touchdowns** come from that work and his team's scoring, as in Part 2.
4. **Points in a typical game** = 1.33 + 0.416 × (workload + 10 × expected touchdowns).

If the starter is already out, the backup's row in the main ranking is used instead, so Santi's calls count here too.

**Close calls:** some starters miss more games than others, which matters when picking a backup to stash. The list goes from most to fewest points, with one exception:

1. Take the best handcuff left, and everyone within 1 point of him.
2. In that group, the ones whose starter has missed 10% or more of his games go first. After that, it's by points.
3. Repeat with whoever is left.

This never changes the expected points. It stays small because past injuries say little about future ones. For lead backs from 2020 to 2026, the link between games missed in one season and the next was only 0.16, where 0 is none and 1 is perfect.

### How well does it work?

We tested it on 171 past takeovers from 2020 to 2026, using only what was known before each one.

| Test | Result |
|---|---|
| Order of the backups (1 is perfect, 0 is a guess) | 0.27 |
| Average miss | 5.4 points |
| Average miss if every backup got the same guess | 5.7 points |
| Points per game, top third of the list | 14.7 |
| Points per game, everyone else | 10.5 |

So read it as tiers, not an exact order. In 71% of the takeovers, the back it picked got the most work on his team.

**A smaller share for backs who rarely play** didn't help. We tried counting the games a third back missed as zeros. The match got worse in the two versions that looked at the last 5 or 8 games, and the average miss grew in all three. When those backs did play in a takeover, they got about as much work as the simpler rule expected (13.5 against 13.4).

## Assumptions

**Who** shows whose call it was:

- **Santi:** he decided it.
- **Agreed:** Claude suggested it and Santi said yes.
- **Default:** Claude picked it. Santi hasn't been asked about it directly, so these are the ones most worth questioning.

| # | Assumption | Why | Who |
|---|---|---|---|
| F1 | The target is the median weekly score for the rest of the season | Totals reward one big game and punish missed ones | Santi |
| F2 | The formula has two parts: workload and TD adjustor | The earlier version counted some things twice, such as targets | Santi |
| F3 | Talent stays out of the formula and is judged by eye | In a test of backups who took over for a starter, no talent measure clearly helped once volume was counted. That test didn't cover regular starters. | Santi |
| F4 | Handcuffs get a [separate ranking](#handcuff-ranking) | There aren't many, so they can be looked at one by one | Santi |
| F5 | All carries count, including those near the goal line | It's simpler, and leaving out goal-line carries didn't rank backs better. The overlap with the TD adjustor was tested too: with it added, counting all carries or leaving out those inside the 5 or 10 gave almost the same ranking score. | Santi |
| F6 | A target counts as 1.9 carries | See [why](#why-a-target-counts-19) | Agreed |
| F7 | The weight stays the same every season | The best weight for a single season jumped between 1 and 4, which is mostly noise | Default |
| F8 | Workload counts touches, not his share of the team's touches | The two ranked backs equally well, and touches are easier to follow | Default |
| F9 | A game is skipped only if the games-to-skip list says to remove it | It keeps one rule across the project. He can have left hurt and still have the game count, if he scored at or above his usual. | Default |
| F10 | Games without the team's usual quarterback count in full for now | Leaving them out didn't rank backs better on workload (0.561 against 0.562). Counting them less, which Santi prefers, hasn't been tested. | Default |
| F11 | Workload uses his last 5 healthy games | It notices a new starter sooner. See [why](#why-the-last-5-healthy-games). | Santi |
| F12 | A back with 3 or 4 healthy games uses the ones he has | Leaving him out would hide rookies and backs returning from injury. With so few games, his number is less reliable. | Default |
| F13 | The TD part uses the touchdowns we'd expect, not the ones he has scored | Past TDs are partly luck. Two goal-line plunges can go to one back while the other gets most of the work. | Santi |
| F14 | It's built from his workload, his team's scoring and his ownership of it | Each one tells us something different about his chances | Santi |
| F15 | Ownership is his share of the team's carries and targets, anywhere on the field | Adding his share of goal-line carries made little difference, so the simpler version won | Agreed |
| F16 | Rushing and passing TDs are handled separately | A back owns far more of his team's runs than its passes | Agreed |
| F17 | His share comes from his last 5 healthy games | It matches workload (F11). A full-season share did about as well. | Default |
| F18 | Team scoring uses the full season, for the team he plays for now | Touchdowns are rare. The team's last 5 games predicted later TDs worse (0.41 against 0.44). | Default |
| F19 | Team scoring includes his own touchdowns | Taking them out made predictions worse. It does mean some of his past TDs still count. | Default |
| F20 | Team environment stays out of the score | It didn't rank backs better. See [what we tested](#why-team-environment-is-out). | Santi |
| F21 | Coaching stays out of the score | Santi sees it as more relevant to the draft. In a test, how well a play-caller's teams ran the ball didn't follow him to a new team (169 moves since 1999). | Santi |
| F22 | Santi can call which games count for one back, if there's a compelling reason | The reason is a known change in his situation, or Santi's eyeball test. A change in the numbers isn't a reason by itself. The normal rule stays for everyone else. | Santi |
| F23 | A call ends after 5 healthy games since the change, or when the teammate it depends on is back | The last 5 games have caught up by then, and a fill-in role ends when the starter returns | Default |
| F24 | The script suggests backs using the cutoffs [above](#when-something-big-changes) | They keep the list short. Other cutoffs would work too. | Default |
| F25 | The ranking lists backs who are on an active roster and in the newest expert ranks, and leaves out injured reserve | A gap needs both ranks. A back on injured reserve comes back into the ranking when his team activates him. | Default |
| F26 | If a call is about how two teammates split the work, both are judged on the same games | Otherwise the comparison mixes different weeks | Default |
| F27 | An expected TD counts as 10 carries | A TD is worth 6 points and an average carry 0.62. See [the test](#the-parts). | Agreed |
| F28 | A back needs at least 3 healthy games to be ranked, unless Santi has made a call on him | One game can mislead. Isiah Pacheco's only healthy game came while Jahmyr Gibbs was out. Leaving Pacheco out was Santi's call; Claude picked the cutoff of 3. | Default |
| F29 | Backs who can't return this season are left out | They can't help anyone | Santi |
| F30 | A back listed as Out stays in until only the championship week, Week 17, is left | Before that he could still return. Sleeper gives his status but not a return date, so a back ruled out for the season stays in until his team puts him on injured reserve. | Default |
| F31 | A call that uses last season's games still uses this season's team scoring | It should reflect the offense he plays in now | Default |
| F32 | No back on injured reserve shows for the rest of 2026 | Too little of the season is left. The rule changes for 2027; see "Still open". | Agreed |
| F33 | A handcuff's workload is under 15 a game while the starter plays, and one at 10 or more is marked as sharing the work | A back who does more than that can be judged by the main ranking. A cutoff of 10 would also drop some real handcuffs. | Agreed |
| F34 | Each team has one handcuff, the back we expect to get the most work | He got the most work in 71% of past takeovers | Default |
| F35 | The starter is the back with the most workload in his last 5 healthy games. One who is out and has missed 3 or more games has been replaced. | By then the backup is the starter | Default |
| F36 | The work a handcuff takes over is estimated as [above](#handcuff-ranking) | The numbers fit what backups got in 2020 to 2025 | Default |
| F37 | His games without the starter count next to an estimate worth 4 games | One or two games can mislead. Weights from 2 to 8 did about the same. | Default |
| F38 | A game without the starter doesn't count if the backup got hurt in it and didn't come back | It doesn't show his full role. Santi spotted this with Sione Vaki in Week 14. The left-hurt rule skips part-timers, so it missed that game. The change made no real difference in the test. | Default |
| F39 | If the starter is out now, the main ranking's number is used | Both lists then agree, and Santi's calls count | Default |
| F40 | Fullbacks don't count | They mostly block and don't take over the job | Default |
| F41 | Only backs on an active roster count, and not ones who are out | They're the ones who could take over now | Default |
| F42 | Games the starter has missed can change the order of handcuffs within 1 point of each other, but not their points | A backup is worth more if his starter is hurt more often, but past injuries are a weak guide. | Agreed |
| F43 | "Within 1 point" is measured from the best handcuff left | Otherwise a chain of close calls could move someone a long way | Default |
| F44 | Only missing 10% or more of his games puts a starter's handcuff ahead | A gap like 18% against 16% is too small to mean anything | Default |
| F45 | A missed game is any team game without an offensive snap since the starter's first season, going back to 2020 | It's what our data shows. It also counts rest days, suspensions and games he was held out of. | Default |

## How we test

1. Go back to a past week, using only what was known then.
2. Rank the top 48 backs by points per game.
3. Compare that order with each back's median for the rest of that season.

The **ranking score** is 1 for a perfect order and 0 for a guess. Unless a table says otherwise, it's the average after Weeks 4, 7 and 10 of 2020 to 2026. Backs need at least 3 games before that week and 3 after it.

**Scores to compare with:** points per game gets 0.57 and the experts get 0.63.

Differences of about 0.01 are too small to trust. The tests are one-off analyses, and their code isn't saved in this repository.

## Still open

- **Decided, not built yet:** from the 2027 season, backs on injured reserve who may return appear in the ranking with an IR tag. The script has to change before that season starts. How it will know who may return isn't settled, because Sleeper gives no return date.
- What to do early in a season, before a back has 5 games: use only the new season, or reach back into the last one.
- Whether the formula misses something for regular starters. Points per game without touchdowns scored 0.59 over the full season, a little better than workload.

## Ideas for the web app

These are for later. Nothing is built, and none of them changes a back's score. They're Santi's ideas unless it says otherwise.

- **Fill-in label:** mark a back whose lead back is out, with the lead back's expected return date. Return dates aren't in our data yet, so they need a source.
- **Workload trend:** compare his workload in his last 2 healthy games with the 3 before. Show it when it's up or down 30% or more. Santi picked 30% after seeing 40% in the mock-up.
- **Rows with a call:** give them a different color.
- **Players who are out:** mark them, or list them separately. Before Week 17, the saved ranking keeps backs who are out in their usual place.
- **Moving a player by eye:** let Santi move a back up or down without changing his score, so the data stays clean.
- **Change label:** mark a back whose quarterback or line has just changed. Claude suggested it, and Santi agreed.

## Changed or dropped

| Earlier idea | What happened |
|---|---|
| Five parts: workload, team environment, efficiency, blocking and quarterback effect | Replaced by F2. On past seasons it scored 0.43, below its own workload part (0.56). |
| Efficiency as a talent part | Replaced by F3 |
| Leave out carries from inside the 5-yard line | Replaced by F5 |
| A target counts as 2 carries, or 2.24 before that | Replaced by F6 |
| Average over the full season | Replaced by F11 |
| The last 5 healthy games for every back, with no exceptions | F22 adds exceptions |
| Half full season, half last 5 games | Claude suggested it; Santi chose F11 |
| Count his share of carries inside the 5 as half of his ownership | Claude suggested it; replaced by F15 |
| Team quality as a third part | Dropped by F20 |
| A flag in the web app for backs scoring more or fewer touchdowns than expected | Dropped by Santi; the gap with the experts does that job |
| A workload trend shown at 25% | Raised by Santi, because it flagged too many players |
| A workload trend shown at 40% | Lowered to 30% by Santi after he saw the mock-up |
| A lower trend cutoff for drops than for jumps | Claude suggested it; Santi chose the same cutoff both ways |
| An adjustment only when the quarterback or line changes | Claude suggested it as a way to keep team environment; dropped by F20 |

## Keeping this document current

Any pull request that changes the formula updates this page too. It describes the current rule, and a replaced one moves to "Changed or dropped".
