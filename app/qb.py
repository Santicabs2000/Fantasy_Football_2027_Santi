"""Quarterbacks for the app: the repo's QB ranking, plus each start split into passing, running and team points."""
import re
import numpy as np

n = lambda v: float(v or 0)


def players(D, games, skip, owner):
    import qb_ranking as q
    rows = q.read("qb_ranking_2026.csv")
    adv = {(r["gsis_id"], q.when(r)): r for y in ("2025", "2026") for r in q.read(f"advanced_stats_{y}.csv") if r["position"] == "QB"}
    scored = {}
    for g in q.regular_season(q.nflverse("schedules/games.csv"), "game_type"):
        if g["season"] in ("2025", "2026") and g["home_score"] not in ("", "NA"):
            for side in ("home", "away"): scored[q.TEAM_CODES.get(g[f"{side}_team"], g[f"{side}_team"]), q.when(g)] = n(g[f"{side}_score"])
    status = {r["player_id"]: r for r in q.read("players.csv")}
    g26 = q.read("player_games_2026.csv")
    targets, healthy = q.good_targets("2026", g26), {**q.healthy_games("2026", g26, "WR"), **q.healthy_games("2026", g26, "TE")}
    out = []
    for r in rows:
        all_ = sorted(games[r["gsis_id"]], key=q.when)
        key = lambda g: g["week"] if g["season"] == "2026" else g["season"] + "-" + g["week"]
        used = set(r["weeks_used"].split())
        cnt = [g for g in all_ if key(g) in used]
        assert len(cnt) == len(used), r["name"]
        parts = [q.game_parts(g, adv, scored) for g in cnt]
        for k in ("passing", "running", "team_points"): assert abs(np.mean([p[k] for p in parts]) - n(r["passing_points" if k == "passing" else "running_points" if k == "running" else k])) < .06, (r["name"], k)
        pas = lambda g: .04 * n(g["passing_yards"]) + 4 * n(g["passing_tds"]) - n(g["passing_interceptions"])
        run = lambda g: .1 * n(g["rushing_yards"]) + 6 * n(g["rushing_tds"])
        busy = lambda g: n(g["attempts"]) + n(g["carries"])
        def row(g):
            i = lambda k: int(n(g[k]))
            return dict(w=int(g["week"]), opp=g["opponent"], p=round(n(g["league_points"]), 1), l=round(pas(g) + run(g), 1), ps=round(pas(g), 1), rn=round(run(g), 1),
                yd=i("passing_yards"), td=i("passing_tds"), it=i("passing_interceptions"), ry=i("rushing_yards"), rt=i("rushing_tds"), a=i("attempts"), c=i("carries"), tm=int(scored[g["nfl_team"], q.when(g)]))
        # A start is at least half the snaps, as in the ranking. Snap counts can arrive a day after the game.
        start = lambda g: not g["offense_snaps"] or n(g["offense_snap_pct"]) >= q.START
        this = [g for g in all_ if g["season"] == "2026" and start(g)]
        ok = [g for g in this if (g["week"], g["gsis_id"]) not in skip]
        last = ok[-5:]
        # Arrow (Santi, Jan 1, 2027): his last 3 counted starts against the median of the ones before, which needs 3 of them.
        w = [busy(g) for g in cnt]
        new, old = float(np.mean(w[-3:])), float(np.median(w[:-3])) if len(w) >= 6 else None
        ch = [dict(row(g), u=int(key(g) in used), why=skip[g["week"], g["gsis_id"]]["reason"] if (g["week"], g["gsis_id"]) in skip else "" if g["offense_snaps"] else "waiting for snap counts") for g in this]
        mates = [dict(n=status[m["player_id"]]["name"], st=status[m["player_id"]]["injury_status"], out=int(q.is_out(status[m["player_id"]]["injury_status"])),
            p=round(float(np.mean([n(g["league_points"]) for g in healthy[m["player_id"]] if g["nfl_team"] == r["nfl_team"] and q.when(g) in m["weeks"]])), 1),
            ms=sum(q.when(g) not in m["weeks"] and min(m["weeks"]) < q.when(g) for g in cnt))
            for m in targets[r["nfl_team"]] if m["player_id"] in status and status[m["player_id"]]["nfl_team"] == r["nfl_team"]]
        assert sorted(m["n"] for m in mates if m["out"]) == sorted(x for x in r["teammates_out"].split("; ") if x), r["name"]
        o = owner.get(r["player_id"])
        f = lambda k: round(n(r[k]), 2)
        d = dict(pos="QB", old=[dict(row(g), u=1, why="", y=2025) for g in cnt if g["season"] == "2025"], id=re.sub(r"[^a-z]+", "-", r["name"].lower()).strip("-"), r=int(r["rank"]), n=r["name"],
            tm=r["nfl_team"], st=r["injury_status"], p=round(n(r["expected_points"]), 1), e=int(r["expert_rank"]), g=int(r["gap"]),
            tr=None if old is None else round(new / old - 1, 3), t2=round(new, 1), t3=old,
            last=[row(g) for g in last][::-1], ch=ch, k=len(cnt), x=round(f("expected_passing_tds") + f("expected_rushing_tds"), 2), td=round(f("passing_tds") + f("rushing_tds"), 2),
            tds=[f("passing_tds"), f("expected_passing_tds"), f("rushing_tds"), f("expected_rushing_tds")], av=[n(r["passing_points"]), n(r["running_points"]), n(r["team_points"])],
            mid=[round(q.MIDDLE[k][0], 1) for k in ("passing", "running", "team_points")], rec=sorted(mates, key=lambda m: -m["p"]), cg=n(r["teammate_change"]), pb=n(r["points_before_injuries"]),
            own=o["team"] if o else "", me=int(bool(o and o["roster_id"] == "11")), slot=o["slot"] if o else "")
        if r["your_call"]: d["call"] = dict(why=r["call_reason"], kind=r["call_kind"], wk=r["weeks_used"], p=round(n(r["points_without_call"]), 1), r=int(r["rank_without_call"]))
        out.append(d)
    print("qb arrows", [(d["n"], d["t3"], d["t2"], d["tr"], d["k"]) for d in out if d["tr"] is not None and abs(d["tr"]) >= .2])
    return rows, out
