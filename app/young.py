"""The Young section of the Stashes page (Santi, Jan 1, 2027): every QB, RB, WR and TE picked in rounds 1 to 4 of the
last two drafts, minus the top 80 players, with what's holding each one back.

Top 80 (Santi, raised from 60): each ranked player's expected points minus the last weekly starter's at his position in a 12-team league
(12th QB, 12th TE, 72nd RB or WR, since RBs and WRs share the flex spots). The 80 largest come off.
Picks are in draft_picks.csv, from nflverse's draft_picks file."""
import csv, pathlib, re
from statistics import mean, median
from young_notes import LABELS, NOTES, WRITTEN  # build.py reads WRITTEN

here = pathlib.Path(__file__).parent
n = lambda v: float(v or 0)
TOP = 80
POS = ("QB", "RB", "WR", "TE")
# nflverse's draft file has no Sleeper ID. These three never appear in the game stats, or not on a team.
HAND = {"Jarquez Hunter": ("RB", "no team")}


def players(games, skip, owner, out, byid, info):
    pool = lambda *p: sorted((d["p"] for d in out if d["pos"] in p), reverse=True)
    line = {"QB": pool("QB")[11], "TE": pool("TE")[11]}
    line["RB"] = line["WR"] = pool("RB", "WR")[71]
    top = {d["id"] for d in sorted(out, key=lambda d: line[d["pos"]] - d["p"])[:TOP]}
    byname = {r["name"].replace("'", "").lower(): r for r in info.values()}
    rows, gone, blank = [], [], []
    for pick in csv.DictReader(open(here / "draft_picks.csv", encoding="utf-8")):
        name, mine = pick["name"], games.get(pick["gsis_id"], [])
        s = info.get(mine[-1]["player_id"]) if mine else None
        s = s or byname.get(name.replace("'", "").lower())
        if not s and pick["position"] not in POS: continue
        pos, tm = (s["position"], s["nfl_team"]) if s else HAND.get(name, (pick["position"], "no team"))
        if pos not in POS: continue
        pid, name = s["player_id"] if s else "", s["name"] if s else name
        d = byid.get(pid)
        if d and d["id"] in top: gone.append(name); continue
        # Games he played this season. A game still waiting for snap counts counts. QBs need half the snaps.
        def played(g):
            return not g["offense_snaps"] or n(g["offense_snaps"]) > 0 and (pos != "QB" or n(g["offense_snap_pct"]) >= .5)
        this = sorted((g for g in mine if g["season"] == "2026" and played(g)), key=lambda g: int(g["week"]))
        ok = [g for g in this if (g["week"], g["gsis_id"]) not in skip][-3:]
        pt = lambda g: n(g["league_points"])
        # He may have no note yet, if he was in the top 80 when they were written.
        note = NOTES.get(name, "No note on him yet.")
        note = note if isinstance(note, tuple) else (note,)
        o = owner.get(pid)
        label = LABELS.get(name, "")
        if not label: blank.append(name)
        assert len(label) <= 30, name
        # A player outside our rankings gets a short card of his own, with his games listed.
        slug = "young-" + re.sub(r"[^a-z]+", "-", name.lower()).strip("-")
        card = {} if d else dict(gl=[dict(w=int(g["week"]), opp=g["opponent"], s=round(100 * n(g["offense_snap_pct"])) if g["offense_snaps"] else None, p=round(pt(g), 1)) for g in this][::-1])
        rows.append(dict(id=d["id"] if d else slug, lb=label, **card, n=name, pos=pos, tm=tm, st=s["injury_status"] if s else "", y=int(pick["season"]), rd=int(pick["round"]), pk=int(pick["pick"]),
            a=round(mean(map(pt, this)), 1) if this else None, g=len(this), m=round(median(map(pt, ok)), 1) if ok else None, h=len(ok), x=d["p"] if d else None,
            own=o["team"] if o else "", me=int(bool(o and o["roster_id"] == "11")), why=note[0], **(dict(src=note[1], url=note[2]) if len(note) == 3 else {})))
    print("young players with no note", blank, "notes not used", sorted(set(NOTES) - {r["n"] for r in rows} - set(gone)))
    print("young", len(rows), "removed as top 80:", gone, "lines", line, "no games", [r["n"] for r in rows if not r["g"]])
    return rows
