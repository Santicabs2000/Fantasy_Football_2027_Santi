"""Rank tight ends for the rest of the season, next to the experts.

data/te_ranking_2026.csv    one row per tight end

Score = 35% target share + 50% production + 15% team passing. These are the same
three parts as for receivers, so the work happens in wr_ranking.py. Only the
numbers below differ. docs/te-formula.md explains every part.

Every healthy game this season counts equally, unless Santi made a call in
data/game_calls.csv on which games count. A call never sets a rank by hand.

Run it with: python scripts/te_ranking.py (after the other daily scripts)
"""

from wr_ranking import Rules, rank

TE = Rules(
    position="TE", plural="tight ends", weights={"share": 0.35, "production": 0.50, "passing": 0.15},
    pool=24, recent_pool=False, average_target=1.76, base=9.41, per_point=2.95,
)

if __name__ == "__main__":
    rank(TE)
