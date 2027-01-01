"""Numbers for the KPIs page: how often we and the experts put a player close to where he finished.

Reads accuracy_2026.csv and ranking_history_2026.csv, made by scripts/accuracy.py.
"""
import csv
from collections import defaultdict
import numpy as np

# Santi's cutoffs: (top how many, within how many spots).
GROUPS = {"RB": ((20, 3), (40, 5), (80, 10)), "WR": ((20, 3), (40, 5), (80, 10)),
    "QB": ((5, 3), (10, 5), (20, 10)), "TE": ((5, 3), (10, 5), (20, 10))}
MIN_WEEKS = 4  # weeks of games a list needs
SHOWN = 4  # players in each list of hits and misses


def hit(row, who, groups):
    """Whether his finish was inside the cutoff for the smallest group he was ranked in."""
    by = next((by for top, by in groups if row[who] <= top), None)
    return by is not None and abs(row[who] - row["finish"]) <= by


def group(rows, top, by):
    """Hits and tries for both, and whether the gap is too big to be luck."""
    players = defaultdict(lambda: [0, 0, 0, 0])
    for r in rows:
        for i, who in ((0, "us"), (2, "ex")):
            if r[who] <= top:
                players[r["player_id"]][i] += abs(r[who] - r["finish"]) <= by
                players[r["player_id"]][i + 1] += 1
    a = np.array(list(players.values()))
    # The same player is in many lists, so redraw whole players to see how much luck matters.
    draws = np.random.default_rng(1).multinomial(len(a), [1 / len(a)] * len(a), 2000) @ a
    draws = draws[(draws[:, 1] > 0) & (draws[:, 3] > 0)]
    low, high = np.percentile(draws[:, 0] / draws[:, 1] - draws[:, 2] / draws[:, 3], [2.5, 97.5])
    t = a.sum(0).tolist()
    return dict(top=top, by=by, us=t[:2], ex=t[2:], sure=bool(low > 0 or high < 0))


def best(rows, size):
    """The biggest ones, with each player shown once."""
    out, seen = [], set()
    for r in sorted(rows, key=lambda r: (-size(r), r["week"], r["finish"])):
        if r["player_id"] not in seen and size(r) > 0:
            seen.add(r["player_id"])
            out.append(dict(n=r["name"], tm=r["nfl_team"], w=r["week"], us=r["us"], ex=r["ex"], f=r["finish"]))
    return out[:SHOWN]


def summary(rows, kind):
    rows = [r for r in rows if r["kind"] == kind]
    weeks = defaultdict(int)  # weeks of games behind each list
    for r in rows: weeks[r["week"]] = max(weeks[r["week"]], r["team_games"])
    ready = {w for w, k in weeks.items() if k >= MIN_WEEKS}
    # Until a real list has enough games, show the ones that have any.
    early = kind == "saved" and not ready
    if early: ready = {w for w, k in weeks.items() if k}
    rows = [r for r in rows if r["week"] in ready and r["counted"] == "yes"]
    # A week or two of games can't rule out luck, whatever the spread says.
    grade = lambda mine, top, by: dict(g := group(mine, top, by), sure=g["sure"] and not early)
    out, enough = {}, min([MIN_WEEKS] + [weeks[w] for w in ready])
    for pos, groups in GROUPS.items():
        mine = [r for r in rows if r["position"] == pos]
        if not mine: continue
        miss = lambda r, who: abs(r[who] - r["finish"])
        # Hits and misses are about players who mattered: ranked or finished in the middle group or better.
        near = lambda who: [r for r in mine if min(r[who], r["finish"]) <= groups[1][0] and r[who] <= groups[2][0] and r["games_counted"] >= enough]
        out[pos] = dict(g=[grade(mine, *g) for g in groups], size=min(sum(r["week"] == w for r in mine) for w in {r["week"] for r in mine}),
            hu=best([r for r in near("us") if hit(r, "us", groups)], lambda r: miss(r, "ex") - miss(r, "us")), mu=best(near("us"), lambda r: miss(r, "us")),
            he=best([r for r in near("ex") if hit(r, "ex", groups)], lambda r: miss(r, "us") - miss(r, "ex")), me=best(near("ex"), lambda r: miss(r, "ex")))
    used = sorted({r["week"] for r in rows})
    return dict(lists=len(used), weeks=used, early=int(early), games=max((weeks[w] for w in used), default=0), pos=out)


def read(path):
    return list(csv.DictReader(open(path, encoding="utf-8"))) if path.exists() else []


def build(D):
    rows = read(D / "accuracy_2026.csv")
    for r in rows:
        r["us"], r["ex"] = r["our_rank"], r["expert_rank"]
        for k in ("week", "us", "ex", "finish", "games_counted", "team_games"): r[k] = int(r[k] or 0)
    out = {kind: summary(rows, kind) for kind in ("rebuilt", "saved")}
    days = [r["saved_on"] for r in rows + read(D / "ranking_history_2026.csv") if r["saved_on"]]
    # Opens on the real lists once one has enough games.
    real = out["saved"]["lists"] and not out["saved"]["early"]
    out.update(first=min(days, default=""), min=MIN_WEEKS, show="saved" if real or not out["rebuilt"]["lists"] else "rebuilt")
    print("kpi", {k: (out[k]["lists"], {p: [(g["us"], g["ex"], g["sure"]) for g in v["g"]] for p, v in out[k]["pos"].items()}) for k in ("rebuilt", "saved")})
    return out
