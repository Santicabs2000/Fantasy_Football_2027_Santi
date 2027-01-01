"""Build the app's one page from the tables in data/. It needs numpy.

Usage: python app/build.py <folder to write to>

It stops, and so leaves yesterday's page up, if the page's numbers don't match the
rankings. Hand-written news that no longer fits is left out and listed instead.
"""
import csv, json, sys, pathlib, re, shutil
from datetime import datetime, timezone
import numpy as np
here = pathlib.Path(__file__).parent
sys.path[:0] = [str(here), str(here.parent / "scripts")]
D, OUT = here.parent / "data", pathlib.Path(sys.argv[1])
rd = lambda n: list(csv.DictReader(open(D / n, encoding="utf-8")))
n = lambda v: float(v or 0)
load = lambda g: n(g["carries"]) + 1.9 * n(g["targets"])
tds = lambda g: n(g["rushing_tds"]) + n(g["receiving_tds"])
rank = rd("rb_ranking_2026.csv")
# Turns a score into points, with the numbers the handcuff ranking uses.
from rb_handcuffs import POINTS_BASE as base, POINTS_PER_SCORE as slope
pts = lambda s: round(base + slope * n(s), 1)
skip = {(r["week"], r["gsis_id"]): r for r in rd("skip_games_2026.csv") if r["remove"] == "yes"}
games = {}
for y in ("2025", "2026"):
    for g in rd(f"player_games_{y}.csv"):
        games.setdefault(g["gsis_id"], []).append(g)
owner = {r["player_id"]: r for r in rd("rosters.csv")}
out = []
for r in rank:
    all_ = sorted(games[r["gsis_id"]], key=lambda g: (g["season"], int(g["week"])))
    used = set(r["weeks_used"].split())
    key = lambda g: g["week"] if g["season"] == "2026" else g["season"] + "-" + g["week"]
    cnt = [g for g in all_ if key(g) in used]
    assert len(cnt) == len(used), r["name"]
    assert abs(np.mean([load(g) for g in cnt]) - n(r["workload"])) < .06, r["name"]
    this = [g for g in all_ if g["season"] == "2026"]
    ok = [g for g in this if (g["week"], g["gsis_id"]) not in skip]
    last = ok[-5:]
    w = [load(g) for g in last]
    tr = (np.mean(w[-2:]) / np.mean(w[:-2]) - 1) if len(w) == 5 and np.mean(w[:-2]) > 0 else None
    o = owner.get(r["player_id"])
    row = lambda g: dict(w=int(g["week"]), opp=g["opponent"], c=int(n(g["carries"])), t=int(n(g["targets"])), l=round(load(g), 1), p=round(n(g["league_points"]), 1))
    ch = []
    for g in this:
        s = skip.get((g["week"], g["gsis_id"]))
        if s and s["reason"] == "no offensive snaps": continue
        ch.append(dict(row(g), u=int(key(g) in used), why=s["reason"] if s else ""))
    old = [dict(row(g), u=1, why="", y=2025) for g in cnt if g["season"] == "2025"]
    d = dict(old=old, id=re.sub(r"[^a-z]+", "-", r["name"].lower()).strip("-"), r=int(r["rank"]), n=r["name"], tm=r["nfl_team"], st=r["injury_status"],
        p=pts(r["score"]), e=int(r["expert_rank"]), g=int(r["gap"]), tr=None if tr is None else round(tr, 3),
        t2=round(float(np.mean(w[-2:])), 1), t3=round(float(np.mean(w[:-2])), 1) if len(w) == 5 else None,
        last=[row(g) for g in last][::-1], ch=ch, x=n(r["expected_tds"]), td=round(float(np.mean([tds(g) for g in cnt])), 2), k=len(cnt),
        own=o["team"] if o else "", me=int(bool(o and o["roster_id"] == "11")), slot=o["slot"] if o else "")
    if r["your_call"]:
        d["call"] = dict(why=r["call_reason"], kind=r["call_kind"], wk=r["weeks_used"], p=pts(r["score_without_call"]), r=int(r["rank_without_call"]))
    out.append(d)
for d in out: d["pos"] = "RB"
# Receivers: one row each in the WR ranking file. Weekly target share comes from player games.
# Tight ends use the same three parts and the same columns, so they join the receivers here.
wrank = [dict(r, pos="WR") for r in rd("wr_ranking_2026.csv")] + [dict(r, pos="TE") for r in rd("te_ranking_2026.csv")]
for r in wrank:
    all_ = sorted(games[r["gsis_id"]], key=lambda g: (g["season"], int(g["week"])))
    used = set(r["weeks_used"].split())
    key = lambda g: g["week"] if g["season"] == "2026" else g["season"] + "-" + g["week"]
    cnt = [g for g in all_ if key(g) in used]
    assert len(cnt) == len(used), r["name"]
    ok = [g for g in all_ if g["season"] == "2026" and (g["week"], g["gsis_id"]) not in skip]
    last, sh = ok[-5:], lambda g: 100 * n(g["target_share"])
    # Arrow (Santi, Jan 1, 2027): his last 3 healthy games against the median of the ones before, which needs 3 of them.
    w = [sh(g) for g in ok]
    new, usual = float(np.mean(w[-3:])), float(np.median(w[:-3])) if len(w) >= 6 else None
    tr = new / usual - 1 if usual else None
    o = owner.get(r["player_id"])
    row = lambda g: dict(w=int(g["week"]), opp=g["opponent"], t=int(n(g["targets"])), c=int(n(g["receptions"])), yd=int(n(g["receiving_yards"])), l=round(sh(g), 1), p=round(n(g["league_points"]), 1))
    ch = []
    for g in all_:
        sk = skip.get((g["week"], g["gsis_id"])) if g["season"] == "2026" else None
        if g["season"] != "2026" or sk and sk["reason"] == "no offensive snaps": continue
        ch.append(dict(row(g), u=int(key(g) in used), why=sk["reason"] if sk else ""))
    old = [dict(row(g), u=1, why="", y=2025) for g in cnt if g["season"] == "2025"]
    d = dict(pos=r["pos"], old=old, id=re.sub(r"[^a-z]+", "-", r["name"].lower()).strip("-"), r=int(r["rank"]), n=r["name"], tm=r["nfl_team"], st=r["injury_status"],
        p=round(n(r["expected_points"]), 1), e=int(r["expert_rank"]) if r["expert_rank"] else None, g=int(r["gap"]) if r["gap"] else None, tr=None if tr is None else round(tr, 3),
        t2=round(new, 1), t3=None if usual is None else round(usual, 1),
        last=[row(g) for g in last][::-1], ch=ch, x=n(r["expected_tds"]), td=n(r["actual_tds"]), k=len(cnt), ts=round(100 * n(r["target_share"]), 1),
        tp=round(n(r["team_pass"]), 1), tpr=int(float(r["team_pass_rank"])), own=o["team"] if o else "", me=int(bool(o and o["roster_id"] == "11")), slot=o["slot"] if o else "")
    if r["your_call"]:
        d["call"] = dict(why=r["call_reason"], kind="", wk=r["weeks_used"], p=round(n(r["points_without_call"]), 1), r=int(r["rank_without_call"]))
    out.append(d)
# Quarterbacks: qb.py reads the QB ranking and works out each start's points.
import qb
qrank, qbs = qb.players(D, games, skip, owner)
out += qbs
# Two ranked players can share a name, so the later one's link gets his position too.
taken = set()
for d in out:
    while d["id"] in taken: d["id"] += "-" + d["pos"].lower()
    taken.add(d["id"])
notes = json.load(open(here / "notes.json", encoding="utf-8"))
byname = {d["n"]: d for d in out}
# Labels come from the repo's expected_changes file. notes.json only adds hand-read news, and small notes with no label.
import rb_ranking as rr
g26 = rr.read("player_games_2026.csv")
teams = rr.Teams("2026", g26)
byid = {r["player_id"]: d for r, d in zip(rank + wrank + qrank, out)}
begun_week = max(int(g["week"]) for g in g26)
playing = {g["nfl_team"] for g in g26 if int(g["week"]) == begun_week}
# The week his notes should be about: the newest one until all its games are in.
on_report = {r["nfl_team"] for r in rd("practice_reports_2026.csv") if int(r["week"]) == begun_week}
week_ahead = begun_week + (on_report <= playing)
for r in rd("expected_changes_2026.csv"):
    d, size = byid[r["player_id"]], n(r["change"])
    assert abs(n(r["points_now"]) - d["p"]) < .11, r["name"]
    d["lab"] = dict(lv={"5+": 5, "3 to 5": 3}.get(r["label"], 1), size=size if r["change"] else None, then=n(r["points_then"]) if r["change"] else None,
        when={"next season": "2027", "no sign yet": "when he's back"}.get(r["when"], r["when"]), mate=r["teammate"], ms=r["teammate_status"], lw=int(r["teammate_last_week"]),
        role=n(r["teammate_role"]), wo=int(r["games_without"]), of=int(r["games_counted"]), more=r["other_teammates"])
stale = []
for k, v in notes["labels"].items():
    # A note about one week goes once that week is over, and so does one on a player who isn't ranked any more.
    week = re.fullmatch(r"Wk (\d+)", v.get("when", ""))
    if k not in byname or week and int(week[1]) < week_ahead: stale.append(k); continue
    d, v = byname[k], {("nt" if x == "t" else "nm" if x == "more" else x): y for x, y in v.items()}
    if "lab" not in d: d["lab"] = dict(v, lv=0)
    elif d["lab"]["mate"] == v.get("mate"): d["lab"].update({x: y for x, y in v.items() if x not in ("mate", "when")})
print("news notes left out", stale)
print("labels", [(d["n"], d["lab"]["lv"], d["lab"].get("size")) for d in out if "lab" in d])
who = {r["name"]: r for r in rd("players.csv") if r["position"] == "RB"}
def person(pid, name, team, st):
    o = owner.get(pid)
    return dict(id=byname[name]["id"] if name in byname else "", n=name, tm=team, st=st, own=o["team"] if o else "", me=int(bool(o and o["roster_id"] == "11")))
cuffs = [dict(person(r["player_id"], r["name"], r["nfl_team"], r["injury_status"]), r=int(r["rank"]), p=round(n(r["expected_points"]), 1), s=r["starter"], sst=r["starter_status"],
    sh=int(bool(r["shares_work"])), nx=r["next_back"]) for r in rd("rb_handcuffs_2026.csv")]
cuffs.sort(key=lambda c: c["r"])
stash = dict(cuffs=cuffs)
print("handcuffs not in ranking", [c["n"] for c in cuffs if not c["id"]])
# Practice days and whether he played, by week, from the repo's practice table.
# F full, L limited, D none, - not listed, ? no record, . not yet. The page shows F and - the same.
CODE = {"full": "F", "limited": "L", "none": "D", "not listed": "-", "": "."}
prac, clubs, begun = {}, set(), 0
for r in rd("practice_reports_2026.csv"):
    clubs.add((r["nfl_team"], int(r["week"])))
    if any(r[f"practice_{i}"] in ("full", "limited", "none") for i in (1, 2, 3)): begun = max(begun, int(r["week"]))
    prac[r["gsis_id"], int(r["week"])] = r["nfl_team"], r["roster_status"], "".join(CODE.get(r[f"practice_{i}"], "?") for i in (1, 2, 3))
through = int(rank[0]["through_week"])
done = {(g["nfl_team"], int(g["week"])) for g in g26}
for r, d in zip(rank + wrank + qrank, out):
    # Snap counts arrive a day late, so a game without them yet counts as played.
    snaps = {int(g["week"]): n(g["offense_snap_pct"]) if g["offense_snaps"] else 1 for g in games[r["gsis_id"]] if g["season"] == "2026"}
    d["pr"] = []
    for w in range(1, max(through, begun) + 1):
        if (r["gsis_id"], w) in prac:
            t, st, days = prac[r["gsis_id"], w]
            # On reserve or the practice squad he isn't on the report, so say that instead of green.
            off = {"reserve list": "res", "practice squad": "ps"}.get(st)
            if off and not snaps.get(w) and not set(days) & set("FLD"): d["pr"].append([w, off] if (t, w) in done else [w, off, None])
            else: d["pr"].append([w, days, int(snaps.get(w, 0) > 0) if (t, w) in done else None])
        else:
            near = [prac[r["gsis_id"], v][0] for v in (w - 1, w + 1) if (r["gsis_id"], v) in prac]
            d["pr"].append([w, "bye" if near and (near[0], w) not in clubs else "none"])
    d["gp"] = [sum(len(x) > 2 and x[2] == 1 for x in d["pr"]), sum(x[1] not in ("bye", "none") and not (len(x) > 2 and x[2] is None) for x in d["pr"])]
full = max(w for w in range(1, through + 1) if all((t, w) in done for t, v in clubs if v == w))
extra = sum(1 for t, w in done if w == through) // 2 if through > full else 0
meta = dict(thru=f"Week {full}" + (f", plus {extra} Week {through} game{'s' * (extra > 1)}" if extra else ""), teams=sorted({r["team"] for r in owner.values() if r["roster_id"] != "11"}, key=str.lower), week=int(rank[0]["through_week"]), expert=rank[0]["expert_date"], asof=next(iter(owner.values()))["as_of"])
# Roster cap for the Trades page: 8 starters and 5 bench, plus 2 IR (the league's 2026 settings).
oth = lambda t, f=lambda r: True: sum(r["team"] == t and r["position"] not in ("RB", "WR", "QB", "TE") and f(r) for r in owner.values())
meta.update(me=next(r["team"] for r in owner.values() if r["roster_id"] == "11"), spots=13, ir=2,
    cap={t: dict(oth=oth(t), othOut=oth(t, lambda r: r["injury_status"] in ("Out", "IR"))) for t in {r["team"] for r in owner.values()}})
out0 = list(out)
out.sort(key=lambda d: (-d["p"], d["pos"] != "WR", d["r"]))
for i, d in enumerate([d for d in out if d["pos"] in ("RB", "WR")]): d["i"] = i + 1
# Manual reviews: players flagged for Santi to look at. A flag never moves a rank.
bygsis, info = {r["gsis_id"]: d for r, d in zip(rank + wrank + qrank, out0)}, {r["player_id"]: r for r in rd("players.csv")}
def mates(r):
    """Two absent teammates share a row, split by " / ". A trade row has a source but no teammate."""
    cols = [r[k].split(" / ") for k in ("teammate", "expected_return", "source_name", "source_url", "source_date")]
    assert len({len(c) for c in cols}) == 1, r["name"]
    return [dict(n=a, ret=b, src=c, url=u, date=t) for a, b, c, u, t in zip(*cols) if u]
reviews = []
for r in rd("manual_reviews_2026.csv"):
    # Players he already made a call on stay off. The list marks them; drop that mark if something new flags one.
    if r.get("already_called") == "yes": continue
    d, o, i = bygsis.get(r["gsis_id"]), owner.get(r["player_id"]), info.get(r["player_id"], {})
    if d: assert not r["rank_now"] or int(r["rank_now"]) == d["r"], r["name"]
    num = lambda k: int(float(r[k])) if r[k] else None
    reviews.append(dict(g=r["group"], o=int(r["order"]), id=d["id"] if d else "", n=r["name"], pos=r["position"], tm=r["nfl_team"], st=i.get("injury_status", ""),
        own=o["team"] if o else "", me=int(bool(o and o["roster_id"] == "11")), wf=r["weeks_flagged"], why=r["reason"], r=num("rank_now"), e=num("expert_rank"), rr=num("rank_recent"),
        rp=round(n(r["points_recent"]), 1) if r["points_recent"] else None, rw=r["recent_weeks"], p=d["p"] if d else None, 
        big=int(r["big_change"] == "yes"), mates=mates(r)))
    x = reviews[-1]
    if x["rp"] is not None and d and x["rr"] == d["r"] and abs(x["rp"] - d["p"]) < .11: x["rp"] = d["p"]  # rounding only
reviews.sort(key=lambda r: r["o"])
# A flagged player who isn't ranked has no page to open, so he's left out.
print("reviews left out, not ranked", [r["n"] for r in reviews if not r["id"]])
reviews = [r for r in reviews if r["id"]]
assert not [r["n"] for r in reviews if next(d for d in out if d["id"] == r["id"]).get("call")], "a player with a call is still on the list"
stash["rev"] = reviews
print("reviews", {g: sum(r["g"] == g for r in reviews) for g in ("share", "trade", "teammate")}, "unranked", [r["n"] for r in reviews if not r["id"]])
# Trades page. trades.py adds the experts' points, each player's last three games and rostered players with no points.
import trades
stash["out"] = trades.add(D, rank, wrank, qrank, out0, games, skip, owner, teams, g26, pts, byname)
import young
stash["young"] = young.players(games, skip, owner, out0, byid, info)
import formulas
meta["young"] = young.WRITTEN
meta["built"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
meta["how"] = formulas.build(D, rank, wrank, qrank, out0, teams, g26, skip, float(base), float(slope))
import kpi
meta["kpi"] = kpi.build(D)
html = (here / "template.html").read_text(encoding="utf-8")
js = json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace("},{\"old\"", "},\n{\"old\"").replace("<", "\\u003c")
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "index.html").write_text(html.replace("/*DATA*/[]", js).replace("/*STASH*/{}", json.dumps(stash, ensure_ascii=False).replace("}, {", "},\n{").replace("<", "\\u003c")).replace("/*META*/{}", json.dumps(meta, ensure_ascii=False).replace("<", "\\u003c")), encoding="utf-8")
print(len(out), meta)
# The open app checks version.json to learn that there's a newer page.
(OUT / "version.json").write_text(json.dumps(dict(built=meta["built"])), encoding="utf-8")
for name in ("icon.png", "manifest.json"): shutil.copy(here / name, OUT / name)
