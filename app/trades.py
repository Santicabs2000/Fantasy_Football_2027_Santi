"""Numbers behind the Trades page: experts' points, last three games with tags, players with no points.

Every rule here reads the data only, never the news. Sizes are PPR points; 3+ and 5+ are Santi's cutoffs.
"""
import csv, re
import numpy as np

SHOW, WEEKS, FIT_TO = 3, (4, 5, 7, 9, 10, 11, 13), {"RB": 80, "WR": 100, "QB": 32, "TE": 50}
KNOTS = {"RB": [6, 15, 30, 50], "WR": [6, 15, 30, 50], "QB": [6, 12, 24], "TE": [6, 12, 24]}
n = lambda v: float(v or 0)
snaps = lambda g: g["offense_snaps"] == "" or n(g["offense_snaps"]) > 0  # blank until the counts are in
slug = lambda s: re.sub(r"[^a-z]+", "-", s.lower()).strip("-")


def table(folder, name):
    with open(folder / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def expert_curve(folder):
    """What each expert rank went on to score in a typical (median) healthy game, 2020 to 2026."""
    seen = {"RB": [], "WR": [], "QB": [], "TE": []}
    for y in range(2020, 2027):
        skip = {(r["week"], r["gsis_id"]) for r in table(folder, f"skip_games_{y}.csv") if r["remove"] == "yes"}
        later = {}
        for g in table(folder, f"player_games_{y}.csv"):
            if (g["week"], g["gsis_id"]) not in skip and snaps(g) and (g["position"] != "QB" or n(g["offense_snap_pct"]) >= .5):
                later.setdefault(g["gsis_id"], []).append((int(g["week"]), n(g["league_points"])))
        for e in table(folder, f"expert_ranks_{y}.csv"):
            w, p, k = int(e["week"]), e["position"], int(float(e["position_rank"]))
            if w not in WEEKS or p not in seen or k > FIT_TO[p]: continue
            pts = [v for week, v in later.get(e["gsis_id"], []) if week > w]
            if len(pts) >= 3: seen[p].append((y, k, float(np.median(pts))))
    curve = {}
    for p, rows in seen.items():
        basis = lambda k: np.column_stack([np.ones(len(k)), k] + [np.maximum(0, k - q) for q in KNOTS[p]])
        y, k, v = (np.array(c, float) for c in zip(*rows))
        miss = np.concatenate([np.abs(basis(k[y == s]) @ np.linalg.lstsq(basis(k[y != s]), v[y != s], rcond=None)[0] - v[y == s]) for s in set(y)])
        b = np.linalg.lstsq(basis(k), v, rcond=None)[0]
        line = np.maximum(np.minimum.accumulate(basis(np.arange(1, 251.0)) @ b), 0)
        print("expert curve", p, len(k), "players, misses by", miss.mean().round(2), {r: round(float(line[r - 1]), 1) for r in (1, 6, 12, 24, 36, 48, 70, 100) if r <= FIT_TO[p] + 5})
        curve[p] = line
    return curve


def add(D, rank, wrank, qrank, players, games, skip, owner, teams, g26, pts, byname):
    import te_ranking as te, wr_ranking as wr, rb_ranking as rr, manual_reviews as mr
    wr.DATA = mr.DATA = D
    curve = expert_curve(D)
    healthy = {p: rr.healthy_games("2026", g26, p) for p in ("RB", "WR", "TE")}
    rules = {"WR": wr.WR, "TE": te.TE}
    middle = {p: wr.scale(healthy[p], g26, teams, rules[p]) for p in rules}
    worth = lambda pos, gs, team: pts(rr.score(gs, team, teams)[2]) if pos == "RB" else wr.expected_points(wr.score(wr.parts(gs, teams, rules[pos]), middle[pos], rules[pos]), rules[pos])
    # Same formulas as the rankings, so they must give the same points.
    for r in wrank:
        gs = [g for g in healthy[r["pos"]][r["player_id"]] if g["week"] in r["weeks_used"].split()]
        if "-" not in r["weeks_used"]: assert abs(worth(r["pos"], gs, "") - n(r["expected_points"])) < .06, r["name"]
    rain = {r["game_id"] for r in table(D, "game_weather_2026.csv") if r["steady_rain"] == "yes"}
    hurt = {(r["week"], r["gsis_id"]) for r in table(D, "skip_games_2026.csv") if r["reason"] == "left hurt"}
    status = {r["player_id"]: r for r in table(D, "players.csv")}
    passer, whole = {}, {}
    for g in g26:
        if n(g["attempts"]) > n(passer.get((g["nfl_team"], int(g["week"])), {"attempts": 0})["attempts"]): passer[g["nfl_team"], int(g["week"])] = g
    for (t, w), g in passer.items(): whole.setdefault(t, {}).setdefault(g["name"], []).append(w)
    usual_qb = {t: max(q, key=lambda k: len(q[k])) for t, q in whole.items()}
    # Teammates with a real role: 3+ games with the team, and 14.5% of targets or a workload of 8.
    by = {}
    for g in g26:
        if g["position"] in ("RB", "WR", "TE") and g["player_id"] and snaps(g): by.setdefault((g["player_id"], g["nfl_team"]), []).append(g)
    stars, lastteam = {}, {}
    for (i, t), gs in by.items():
        if max(int(g["week"]) for g in gs) >= lastteam.get(i, ("", 0))[1]: lastteam[i] = t, max(int(g["week"]) for g in gs)
    for (i, t), gs in by.items():
        side = "RB" if gs[-1]["position"] == "RB" else "WR"
        real = np.mean([rr.load(g) for g in gs]) >= mr.MATE_WORKLOAD if side == "RB" else mr.share(gs, "WR", teams) >= mr.MATE_SHARE
        if len(gs) >= 3 and real: stars.setdefault((t, side), []).append(dict(i=i, n=gs[-1]["name"], w={int(g["week"]) for g in gs}))
    count = {}
    for r, d in zip(rank + wrank, players):
        pos, i = d["pos"], r["player_id"]
        d["ep"] = round(float(curve[pos][d["e"] - 1]), 1) if d["e"] else None
        mine = [g for g in healthy[pos][i]]
        work = rr.load if pos == "RB" else lambda g: n(g["targets"])
        td = lambda g: n(g["rushing_tds"]) + n(g["receiving_tds"])
        bare = lambda g: n(g["league_points"]) - 6 * td(g)
        usual, rate = np.mean([work(g) for g in mine]), sum(map(bare, mine)) / max(1, sum(map(work, mine)))
        d["g3"] = []
        effect = {}
        def size(m, team):
            """Points our formula gives his games without this teammate, minus his games with him. Needs 3 of each."""
            if m["i"] not in effect:
                ok = [g for g in mine if g["nfl_team"] == team and int(g["week"]) >= min(m["w"])]
                a, b = [g for g in ok if int(g["week"]) not in m["w"]], [g for g in ok if int(g["week"]) in m["w"]]
                effect[m["i"]] = (worth(pos, a, team), worth(pos, b, team), len(a), len(b)) if min(len(a), len(b)) >= 3 else None
            return effect[m["i"]]
        for g in [g for g in games[r["gsis_id"]] if g["season"] == "2026" and snaps(g)][-3:]:
            t, w, tags = g["nfl_team"], int(g["week"]), []
            line = teams.by_game[t, ("2026", w)]
            exp = teams.per_game(t, "rushing_tds") * n(g["carries"]) / (line["carries"] or 1) + teams.per_game(t, "receiving_tds") * n(g["targets"]) / (line["targets"] or 1)
            parts = dict(td=6 * (td(g) - exp), vol=(work(g) - usual) * rate, yds=bare(g) - work(g) * rate)
            if (g["week"], g["gsis_id"]) in hurt: tags.append(dict(k="hurt"))
            if g["game_id"] in rain: tags.append(dict(k="rain"))
            for k, v in parts.items():
                if abs(v) >= SHOW:
                    x = dict(td=[int(td(g)), round(exp, 1)], vol=[round(work(g), 1), round(float(usual), 1)], yds=[])[k]
                    tags.append(dict(k=k, v=round(float(v), 1), x=x))
            q = passer[t, w]["name"]
            if q != usual_qb[t]: tags.append(dict(k="qb", x=[q, usual_qb[t], len(whole[t][usual_qb[t]])]))
            for m in stars.get((t, "RB" if pos == "RB" else "WR"), []):
                if m["i"] == i or lastteam[m["i"]][0] != t and lastteam[m["i"]][1] > max(m["w"]): continue
                before = [v for v in range(1, w) if (t, ("2026", v)) in teams.by_game]
                gone = w not in m["w"] and min(m["w"]) < w
                back = w in m["w"] and before and before[-1] not in m["w"] and min(m["w"]) < w
                if not (gone or back): continue
                s = size(m, t)
                both = [g for g in mine if g["nfl_team"] == t and int(g["week"]) in m["w"]]
                # Under 3 points isn't worth a mention. With too few games to size it, only name a teammate he really played with.
                if abs(s[0] - s[1]) < SHOW if s else len(both) < 3: continue
                v = None if not s else round(float(s[0] - s[1]) * (1 if gone else -1), 1)
                tags.append(dict(k="gone" if gone else "back", n=m["n"], **(dict(v=v, x=[round(float(s[0]), 1), round(float(s[1]), 1), s[2], s[3]]) if s else {})))
            for x in tags: count[x["k"], "tag" if x["k"] not in ("gone", "back") or abs(x.get("v") or 0) >= SHOW else "sentence only"] = count.get((x["k"], "tag" if x["k"] not in ("gone", "back") or abs(x.get("v") or 0) >= SHOW else "sentence only"), 0) + 1
            d["g3"].append(dict(w=w, opp=g["opponent"], p=round(n(g["league_points"]), 1), t=tags, td=int(td(g))))
        d["g3"].reverse()
        three = sum(g["p"] for g in d["g3"])
        d["dep"] = round(100 * 6 * sum(g["td"] for g in d["g3"]) / three) if three > 0 else 0
    print("trade tags", count)
    print("rostered, no expert rank", [d["n"] for d in players if d["own"] and d.get("ep", 0) is None])
    quarterbacks(D, qrank, players[len(rank) + len(wrank):], games, curve["QB"], rain, hurt)
    have = {r["player_id"] for r in rank + wrank + qrank}
    return [dict(id=slug(r["name"]), n=r["name"], pos=r["position"], tm=r["nfl_team"], st=r["injury_status"], own=r["team"], me=int(r["roster_id"] == "11"))
            for r in owner.values() if r["position"] in ("RB", "WR", "QB", "TE") and r["player_id"] not in have]


def quarterbacks(D, qrank, players, games, line, rain, hurt):
    """The same last-three-games tags for quarterbacks, in starts. Two good receivers out is the ranking's 4-point rule."""
    import qb_ranking as q
    adv = {(r["gsis_id"], int(r["week"])): r for r in table(D, "advanced_stats_2026.csv") if r["position"] == "QB"}
    names = {r["player_id"]: r["name"] for r in table(D, "players.csv")}
    skip = {(r["week"], r["gsis_id"]) for r in table(D, "skip_games_2026.csv") if r["remove"] == "yes"}
    good = q.good_targets("2026", q.read("player_games_2026.csv"))
    busy = lambda g: n(g["attempts"]) + n(g["carries"])
    worth = lambda p, r: 4 * p + 6 * r
    bare = lambda g: n(g["league_points"]) - worth(n(g["passing_tds"]), n(g["rushing_tds"]))
    for r, d in zip(qrank, players):
        d["ep"] = round(float(line[min(d["e"], len(line)) - 1]), 1)
        starts = [g for g in games[r["gsis_id"]] if g["season"] == "2026" and (g["offense_snaps"] == "" or n(g["offense_snap_pct"]) >= q.START)]
        mine = [g for g in starts if (g["week"], g["gsis_id"]) not in skip]
        usual, rate = np.mean([busy(g) for g in mine]), sum(map(bare, mine)) / sum(map(busy, mine))
        d["g3"], d["dep"] = [], 0
        for g in starts[-3:]:
            w, a, tags = int(g["week"]), adv.get((g["gsis_id"], int(g["week"]))), []
            td = n(g["passing_tds"]) + n(g["rushing_tds"])
            if (g["week"], g["gsis_id"]) in hurt: tags.append(dict(k="hurt"))
            if g["game_id"] in rain: tags.append(dict(k="rain"))
            parts = dict(vol=(busy(g) - usual) * rate, yds=bare(g) - busy(g) * rate)
            if a: parts = dict(td=worth(n(g["passing_tds"]) - n(a["exp_passing_tds"]), n(g["rushing_tds"]) - n(a["exp_rushing_tds"])), **parts)
            for k, v in parts.items():
                if abs(v) >= SHOW:
                    tags.append(dict(k=k, v=round(float(v), 1), x=dict(td=[int(td), round(n(a["exp_passing_tds"]) + n(a["exp_rushing_tds"]), 1)] if a else [], vol=[int(busy(g)), round(float(usual), 1)], yds=[])[k]))
            gone = [names[m["player_id"]] for m in good[g["nfl_team"]] if q.when(g) not in m["weeks"] and min(m["weeks"]) < q.when(g) and m["player_id"] in names]
            if len(gone) >= 2: tags.append(dict(k="recs", v=-4, x=gone))
            d["g3"].append(dict(w=w, opp=g["opponent"], p=round(n(g["league_points"]), 1), t=tags, td=int(td)))
        d["g3"].reverse()
