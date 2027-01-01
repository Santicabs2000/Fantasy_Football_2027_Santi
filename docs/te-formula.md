# TE formula

How the tight end rankings work, and every assumption behind them, with the reason and whose call it was.

Its companions are the [WR formula](wr-formula.md), which it's built from, the [data guide](data-guide.md), which explains the columns, and the [build guide](build-guide.md), which covers how the data was built.

**Status on Jan 1, 2027:** Santi approved the formula and its order. `scripts/te_ranking.py` builds the ranking and saves it in `data/te_ranking_<season>.csv`, every day at 3:30 AM Eastern.

## What it predicts

A tight end's **median weekly score for the rest of the season**, in this league's scoring. It's the same target as for the other positions.

## The formula

> **Score = 35% target share + 50% production + 15% team passing**

These are the receivers' three parts, with team passing counting half as much.

| Part | What it is | Why it's there |
|---|---|---|
| Target share | His targets divided by his team's targets | The best single predictor we tried |
| Production | Points per game from catches, yards and touchdowns | It brings in yardage and scoring |
| Team passing | His team's adjusted yards per attempt: passing yards, plus 20 per touchdown, minus 45 per interception | Good passing helps, but less than it helps receivers |

**Production is pulled toward the average.** We pretend he also had 50 average targets worth 1.76 points each, so a few big plays can't carry his score.

**The three parts are put on one scale first.** Each becomes a count of how far he is from the average relevant tight end. Relevant means the top 24 by points per game this season.

**Example:** Tyler Warren over his full season, through Week 16 of 2026:

1. He had 25% of the Colts' targets and the average was 18%. That adds 0.44.
2. His production was 11.4 points a game and the average was 10.2. That adds 0.18.
3. The Colts were last in the NFL in team passing. That takes off 0.35.

His score was about 0.28, or 10.2 points in a typical game, which ranked 8th. Santi's call below changes which games count.

## Points in a typical game

> **Expected points = 9.41 + 2.95 × score**

This was fitted on relevant tight ends from 2020 to 2026. It misses by 2.9 points on average and lands within 5 points 83% of the time. A tight end's own season average misses by 3.3.

## Which games count

**Every healthy game this season counts the same.** A healthy game is one he played on offense that isn't marked yes in the `remove` column of `data/skip_games_<season>.csv`.

**Santi can call which games count instead,** for a compelling reason. It works the way it does for [receivers](wr-formula.md#which-games-count): a call only picks the games, and the formula sets the rank.

| Tight end | Games that count | Why | Rank without the call | Rank with it |
|---|---|---|---|---|
| Tyler Warren | Week 12 on | Anthony Richardson took over at quarterback | 8 | 4 |

Those ranks are through Week 16 of 2026. The call rests on only four games. In them Warren had 30% of the targets, and his expected points go from 10.2 to 13.0.

## Who is on the list

Tight ends with 3 or more healthy games, an active roster spot and an expert rank. The expert ranks are FantasyPros', through DynastyProcess.

## What we tested

**Santi's theory was that a tight end's place among his own team's receivers sets his tier, and the rest are luck that depends on touchdowns.** We checked the top 24 tight ends after each of Weeks 4 to 13, from 2020 to 2026. That's 221 tight end seasons.

| Place in targets per game on his team | Typical game for the rest of the season |
|---|---|
| 1st | 13.4 |
| 2nd | 10.1 |
| 3rd | 8.5 |
| 4th or lower | 7.6 |

- **The tiers are real, but target share explains them.** At the same share, place made no clear difference.
- **The line that matters is about 20% of the targets.** At or above it, 70% had a median of 10 or more points later. Below it, 31% did. Between 14% and 18%, nothing we tried sorted them well, the experts included.
- **Touchdown streaks fade.** Tight ends under 18% who scored well above expectation went from 0.50 touchdowns a game to 0.23 (107 tight end seasons).

The **ranking score** is 1 for a perfect order and 0 for a guess.

| Order | Ranking score |
|---|---|
| Place on his team | 0.38 |
| Targets per game | 0.44 |
| Points per game | 0.45 |
| The receivers' weights | 0.48 |
| Target share alone | 0.50 |
| **This formula** | **0.51** |
| The experts | 0.52 |

- **The edge over the receivers' weights is small.** It was better in 5 of 7 seasons, and it was picked from about 30 versions.
- **Expected touchdowns, team pass attempts and share of snaps** gave no clear gain.

## Assumptions

**Who** shows whose call it was:

- **Santi:** he decided it.
- **Agreed:** Claude suggested it and Santi said yes.
- **Default:** Claude picked it. Santi hasn't been asked about it directly, so these are the ones most worth questioning.

| # | Assumption | Why | Who |
|---|---|---|---|
| G1 | The target is the median weekly score for the rest of the season | The same as the other positions | Santi |
| G2 | The score is 35% target share, 50% production and 15% team passing | It was among the best tests, and Santi approved its list | Agreed |
| G3 | Target share is used in place of his rank on the team | It explains the tiers and predicted better | Agreed |
| G4 | Production is pulled toward the average with 50 average targets | The same as for receivers | Default |
| G5 | Touchdowns count as scored | Mixing in expected touchdowns didn't help | Default |
| G6 | Every healthy game this season counts the same | The last 5 games predicted worse | Default |
| G7 | Santi can call which games count, and a call never sets a rank | The same as for receivers | Santi |
| G8 | Warren's call starts in Week 12 | Santi wants only his games since Richardson took over | Santi |
| G9 | The scale comes from the top 24 by points per game this season, including injured players | It's the group the formula was tested on | Default |
| G10 | He needs 3 healthy games, an active roster spot and an expert rank | The same as the other positions | Default |
| G11 | Injured reserve is left out, and so is "Out" once only Week 17 is left | The same as the other positions | Default |

## Still open

- What to do early in a season, before a tight end has 3 healthy games.
- Whether tight ends should get manual reviews and expected changes. Both cover only running backs and receivers today.

## Changed or dropped

| Earlier idea | What happened |
|---|---|
| Rank by tiers, from each tight end's place on his team | Replaced by G3 |
| Use the receivers' weights as they are | Replaced by G2 |

## Keeping this document current

Any pull request that changes how tight ends are ranked updates this page too. It describes the current rule, and a replaced one moves to "Changed or dropped".
