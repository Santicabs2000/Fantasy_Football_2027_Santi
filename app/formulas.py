"""The "How it works" page: one worked example per position and every call, from the same code that makes the rankings."""
import csv
import numpy as np
n = lambda v: float(v or 0)
# Players on Santi's team, so the numbers are ones he knows. If one drops out of the rankings, the best
# ranked player on his team steps in, or the best ranked overall.
EXAMPLE = {"RB": "Josh Jacobs", "WR": "Justin Jefferson", "QB": "Trevor Lawrence", "TE": "Trey McBride"}


def build(D, rank, wrank, qrank, players, teams, g26, skip, base, slope):
    import qb_ranking as q, rb_ranking as rr, te_ranking as te, wr_ranking as wr
    wr.DATA = D
    rows = {(r.get("pos") or ("RB" if r in rank else "QB"), r["name"]): (r, d) for r, d in zip(rank + wrank + qrank, players)}
    example = {}
    for pos, name in EXAMPLE.items():
        # The steps only work on this season's games, so a player judged on last season's can't be the example.
        fits = [(r, d) for (p, _), (r, d) in rows.items() if p == pos and "-" not in r["weeks_used"]]
        example[pos] = min(fits, key=lambda x: (x[0]["name"] != name, not x[1]["me"], x[1]["r"]))
    out = {}
    counted = lambda r, pos: [g for g in rr.healthy_games("2026", g26, pos)[r["player_id"]] if g["week"] in r["weeks_used"].split()]
    # Running back: everything in the score is worth the same number of points, so the steps simply add up.
    r, d = example["RB"]
    gs, t = counted(r, "RB"), r["nfl_team"]
    c, tg = (float(np.mean([n(g[k]) for g in gs])) for k in ("carries", "targets"))
    run, pas, cs, ts = teams.per_game(t, "rushing_tds"), teams.per_game(t, "receiving_tds"), teams.share(gs, "carries"), teams.share(gs, "targets")
    x = run * cs + pas * ts
    assert abs(c + 1.9 * tg - n(r["workload"])) < .06 and abs(x - n(r["expected_tds"])) < .006
    top = rank[:24]
    out["RB"] = dict(id=d["id"], n=r["name"], tm=t, c=c, t=tg, wl=c + 1.9 * tg, run=run, pas=pas, cs=cs, ts=ts, x=x, s=c + 1.9 * tg + 10 * x, base=base, slope=slope, k=len(gs),
        mix=float(np.mean([n(b["workload"]) / n(b["score"]) for b in top])), start=base, add=[c * slope, 1.9 * tg * slope, 10 * x * slope], end=d["p"])
    # Receiver and tight end: points above or below the average relevant player, one part at a time.
    for pos, R in (("WR", wr.WR), ("TE", te.TE)):
        r, d = example[pos]
        mid = wr.scale(rr.healthy_games("2026", g26, pos), g26, teams, R)
        v = wr.parts(counted(r, pos), teams, R)
        add = [R.per_point * w * (v[k] - mid[k][0]) / mid[k][1] for k, w in R.weights.items()]
        out[pos] = dict(id=d["id"], n=r["name"], tm=r["nfl_team"], w=list(R.weights.values()), v=[v[k] for k in R.weights], m=[mid[k][0] for k in R.weights], k=d["k"], pr=int(float(r["team_pass_rank"])),
            pool=R.pool, start=R.base, add=add, end=d["p"])
    r, d = example["QB"]
    own, k = d["av"], d["k"]
    mixed = [(a * k + q.AVERAGE_GAMES * m) / (k + q.AVERAGE_GAMES) for a, m in zip(own, q.AVERAGE_GAME.values())]
    add = [q.PER_POINT * w * (v - q.MIDDLE[p][0]) / q.MIDDLE[p][1] for v, (p, w) in zip(mixed, q.WEIGHTS.items())] + ([d["cg"]] if d["cg"] else [])
    out["QB"] = dict(id=d["id"], n=r["name"], tm=r["nfl_team"], w=list(q.WEIGHTS.values()), v=own, x=mixed, m=[q.MIDDLE[p][0] for p in q.WEIGHTS], k=k, start=q.BASE, add=add, end=d["p"])
    for p, e in out.items():
        assert abs(e["start"] + sum(e["add"]) - e["end"]) < .11, (p, e)
        for key, v in e.items():
            if isinstance(v, float): e[key] = round(v, 3)
            if isinstance(v, list): e[key] = [round(a, 3) for a in v]
    made = {r["player_id"]: r["made_on"] for r in csv.DictReader(open(D / "game_calls.csv", encoding="utf-8"))}
    called = {r["player_id"] for r in rank + wrank + qrank if r["your_call"]}
    assert called <= set(made), ("calls that aren't in game_calls.csv", called - set(made))
    print("calls that have ended or aren't used", sorted(set(made) - called))
    print("examples", out)
    return out
