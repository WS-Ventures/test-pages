#!/usr/bin/env python3
"""Build the made-up Harbor Twelve season and render every League Desk page from it.

Everything here is invented: league, teams, owners, players and scores.
One seeded run writes season.json and every HTML page, so no number on any
page can disagree with another.

Run from anywhere:  python3 league-media/sample/_data/season.py
Python 3 standard library only.
"""
import html
import itertools
import json
import random
from pathlib import Path

SEED = 619
HERE = Path(__file__).resolve().parent
SITE = HERE.parent.parent  # league-media/

LEAGUE = "The Harbor Twelve"
EDITOR = "Marlowe Reyes"
FIRST_SEASON = 2014
SEASON = 2026
REG_WEEKS = 13
PLAYED_WEEKS = 12
SEATS = 6
BYES = 2

TEAMS = [
    ("Fourth and Forever", "Marcus"),
    ("Lake Effect", "Dev"),
    ("Kickers Matter", "Tomás"),
    ("Garbage Time All-Stars", "Elliot"),
    ("The Handoff", "Grady"),
    ("Prevent Defense", "Nate"),
    ("Two-Minute Drill", "Ramon"),
    ("Practice Squad Heroes", "Pete"),
    ("Bye Week Bandits", "Wes"),
    ("Punt Return Club", "Arjun"),
    ("The Commissioner's Nephew", "Colby"),
    ("Waiver Wire Wizards", "Luis"),
]
N = len(TEAMS)

# Invented player names. Surnames are made-up English place-style words.
FIRST = ["Ansel", "Bram", "Calloway", "Dashiell", "Ezra", "Fenwick", "Gideon", "Holt",
         "Ignatius", "Jory", "Kellan", "Lorne", "Marek", "Niall", "Orrin", "Percival",
         "Quill", "Rufus", "Silas", "Thaddeus", "Ulric", "Vaughn", "Wendell", "Yardley",
         "Zeb", "Alder", "Booker", "Cassius", "Dorian", "Emrys"]
LAST = ["Ashcombe", "Brightwater", "Coldbrook", "Dunmore", "Elderfield", "Fernsby",
        "Greywell", "Hollowmere", "Ironvale", "Kettleby", "Larkspur", "Millbrook",
        "Northcote", "Oakhurst", "Pellingham", "Quarrendon", "Redfern", "Stonebridge",
        "Thistlewood", "Underhill", "Vexley", "Yarrowby", "Marchbank", "Tallisford",
        "Gorseway", "Bramblett", "Fallowfield", "Wickstead", "Harrowgate", "Copperleigh"]

ROSTER_SHAPE = [  # (position, starter slot or None for bench)
    ("QB", "QB"), ("RB", "RB"), ("RB", "RB"), ("WR", "WR"), ("WR", "WR"), ("WR", "WR"),
    ("TE", "TE"), ("RB", "FLEX"), ("K", "K"),
    ("QB", None), ("RB", None), ("WR", None), ("WR", None), ("TE", None),
]
POS_MEAN = {"QB": 21, "RB": 14, "WR": 13, "TE": 9, "K": 9}
POS_SD = {"QB": 7, "RB": 7, "WR": 7, "TE": 5, "K": 4}
DAYS = ["Thursday", "Sunday", "Monday"]


# ---------------------------------------------------------------- helpers
def round_robin(order):
    arr = list(order)
    rounds = []
    for _ in range(len(arr) - 1):
        rounds.append([(arr[i], arr[len(arr) - 1 - i]) for i in range(len(arr) // 2)])
        arr = [arr[0], arr[-1]] + arr[1:-1]
    return rounds


def tally(games):
    """games: list of dicts with home, away, hs, as. Returns wins, losses, pf, pa, h2h."""
    w = [0] * N
    l = [0] * N
    pf = [0] * N
    pa = [0] * N
    h2h = [[0] * N for _ in range(N)]
    for g in games:
        a, b, sa, sb = g["a"], g["b"], g["sa"], g["sb"]
        pf[a] += sa; pa[a] += sb; pf[b] += sb; pa[b] += sa
        win, lose = (a, b) if sa > sb else (b, a)
        w[win] += 1; l[lose] += 1; h2h[win][lose] += 1
    return w, l, pf, pa, h2h


def order_group(group, h2h, pf, pf_known):
    """All possible orders of a group tied on wins: head to head among them, then points for."""
    if len(group) == 1:
        return [list(group)]

    def pct(t):
        won = sum(h2h[t][o] for o in group if o != t)
        lost = sum(h2h[o][t] for o in group if o != t)
        return won / (won + lost) if won + lost else 0.5

    p = {t: pct(t) for t in group}
    levels = sorted(set(p.values()), reverse=True)
    if len(levels) > 1:
        out = [[]]
        for lv in levels:
            sub = [t for t in group if p[t] == lv]
            out = [r + s for r in out for s in order_group(sub, h2h, pf, pf_known)]
        return out
    if pf_known:
        return [sorted(group, key=lambda t: (-pf[t], t))]
    return [list(x) for x in itertools.permutations(group)]


def standings_orders(w, h2h, pf, pf_known=True):
    out = [[]]
    for wins in sorted(set(w), reverse=True):
        group = [t for t in range(N) if w[t] == wins]
        out = [r + s for r in out for s in order_group(group, h2h, pf, pf_known)]
    return out


def status_table(played, remaining):
    """Enumerate every result of the remaining games.
    Returns list of (results tuple, {team: (playoff_state, bye_state)}) where a state is
    'in', 'out' or 'pf' (points for decides)."""
    rows = []
    for res in itertools.product([0, 1], repeat=len(remaining)):
        fake = list(played)
        for (a, b), r in zip(remaining, res):
            fake.append({"a": a, "b": b, "sa": 1 if r == 0 else 0, "sb": 0 if r == 0 else 1})
        w, l, pf, pa, h2h = tally(fake)
        orders = standings_orders(w, h2h, pf, pf_known=not remaining)
        st = {}
        for t in range(N):
            seats = {o.index(t) for o in orders}
            po = "in" if max(seats) < SEATS else ("out" if min(seats) >= SEATS else "pf")
            by = "in" if max(seats) < BYES else ("out" if min(seats) >= BYES else "pf")
            st[t] = (po, by)
        rows.append((res, st))
    return rows


def summarize_status(rows):
    s = {}
    for t in range(N):
        po = {st[t][0] for _, st in rows}
        by = {st[t][1] for _, st in rows}
        s[t] = {
            "playoff": "clinched" if po == {"in"} else ("eliminated" if po == {"out"} else "alive"),
            "bye": "clinched" if by == {"in"} else ("eliminated" if by == {"out"} else "alive"),
        }
    return s


def fmt(n):
    return f"{n:,}"


def ordinal(n):
    if 10 <= n % 100 <= 20:
        suf = "th"
    else:
        suf = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf}"


WORDS = {0: "zero", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven",
         8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen"}


def word(n):
    return WORDS.get(n, str(n))


def join_and(items):
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return ", ".join(items[:-1]) + f" and {items[-1]}"


# ---------------------------------------------------------------- build
def simulate_past_season(rng, year):
    strength = [rng.gauss(118, 8) for _ in range(N)]
    rounds = round_robin(rng.sample(range(N), N))
    extra = rng.sample(range(len(rounds)), 2)
    weeks = rounds + [rounds[extra[0]], rounds[extra[1]]]
    games = []
    for wk, pairs in enumerate(weeks, 1):
        for a, b in pairs:
            while True:
                sa = max(50, round(rng.gauss(strength[a], 24)))
                sb = max(50, round(rng.gauss(strength[b], 24)))
                if sa != sb:
                    break
            games.append({"season": year, "week": wk, "a": a, "b": b, "sa": sa, "sb": sb, "type": "regular"})
    w, l, pf, pa, h2h = tally(games)
    order = standings_orders(w, h2h, pf)[0]
    seeds = order[:SEATS]

    def play(a, b, wk, kind):
        while True:
            sa = max(50, round(rng.gauss(strength[a], 24)))
            sb = max(50, round(rng.gauss(strength[b], 24)))
            if sa != sb:
                break
        g = {"season": year, "week": wk, "a": a, "b": b, "sa": sa, "sb": sb, "type": kind}
        games.append(g)
        return (a, b) if sa > sb else (b, a)

    w1, _ = play(seeds[2], seeds[5], 14, "playoff")
    w2, _ = play(seeds[3], seeds[4], 14, "playoff")
    low, high = sorted([w1, w2], key=lambda t: -seeds.index(t))  # low = worse seed
    f1, _ = play(seeds[0], low, 15, "playoff")
    f2, _ = play(seeds[1], high, 15, "playoff")
    champ, runner = play(f1, f2, 16, "final")
    final = games[-1]
    return {
        "year": year, "games": games, "seeds": seeds, "champion": champ, "runner_up": runner,
        "final": {"winner_score": max(final["sa"], final["sb"]), "loser_score": min(final["sa"], final["sb"])},
        "record": {t: [w[t], l[t]] for t in range(N)},
    }


def build(seed=SEED):
    rng = random.Random(seed)
    # past seasons
    history = [simulate_past_season(rng, y) for y in range(FIRST_SEASON, SEASON)]

    # this season: rosters
    strength = [rng.uniform(0.9, 1.12) for _ in range(N)]
    names = rng.sample([f"{f} {l}" for f in FIRST for l in LAST], N * len(ROSTER_SHAPE))
    rosters = []
    k = 0
    for t in range(N):
        team = []
        for pos, slot in ROSTER_SHAPE:
            mean = POS_MEAN[pos] * strength[t] * rng.uniform(0.8, 1.2) * (0.8 if slot is None else 1)
            team.append({"name": names[k], "pos": pos, "slot": slot, "mean": round(mean, 1)})
            k += 1
        rosters.append(team)

    rounds = round_robin(rng.sample(range(N), N))
    extra = rng.sample(range(len(rounds)), 2)
    schedule = rounds + [rounds[extra[0]], rounds[extra[1]]]

    games = []
    for wk, pairs in enumerate(schedule, 1):
        if wk > PLAYED_WEEKS:
            break
        for a, b in pairs:
            box = {}
            for t in (a, b):
                lines = []
                for p in rosters[t]:
                    pts = max(0, round(rng.gauss(p["mean"], POS_SD[p["pos"]] * (1 if p["slot"] else 0.8))))
                    day = rng.choices(DAYS, weights=[12, 76, 12])[0]
                    lines.append({"name": p["name"], "pos": p["pos"], "slot": p["slot"], "pts": pts, "day": day})
                box[t] = lines
            sa = sum(x["pts"] for x in box[a] if x["slot"])
            sb = sum(x["pts"] for x in box[b] if x["slot"])
            if sa == sb:  # no ties: the home kicker gets one more point
                for x in box[a]:
                    if x["slot"] == "K":
                        x["pts"] += 1
                sa += 1
            games.append({"season": SEASON, "week": wk, "a": a, "b": b, "sa": sa, "sb": sb,
                          "type": "regular", "box": {str(a): box[a], str(b): box[b]}})
    remaining = [tuple(p) for p in schedule[REG_WEEKS - 1]]
    return {"seed": seed, "history": history, "rosters": rosters, "schedule": schedule,
            "games": games, "remaining": remaining}


# ---------------------------------------------------------------- analysis
def analyse(d):
    games = d["games"]
    remaining = d["remaining"]
    w, l, pf, pa, h2h = tally(games)
    order = standings_orders(w, h2h, pf)[0]

    def streak(t):
        res = []
        for g in sorted([g for g in games if t in (g["a"], g["b"])], key=lambda g: g["week"]):
            won = (g["sa"] > g["sb"]) == (g["a"] == t)
            res.append("W" if won else "L")
        n = 1
        while n < len(res) and res[-n - 1] == res[-1]:
            n += 1
        return f"{res[-1]}{n}", res

    lead = order[0]
    table = []
    for seat, t in enumerate(order, 1):
        s, res = streak(t)
        gb = ((w[lead] - w[t]) + (l[t] - l[lead])) / 2
        table.append({"seat": seat, "team": t, "w": w[t], "l": l[t], "pf": pf[t], "pa": pa[t],
                      "streak": s, "last3": res[-3:], "gb": gb})

    rows12 = status_table(games, remaining)
    status12 = summarize_status(rows12)
    week11_games = [g for g in games if g["week"] <= PLAYED_WEEKS - 1]
    rem11 = [(g["a"], g["b"]) for g in games if g["week"] == PLAYED_WEEKS] + list(remaining)
    status11 = summarize_status(status_table(week11_games, rem11))

    # featured game: biggest swing in playoff odds (pf counts half)
    def frac(rows, t, idx, side_wins):
        vals = []
        for res, st in rows:
            if (res[idx] == 0) == side_wins:
                vals.append({"in": 1, "pf": 0.5, "out": 0}[st[t][0]])
        return sum(vals) / len(vals)

    swing = []
    for i, (a, b) in enumerate(remaining):
        s = 0
        for t, is_a in ((a, True), (b, False)):
            s += frac(rows12, t, i, is_a) - frac(rows12, t, i, not is_a)
        swing.append(s)
    feat = max(range(len(remaining)), key=lambda i: swing[i])
    return {"w": w, "l": l, "pf": pf, "pa": pa, "h2h": h2h, "order": order, "table": table,
            "rows12": rows12, "status12": status12, "status11": status11, "featured_index": feat,
            "swing": swing}


def lit_text(lit, remaining):
    i, r = lit
    a, b = remaining[i]
    win, lose = (a, b) if r == 0 else (b, a)
    return f"{TEAMS[win][0]} beat {TEAMS[lose][0]}"


def describe_set(target, universe, lits_idx, remaining):
    """Find at most two terms (each one or two game results) whose union is exactly target."""
    if not target:
        return None
    lits = [(i, r) for i in lits_idx for r in (0, 1)]
    terms = [(x,) for x in lits] + [(x, y) for x, y in itertools.combinations(lits, 2) if x[0] != y[0]]

    def cover(term):
        return frozenset(res for res in universe if all(res[i] == r for i, r in term))

    covers = [(t, cover(t)) for t in terms]
    tgt = frozenset(target)
    for t, c in covers:
        if c == tgt:
            return [t]
    for (t1, c1), (t2, c2) in itertools.combinations(covers, 2):
        if c1 | c2 == tgt and len(t1) + len(t2) <= 3:
            return [t1, t2]
    return False


def scenarios(d, a):
    """Plain-language clinch scenarios for week 13, one line per unsettled team and race."""
    remaining = d["remaining"]
    rows = a["rows12"]
    lines = []
    ok = True
    for kind, key in (("a playoff seat", 0), ("a first-round bye", 1)):
        for t in range(N):
            st = a["status12"][t]["playoff" if key == 0 else "bye"]
            if st != "alive":
                continue
            gi = next(i for i, p in enumerate(remaining) if t in p)
            t_is_a = remaining[gi][0] == t
            other = [i for i in range(len(remaining)) if i != gi]
            parts = []
            for t_wins in (True, False):
                sub = [(res, s) for res, s in rows if (res[gi] == 0) == (t_wins == t_is_a)]
                universe = [res for res, _ in sub]
                ins = [res for res, s in sub if s[t][key] == "in"]
                pfs = [res for res, s in sub if s[t][key] == "pf"]
                head = "With a win" if t_wins else "With a loss"
                if len(ins) == len(sub):
                    parts.append(f"{head}, {TEAMS[t][0]} clinches {kind}.")
                    continue
                if not ins and not pfs:
                    parts.append(f"{head}, {TEAMS[t][0]} is out." if key == 0 else
                                 f"{head}, {TEAMS[t][0]} cannot get a bye.")
                    continue
                bits = []
                if ins:
                    dn = describe_set(ins, universe, other, remaining)
                    if not dn:
                        ok = False
                        continue
                    bits.append("clinches " + kind + " if " + " or if ".join(
                        " and ".join(lit_text(x, remaining) for x in term) for term in dn))
                if pfs:
                    dn = describe_set(pfs, universe, other, remaining)
                    if not dn:
                        ok = False
                        continue
                    rivals = set()
                    for res, s in sub:
                        if s[t][key] == "pf":
                            rivals |= {u for u in range(N) if u != t and s[u][key] == "pf"}
                    bits.append("goes to points for against " + join_and(TEAMS[u][0] for u in sorted(rivals)) +
                                " if " + " or if ".join(" and ".join(lit_text(x, remaining) for x in term) for term in dn))
                tail = ""
                if len(ins) + len(pfs) < len(sub):
                    tail = " Otherwise it is out of that race."
                parts.append(f"{head}, {TEAMS[t][0]} " + ", and ".join(bits) + "." + tail)
            lines.append({"team": t, "race": kind, "text": " ".join(parts)})
    return lines, ok


def history_facts(d, a):
    hist = d["history"]
    allg = [g for s in hist for g in s["games"]] + d["games"]
    titles = {t: [s["year"] for s in hist if s["champion"] == t] for t in range(N)}
    scores = sorted(((g["sa"], g["a"], g["season"], g["week"]) for g in allg), reverse=True) + []
    scores = sorted([(g["sa"], g["a"], g["season"], g["week"]) for g in allg] +
                    [(g["sb"], g["b"], g["season"], g["week"]) for g in allg], key=lambda x: (-x[0], x[2], x[3]))
    alltime = {t: [0, 0] for t in range(N)}
    for g in allg:
        if g["type"] != "regular":
            continue
        win, lose = (g["a"], g["b"]) if g["sa"] > g["sb"] else (g["b"], g["a"])
        alltime[win][0] += 1
        alltime[lose][1] += 1
    no1 = sum(1 for s in hist if s["champion"] == s["seeds"][0])
    sixth = sum(1 for s in hist if s["champion"] == s["seeds"][5])
    return {"titles": titles, "scores": scores, "alltime": alltime, "no1_titles": no1,
            "sixth_titles": sixth, "all_games": allg}


def head_to_head(d, x, y):
    meet = []
    for s in d["history"]:
        for g in s["games"]:
            if {g["a"], g["b"]} == {x, y}:
                meet.append(g)
    for g in d["games"]:
        if {g["a"], g["b"]} == {x, y}:
            meet.append(g)
    return meet


def winner_of(g):
    return (g["a"], g["sa"], g["b"], g["sb"]) if g["sa"] > g["sb"] else (g["b"], g["sb"], g["a"], g["sa"])


def comeback(g):
    """Score of each side before Monday night, and Monday points."""
    out = {}
    for t in (g["a"], g["b"]):
        box = g["box"][str(t)]
        pre = sum(x["pts"] for x in box if x["slot"] and x["day"] != "Monday")
        mon = [x for x in box if x["slot"] and x["day"] == "Monday"]
        out[t] = (pre, mon)
    win, ws, lose, ls = winner_of(g)
    deficit = out[lose][0] - out[win][0]
    return {"winner": win, "loser": lose, "deficit": deficit, "pre": out}


def top_scorer(g, t):
    return max((x for x in g["box"][str(t)] if x["slot"]), key=lambda x: (x["pts"], x["name"]))


# ---------------------------------------------------------------- copy
def tn(t):
    return TEAMS[t][0]


def on(t):
    return TEAMS[t][1]


def team_owner(t):
    return f"{TEAMS[t][0]} ({TEAMS[t][1]})"


def game_story(d, a, g, featured_cb):
    win, ws, lose, ls = winner_of(g)
    m = ws - ls
    wp = top_scorer(g, win)
    lp = top_scorer(g, lose)
    s11, s12 = a["status11"], a["status12"]
    if featured_cb and g is featured_cb["game"]:
        first = (f"{team_owner(win)} came back from {featured_cb['deficit']} down on Monday night to beat "
                 f"{team_owner(lose)} {ws}-{ls}. The full story is at the top of this page.")
    elif m >= 40:
        first = (f"{team_owner(win)} beat {team_owner(lose)} {ws}-{ls}, and {wp['name']} ({wp['pos']}) "
                 f"scored {wp['pts']} of the {ws}.")
    elif m <= 6:
        first = (f"{team_owner(win)} held off {team_owner(lose)} {ws}-{ls}. {lp['name']} scored {lp['pts']} "
                 f"for {on(lose)} in the loss.")
    else:
        first = (f"{team_owner(win)} beat {team_owner(lose)} {ws}-{ls} behind {wp['pts']} points "
                 f"from {wp['name']} ({wp['pos']}).")
    second = ""
    if s12[win]["bye"] == "clinched" and s11[win]["bye"] != "clinched":
        second = f"The win clinches {on(win)} a first-round bye."
    elif s12[win]["playoff"] == "clinched" and s11[win]["playoff"] != "clinched":
        second = f"The win clinches {on(win)} a playoff seat."
    elif s12[lose]["playoff"] == "eliminated" and s11[lose]["playoff"] != "eliminated":
        second = f"The loss ends {on(lose)}'s playoff chances."
    else:
        st = next(r for r in a["table"] if r["team"] == win)["streak"]
        st_l = next(r for r in a["table"] if r["team"] == lose)["streak"]
        if int(st[1:]) >= 3:
            second = f"That is {word(int(st[1:]))} straight wins for {on(win)}."
        elif int(st_l[1:]) >= 3:
            second = f"{on(lose)} has now lost {word(int(st_l[1:]))} in a row."
    return (first + (" " + second if second else "")).strip()


# ---------------------------------------------------------------- html
NAV = [("", "The offer"), ("sample/", "League home"), ("sample/recap/", "Week 12 recap"),
       ("sample/preview/", "Week 13 preview"), ("sample/editor/", "The editor")]
NOTE_SAMPLE = "Sample league. Every name, team, player and number on these pages is made up."
NOTE_OFFER = "The sample league on this site is made up: every name, team, player and number."


def esc(s):
    return html.escape(str(s), quote=True)


def page(path, title, desc, line, body, note, jsonld=None, offer_link=True):
    depth = path.count("/")
    up = "../" * depth
    cur = path.rsplit("index.html", 1)[0]
    nav = "".join(
        f'<a href="{up}{href}"' + (' aria-current="page"' if href == cur else "") + f">{esc(label)}</a>"
        for href, label in NAV)
    ld = f'\n<script type="application/ld+json">{json.dumps(jsonld)}</script>' if jsonld else ""
    foot_offer = f'<a href="{up}">Get this for your league, $200</a>' if offer_link else ""
    out = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="noindex, nofollow">
<link rel="stylesheet" href="{up}league.css">{ld}
</head>
<body>
<header>
<div class="mast wrap"><a class="name" href="{up}">League Desk</a><p class="line">{line}</p></div>
<nav class="wrap" aria-label="League Desk pages">{nav}</nav>
<p class="note">{esc(note)}</p>
</header>
<main class="wrap">
{body}
</main>
<footer><div class="wrap">
<p>Data holder: Wyatt Sparks Limited.</p>
<p class="links">{foot_offer} <a href="{up}privacy/">Privacy notice</a></p>
</div></footer>
</body>
</html>
"""
    assert "\u2014" not in out and "\u2013" not in out, path
    target = SITE / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(out, encoding="utf-8")


def render(d, a):
    rem = d["remaining"]
    fi = a["featured_index"]
    fa, fb = rem[fi]
    order = a["order"]
    seat = {t: order.index(t) + 1 for t in range(N)}
    # put the higher seat first
    fa, fb = sorted((fa, fb), key=lambda t: seat[t])
    hf = history_facts(d, a)
    wk12 = [g for g in d["games"] if g["week"] == PLAYED_WEEKS]
    cbs = sorted((dict(comeback(g), game=g) for g in wk12), key=lambda c: -c["deficit"])
    cb = cbs[0]
    cg = cb["game"]
    cw, cws, cl, cls = winner_of(cg)
    mon_w = cb["pre"][cw][1]
    mon_l = cb["pre"][cl][1]
    mon_w_pts = sum(x["pts"] for x in mon_w)
    mon_l_pts = sum(x["pts"] for x in mon_l)
    sc, ok = scenarios(d, a)

    # week 12 awards
    sides = [(g["sa"], g["a"], g) for g in wk12] + [(g["sb"], g["b"], g) for g in wk12]
    hi = max(sides, key=lambda x: x[0])
    lo = min(sides, key=lambda x: x[0])
    close = min(wk12, key=lambda g: abs(g["sa"] - g["sb"]))
    blow = max(wk12, key=lambda g: abs(g["sa"] - g["sb"]))
    players = [(x["pts"], x["name"], x["pos"], t) for g in wk12 for t in (g["a"], g["b"])
               for x in g["box"][str(t)] if x["slot"]]
    best = max(players)
    bench = [(sum(x["pts"] for x in g["box"][str(t)] if not x["slot"]), t) for g in wk12 for t in (g["a"], g["b"])]
    bench_top = max(bench)

    # high score's place in league history
    allscores = hf["scores"]
    rank_hi = next(i for i, s in enumerate(allscores, 1) if s[0] == hi[0])
    record = allscores[0]
    cw_titles = [s_["year"] for s_ in d["history"] if s_["champion"] == cw]
    cw_finals = [s_ for s_ in d["history"] if s_["runner_up"] == cw]
    if cw_titles:
        hist_line = (f"{on(cw)} has won the league {word(len(cw_titles))} time{'s' if len(cw_titles) != 1 else ''}, "
                     f"most recently in {cw_titles[-1]}.")
    elif cw_finals:
        f0 = cw_finals[-1]
        hist_line = (f"{on(cw)} has never won the league. "
                     + (f"His one trip to the final was in {f0['year']}" if len(cw_finals) == 1 else
                        f"His last of {word(len(cw_finals))} trips to the final was in {f0['year']}")
                     + f", a {f0['final']['winner_score']}-{f0['final']['loser_score']} loss to {on(f0['champion'])}.")
    elif rank_hi == 1:
        hist_line = (f"{on(hi[1])}'s {hi[0]} is the highest score in the league's history, "
                     f"which goes back to {FIRST_SEASON}.")
    else:
        hist_line = (f"{on(hi[1])}'s {hi[0]} is the {ordinal(rank_hi)}-highest score in league history. "
                     f"The record is {record[0]}, by {on(record[1])} in Week {record[3]} of {record[2]}.")

    t13 = a["table"]
    row = {r["team"]: r for r in t13}
    status = a["status12"]
    clinched = [t for t in order if status[t]["playoff"] == "clinched"]
    alive = [t for t in order if status[t]["playoff"] == "alive"]
    out = [t for t in order if status[t]["playoff"] == "eliminated"]

    # ---------- comeback story
    def plist(ps):
        return join_and(f"{x['name']} ({x['pos']}, {x['pts']})" for x in sorted(ps, key=lambda x: -x["pts"]))

    cb_head = f"{tn(cw)} Win by {cws - cls} After Trailing by {cb['deficit']} Going Into Monday"
    cb_p1 = (f"After Sunday, {team_owner(cw)} trailed {team_owner(cl)} {cb['pre'][cw][0]}-{cb['pre'][cl][0]}. "
             f"{on(cw)} had {word(len(mon_w))} starter{'s' if len(mon_w) != 1 else ''} left for Monday night: "
             f"{plist(mon_w)}. Together they scored {mon_w_pts}.")
    if len(mon_l) == 1:
        x = mon_l[0]
        cb_p2 = (f"{on(cl)} had one Monday starter too, {x['name']} ({x['pos']}), who scored {x['pts']}. "
                 f"Final: {tn(cw)} {cws}, {tn(cl)} {cls}.")
    elif mon_l:
        cb_p2 = (f"{on(cl)} had {word(len(mon_l))} Monday starter{'s' if len(mon_l) != 1 else ''} too, "
                 f"{plist(mon_l)}, for {mon_l_pts}. Final: {tn(cw)} {cws}, {tn(cl)} {cls}.")
    else:
        cb_p2 = f"{on(cl)} had nobody left to play. Final: {tn(cw)} {cws}, {tn(cl)} {cls}."
    stake = ""
    if cw in (fa, fb):
        stake = (f" The win keeps {on(cw)} in the race for the last playoff seat, and Thursday's preview is "
                 f"about exactly that.")
    elif cl in (fa, fb):
        stake = f" The loss leaves {on(cl)} needing a win in Week 13 against {tn(fb if cl == fa else fa)}."
    cb_p2 += stake

    # ---------- shared bits
    def standings_table():
        rows = []
        for r in t13:
            t = r["team"]
            gb = "0" if r["gb"] == 0 else (f"{r['gb']:.1f}".rstrip("0").rstrip("."))
            rows.append(f'<tr><td>{r["seat"]}. {esc(tn(t))}<br><span class="byline">{esc(on(t))}</span></td>'
                        f'<td class="n">{r["w"]}-{r["l"]}</td><td class="n">{fmt(r["pf"])}</td>'
                        f'<td class="n">{fmt(r["pa"])}</td><td class="n">{r["streak"]}</td>'
                        f'<td class="n">{gb}</td></tr>')
        return ('<table><thead><tr><th>Team</th><th class="n">W-L</th><th class="n">PF</th>'
                '<th class="n">PA</th><th class="n">Strk</th><th class="n">GB</th></tr></thead><tbody>'
                + "".join(rows) + "</tbody></table>")

    tiebreak = ("Ties in the standings are broken by head-to-head record among the tied teams, "
                "then by points for.")

    # ================================================================ sample home
    champs = []
    for s in reversed(d["history"]):
        champs.append(f'<tr><td>{s["year"]}</td><td>{esc(on(s["champion"]))}, {esc(tn(s["champion"]))}</td>'
                      f'<td class="n">{s["final"]["winner_score"]}-{s["final"]["loser_score"]}</td>'
                      f'<td>{esc(on(s["runner_up"]))}</td></tr>')
    titles = hf["titles"]
    most = max(titles.values(), key=len)
    most_owners = [t for t in range(N) if len(titles[t]) == len(most)]
    never = [t for t in range(N) if not titles[t]]
    most_line = (join_and(f"{on(t)} ({', '.join(map(str, titles[t]))})" for t in most_owners) +
                 f" {'has' if len(most_owners) == 1 else 'have'} the most titles, {word(len(most))} "
                 f"{'each' if len(most_owners) > 1 else ''}").replace("  ", " ").strip() + "."
    never_line = (f"{join_and(on(t) for t in never)} {'has' if len(never) == 1 else 'have'} never won one."
                  if never else "Every owner has won at least one title.")

    def seat_line(t):
        st = status[t]
        if st["bye"] == "clinched":
            tag = "clinched a first-round bye"
        elif st["playoff"] == "clinched":
            tag = "clinched a playoff seat" + (", still alive for a bye" if st["bye"] == "alive" else "")
        else:
            tag = "holds the seat today, not clinched"
        return f"<li>{seat[t]}. {esc(team_owner(t))}, {row[t]['w']}-{row[t]['l']}: {tag}.</li>"

    picture = "".join(seat_line(t) for t in order[:SEATS])
    chasers = [t for t in alive if seat[t] > SEATS]
    chase_line = ("Still alive outside the top six: " + join_and(
        f"{team_owner(t)}, {row[t]['w']}-{row[t]['l']}" for t in chasers) + ".") if chasers else \
        "Nobody outside the top six is still alive."
    out_line = "Eliminated: " + join_and(tn(t) for t in out) + "."

    body = f"""<section>
<p class="inline">This is a made-up sample league, printed the way League Desk would print yours. <a href="../">Get this for your league, $200</a></p>
<h1>{esc(LEAGUE)}</h1>
<p class="for">Twelve owners, the same twelve since {FIRST_SEASON}. This is season {SEASON - FIRST_SEASON + 1}, and one week of the regular season is left.</p>
<h2>{esc(cb_head)}</h2>
<p>{esc(cb_p1)}</p>
<p class="inline"><a href="recap/">Read the Week 12 recap</a></p>
<h2>{esc(tn(fa))} and {esc(tn(fb))} Play for the Last Playoff Seat</h2>
<p>{esc(on(fa))} is {row[fa]['w']}-{row[fa]['l']} and holds seat {seat[fa]}. {esc(on(fb))} is {row[fb]['w']}-{row[fb]['l']} and sits {ordinal(seat[fb])}. They meet in Week 13.</p>
<p class="inline"><a href="preview/">Read the Week 13 preview</a></p>
</section>
<section>
<h2>Standings after Week 12</h2>
{standings_table()}
<p class="byline">PF is points for, PA points against, Strk the current streak, GB games behind first. {tiebreak}</p>
</section>
<section>
<h2>The playoff picture</h2>
<p>Six teams make the playoffs. Seeds 1 and 2 get a first-round bye. In Week 14, seed 3 plays seed 6 and seed 4 plays seed 5. The semifinals are Week 15 and the final is Week 16.</p>
<ul>{picture}</ul>
<p>{esc(chase_line)}</p>
<p>{esc(out_line)}</p>
<p class="inline"><a href="preview/">Every Week 13 scenario is in the preview</a></p>
</section>
<section>
<h2>Past champions</h2>
<table><thead><tr><th>Year</th><th>Champion</th><th class="n">Final</th><th>Runner-up</th></tr></thead><tbody>
{''.join(champs)}
</tbody></table>
<p>{esc(most_line)} {esc(never_line)} The highest score in league history is {record[0]}, by {esc(on(record[1]))} in Week {record[3]} of {record[2]}.</p>
</section>"""
    page("sample/index.html", f"{LEAGUE}: a League Desk sample league",
         "A made-up fantasy league printed by League Desk: standings, the playoff picture and past champions.",
         f"{esc(LEAGUE)} · Week 12 edition", body, NOTE_SAMPLE)

    # ================================================================ recap
    stories = []
    order12 = sorted(wk12, key=lambda g: (g is not cg, -max(g["sa"], g["sb"])))
    for g in order12:
        stories.append(f"<li>{esc(game_story(d, a, g, {'game': cg, 'deficit': cb['deficit']}))}</li>")
    awards = [
        f"High score: {team_owner(hi[1])}, {hi[0]}.",
        f"Low score: {team_owner(lo[1])}, {lo[0]}.",
        "Closest game: {} over {}, {}-{}.".format(*[tn(winner_of(close)[0]), tn(winner_of(close)[2]),
                                                      winner_of(close)[1], winner_of(close)[3]]),
        "Biggest margin: {} over {} by {}.".format(tn(winner_of(blow)[0]), tn(winner_of(blow)[2]),
                                                   winner_of(blow)[1] - winner_of(blow)[3]),
        f"Top player: {best[1]} ({best[2]}, {tn(best[3])}), {best[0]}.",
        f"Most points left on the bench: {team_owner(bench_top[1])}, {bench_top[0]}.",
    ]
    body = f"""<section>
<h1>{esc(cb_head)}</h1>
<p class="byline">By {esc(EDITOR)}, editor. Week 12 recap, written from the league's own data.</p>
<p>{esc(cb_p1)}</p>
<p>{esc(cb_p2)}</p>
<p>{esc(hist_line)}</p>
</section>
<section>
<h2>Every Week 12 game</h2>
<ul>{''.join(stories)}</ul>
</section>
<section>
<h2>Week 12 awards</h2>
<ul>{''.join(f'<li>{esc(x)}</li>' for x in awards)}</ul>
<p class="inline"><a href="../preview/">Next: the Week 13 preview</a></p>
</section>"""
    page("sample/recap/index.html", f"Week 12 recap: {cb_head}",
         "Week 12 in a made-up sample league: every game, the Monday comeback and the awards.",
         f"{esc(LEAGUE)} · Week 12 recap", body, NOTE_SAMPLE)

    # ================================================================ preview
    def team_games(t):
        return sorted([g for g in d["games"] if t in (g["a"], g["b"])], key=lambda g: g["week"])

    def res_str(g, t):
        mine, theirs = (g["sa"], g["sb"]) if g["a"] == t else (g["sb"], g["sa"])
        return f"{'W' if mine > theirs else 'L'} {mine}-{theirs}"

    def season_top(t):
        tot = {}
        for g in team_games(t):
            for x in g["box"][str(t)]:
                if x["slot"]:
                    tot[(x["name"], x["pos"])] = tot.get((x["name"], x["pos"]), 0) + x["pts"]
        (nm, pos), pts = max(tot.items(), key=lambda kv: (kv[1], kv[0]))
        return nm, pos, pts

    def scores_of(t):
        return [(g["sa"] if g["a"] == t else g["sb"]) for g in team_games(t)]

    meet = [g for g in d["games"] if {g["a"], g["b"]} == {fa, fb}]
    tape = []
    for label, fn in [
        ("Record", lambda t: f"{row[t]['w']}-{row[t]['l']}"),
        ("Seat today", lambda t: str(seat[t])),
        ("Points for", lambda t: fmt(row[t]["pf"])),
        ("Points against", lambda t: fmt(row[t]["pa"])),
        ("Average score", lambda t: f"{row[t]['pf'] / PLAYED_WEEKS:.1f}"),
        ("Best week", lambda t: str(max(scores_of(t)))),
        ("Worst week", lambda t: str(min(scores_of(t)))),
        ("Last three", lambda t: "-".join([str(row[t]["last3"].count("W")), str(row[t]["last3"].count("L"))])),
        ("Streak", lambda t: row[t]["streak"]),
        ("This season vs each other", lambda t: f"{sum(1 for g in meet if winner_of(g)[0] == t)}-{sum(1 for g in meet if winner_of(g)[0] != t)}"),
    ]:
        tape.append(f'<tr><td>{label}</td><td class="n">{esc(fn(fa))}</td><td class="n">{esc(fn(fb))}</td></tr>')
    ta, tb = season_top(fa), season_top(fb)
    tape.append(f'<tr><td>Top scorer</td><td class="r">{esc(ta[0])}, {ta[2]}</td><td class="r">{esc(tb[0])}, {tb[2]}</td></tr>')

    common_rows = []
    rec = {fa: [0, 0], fb: [0, 0]}
    for o in order:
        if o in (fa, fb):
            continue
        ga = [g for g in team_games(fa) if o in (g["a"], g["b"])]
        gb_ = [g for g in team_games(fb) if o in (g["a"], g["b"])]
        if not ga or not gb_:
            continue
        for t, gs in ((fa, ga), (fb, gb_)):
            for g in gs:
                rec[t][0 if winner_of(g)[0] == t else 1] += 1
        common_rows.append(f'<tr><td>{esc(tn(o))}</td><td>{"<br>".join(f"Wk {g["week"]}: {res_str(g, fa)}" for g in ga)}</td>'
                           f'<td>{"<br>".join(f"Wk {g["week"]}: {res_str(g, fb)}" for g in gb_)}</td></tr>')
    n_common = len(common_rows)

    h2h_all = head_to_head(d, fa, fb)
    h2h_w = {fa: 0, fb: 0}
    for g in h2h_all:
        h2h_w[winner_of(g)[0]] += 1
    po_meet = [g for g in h2h_all if g["type"] != "regular"]
    h2h_rows = "".join(
        f'<tr><td>{g["season"]}</td><td>{"Week " + str(g["week"]) + (" (final)" if g["type"] == "final" else " (playoffs)" if g["type"] == "playoff" else "")}</td>'
        f'<td>{esc(on(winner_of(g)[0]))}</td><td class="n">{winner_of(g)[1]}-{winner_of(g)[3]}</td></tr>'
        for g in reversed(h2h_all))
    lead_t = fa if h2h_w[fa] >= h2h_w[fb] else fb
    trail_t = fb if lead_t == fa else fa
    if h2h_w[fa] == h2h_w[fb]:
        h2h_sent = f"All time, {on(fa)} and {on(fb)} are {h2h_w[fa]}-{h2h_w[fb]} against each other."
    else:
        h2h_sent = f"All time, {on(lead_t)} leads {on(trail_t)} {h2h_w[lead_t]}-{h2h_w[trail_t]}."
    if po_meet:
        h2h_sent += f" That includes {word(len(po_meet))} playoff game{'s' if len(po_meet) != 1 else ''}."
    else:
        h2h_sent += f" All {word(len(h2h_all))} meetings were in the regular season; they have never met in the playoffs."
    last = meet[-1]
    lw, lws, ll, lls = winner_of(last)
    lwp = top_scorer(last, lw)

    # the story: what is at stake
    fsc = {x["team"]: x for x in sc if x["race"] == "a playoff seat"}
    others_alive = [t for t in alive if t not in (fa, fb)]
    story1 = (f"{team_owner(fa)} is {row[fa]['w']}-{row[fa]['l']} and holds seat {seat[fa]}. "
              f"{team_owner(fb)} is {row[fb]['w']}-{row[fb]['l']} and sits {ordinal(seat[fb])}. "
              f"{word(len(clinched)).capitalize()} teams have already clinched, so this game is for the last seat.")
    simple = all(fsc[t]["text"] == f"With a win, {tn(t)} clinches a playoff seat. With a loss, {tn(t)} is out."
                 for t in (fa, fb))
    if simple and not others_alive:
        story2 = ("Nothing else on the Week 13 slate changes who gets the last seat. Whoever wins this game "
                  "is in the playoffs, and whoever loses is done for the season.")
    else:
        story2 = " ".join(fsc[t]["text"] for t in [fa, fb] + others_alive if t in fsc)
    story3 = (f"They met in Week {last['week']}, and {on(lw)} won {lws}-{lls}. "
              f"{lwp['name']} ({lwp['pos']}) scored {lwp['pts']} for {tn(lw)} that day.")

    slate = []
    for i, (x, y) in enumerate(rem):
        if i == fi:
            continue
        x, y = sorted((x, y), key=lambda t: seat[t])
        notes = []
        for t in (x, y):
            own = [s["text"] for s in sc if s["team"] == t]
            if own:
                notes += own
            elif status[t]["bye"] == "clinched":
                notes.append(f"{tn(t)} has clinched a first-round bye.")
            elif status[t]["playoff"] == "clinched":
                notes.append(f"{tn(t)} has clinched a playoff seat.")
            else:
                notes.append(f"{tn(t)} is out of the playoff race.")
        generic = [n for n in notes if n.endswith(("is out of the playoff race.", "has clinched a playoff seat.", "has clinched a first-round bye."))]
        if len(notes) == 2 and len(generic) == 2 and notes[0].split(" is ")[-1].split(" has ")[-1] == notes[1].split(" is ")[-1].split(" has ")[-1]:
            tail = notes[0][len(tn(x)) + 1:]
            notes = ["Both teams " + tail.replace("is out", "are out").replace("has clinched a playoff seat", "have clinched playoff seats").replace("has clinched a first-round bye", "have clinched first-round byes")]
        slate.append(f"<li><strong>{esc(tn(x))}</strong> ({row[x]['w']}-{row[x]['l']}, seat {seat[x]}) vs "
                     f"<strong>{esc(tn(y))}</strong> ({row[y]['w']}-{row[y]['l']}, seat {seat[y]}). "
                     f"{esc(' '.join(notes))}</li>")
    scen_lines = "".join(f"<li>{esc(s['text'])}</li>" for s in sc)
    vs = (f'<div class="vs"><div class="team"><p class="big">{row[fa]["w"]}-{row[fa]["l"]}</p><p>{esc(tn(fa))}</p>'
          f'<p class="byline">{esc(on(fa))}, seat {seat[fa]}</p></div><p class="big">vs</p>'
          f'<div class="team"><p class="big">{row[fb]["w"]}-{row[fb]["l"]}</p><p>{esc(tn(fb))}</p>'
          f'<p class="byline">{esc(on(fb))}, seat {seat[fb]}</p></div></div>')
    pv_head = f"{tn(fa)} and {tn(fb)} Play for the Last Playoff Seat"
    body = f"""<section>
<h1>{esc(pv_head)}</h1>
<p class="byline">By {esc(EDITOR)}, editor. Week 13 preview, written from the league's own data.</p>
{vs}
<p>{esc(story1)}</p>
<p>{esc(story2)}</p>
<p>{esc(story3)}</p>
</section>
<section>
<h2>Tale of the tape</h2>
<table><thead><tr><th></th><th class="n">{esc(tn(fa))}</th><th class="n">{esc(tn(fb))}</th></tr></thead><tbody>
{''.join(tape)}
</tbody></table>
</section>
<section>
<h2>Common opponents</h2>
<p>Both teams have played all {word(n_common)} other teams in the league. Against them, {esc(on(fa))} went {rec[fa][0]}-{rec[fa][1]} and {esc(on(fb))} went {rec[fb][0]}-{rec[fb][1]}. Opponents are listed in standings order.</p>
<table><thead><tr><th>Opponent</th><th>{esc(tn(fa))}</th><th>{esc(tn(fb))}</th></tr></thead><tbody>
{''.join(common_rows)}
</tbody></table>
</section>
<section>
<h2>All-time head to head</h2>
<p>{esc(h2h_sent)}</p>
<table><thead><tr><th>Season</th><th>Game</th><th>Winner</th><th class="n">Score</th></tr></thead><tbody>
{h2h_rows}
</tbody></table>
</section>
<section>
<h2>Clinch scenarios for Week 13</h2>
<p>{tiebreak} Week 13 scores are not known yet, so a tie that comes down to points for stays open until Monday night.</p>
<ul>{scen_lines}</ul>
</section>
<section>
<h2>The rest of the Week 13 slate</h2>
<ul>{''.join(slate)}</ul>
<p class="inline"><a href="../">See the full standings</a></p>
</section>"""
    page("sample/preview/index.html", f"Week 13 preview: {pv_head}",
         "The Week 13 game for the last playoff seat in a made-up sample league: tale of the tape, common opponents, head to head and clinch scenarios.",
         f"{esc(LEAGUE)} · Week 13 preview", body, NOTE_SAMPLE)

    # ================================================================ editor
    no1 = hf["no1_titles"]
    past = len(d["history"])
    body = f"""<section>
<h1>{esc(EDITOR)} edits the Harbor Twelve paper</h1>
<p class="for">{esc(EDITOR)} is a made-up editor for a made-up league. Each league that signs up would get its own editor, with a name and a voice picked to fit that league.</p>
<p>I write the recap after each playoff week and the preview before each round. I read the league's data the way a beat writer reads a box score: who won, who was close, which lineup choice cost a game, and what the league's own history says about it.</p>
</section>
<section>
<h2>How I work</h2>
<ul>
<li>Every score, record and player total comes from the league's own data. In this sample, all four pages are printed from one season file, so the standings, the scores and the records agree everywhere.</li>
<li>I write about lineups, scores, trades, waiver claims and team names.</li>
<li>Nothing about anyone's health, family, job or money.</li>
<li>No quotes. I write about what the teams did on the field.</li>
<li>I don't pick winners. The preview lays out what each team needs, and the recap says what happened.</li>
</ul>
</section>
<section>
<h2>From the league's record</h2>
<p>In {word(past)} seasons, the No. 1 seed has won the Harbor Twelve title {word(no1)} time{'s' if no1 != 1 else ''}. {esc(most_line)}</p>
<p class="inline"><a href="../">See every past champion</a></p>
</section>"""
    page("sample/editor/index.html", f"The editor: {EDITOR}",
         "How the made-up editor of the League Desk sample league works.",
         f"{esc(LEAGUE)} · The editor", body, NOTE_SAMPLE)

    # ================================================================ offer
    body = f"""<section>
<h1>A newspaper for your fantasy league's playoffs</h1>
<p class="for">For commissioners. League Desk writes up your league's playoff run from your league's own data on Sleeper or ESPN.</p>
<p class="price">$200 for the whole playoff run</p>
<p class="ask">Want it for your league? Comment or message "in" on the post that sent you here.</p>
<p>We'll confirm by December 9 whether League Desk runs this year. Nothing is charged before then.</p>
</section>
<section>
<h2>Why pay when your app already recaps for free?</h2>
<p>League Desk writes from your league's whole record as well as this week's scores: past champions, all-time records and every head-to-head, as far back as your platform keeps your league. Here is part of the Week 12 recap from our made-up sample league.</p>
<blockquote><p>{esc(cb_p1)}</p><p>{esc(cb_p2)}</p><p>{esc(hist_line)}</p></blockquote>
<p class="inline"><a href="sample/recap/">Read the full Week 12 recap</a></p>
</section>
<section>
<h2>What your league gets</h2>
<ul>
<li>A recap of every playoff game, by 9 a.m. on the Tuesday after each playoff week.</li>
<li>A preview of the biggest game of each round, by 9 a.m. on the Thursday before it.</li>
<li>A championship feature, the Tuesday after the final.</li>
<li>League history in every piece, from your league's own data.</li>
<li>An editor of your own, with a name and a voice that fit your league.</li>
<li>Nothing about anyone's health, family, job or money, and no quotes.</li>
</ul>
</section>
<section>
<h2>How it works</h2>
<ol>
<li>Tell us you're in: comment or message "in" on the post that sent you here.</li>
<li>If League Desk runs this year, we ask for your league ID. For a private ESPN league, we also ask for read access.</li>
<li>Pages start before your playoffs do. Each one is a link you can share with your league.</li>
</ol>
</section>
<section>
<h2>See the sample league</h2>
<p>{esc(LEAGUE)} is a made-up league with a full season behind it.</p>
<ul class="inline">
<li><a href="sample/">League home: standings, playoff picture, past champions</a></li>
<li><a href="sample/recap/">Week 12 recap</a></li>
<li><a href="sample/preview/">Week 13 preview</a></li>
<li><a href="sample/editor/">The editor</a></li>
</ul>
</section>"""
    jsonld = {"@context": "https://schema.org", "@type": "Service", "name": "League Desk playoff run",
              "serviceType": "Fantasy league playoff recaps and previews",
              "offers": {"@type": "Offer", "price": "200", "priceCurrency": "USD"}}
    page("index.html", "League Desk: a newspaper for your league's playoffs",
         "League Desk writes up your fantasy league's playoff run from your league's own data. $200 for the whole playoff run.",
         "Playoff edition", body, NOTE_OFFER, jsonld=jsonld, offer_link=False)

    # ================================================================ privacy
    body = """<section>
<h1>Privacy notice</h1>
<p>Wyatt Sparks Limited is the data holder for the League Desk test.</p>
<p>These pages have no forms, no cookies and no tracking. Our host, GitHub Pages, keeps standard visitor logs, as it does for every site it serves.</p>
<p>If you tell us you're in, we keep your name, how you reached us, your reply and, if we ask for it, your league ID, only to confirm whether your league is in this year's run. We do not sell or share it, and we delete it within 30 days after the test ends.</p>
<p>To ask what we hold, or to have it deleted sooner, tell the person who sent you the link, or reply to their message.</p>
<p class="inline"><a href="../">Back to the League Desk offer</a></p>
</section>"""
    page("privacy/index.html", "League Desk privacy notice",
         "What the League Desk test keeps and for how long.",
         "Privacy notice", body, NOTE_OFFER, offer_link=False)
    return {"featured": [fa, fb], "comeback": cb, "scenarios": sc, "scenarios_ok": ok,
            "history_line": hist_line}


# ---------------------------------------------------------------- main
def checks(d, a):
    w, l = a["w"], a["l"]
    assert sum(w) == sum(l) == N // 2 * PLAYED_WEEKS, (sum(w), sum(l))
    assert sum(a["pf"]) == sum(a["pa"])
    for g in d["games"]:
        for t, s in ((g["a"], g["sa"]), (g["b"], g["sb"])):
            assert s == sum(x["pts"] for x in g["box"][str(t)] if x["slot"])
        assert g["sa"] != g["sb"]
    for wk, pairs in enumerate(d["schedule"], 1):
        assert sorted(x for p in pairs for x in p) == list(range(N)), wk
    for s in d["history"]:
        assert sum(v[0] for v in s["record"].values()) == sum(v[1] for v in s["record"].values()) == 78


def main():
    d = build(SEED)
    a = analyse(d)
    checks(d, a)
    info = render(d, a)
    hf = history_facts(d, a)
    data = {
        "note": "Made up. Every name, team, player and number in this file is invented for the League Desk sample.",
        "seed": SEED, "league": LEAGUE, "season": SEASON, "editor": EDITOR,
        "tiebreak": "head-to-head record among the tied teams, then points for",
        "teams": [{"id": i, "name": t, "owner": o} for i, (t, o) in enumerate(TEAMS)],
        "rosters": [[{k: p[k] for k in ("name", "pos", "slot")} for p in r] for r in d["rosters"]],
        "schedule": [{"week": i + 1, "games": [list(p) for p in wk]} for i, wk in enumerate(d["schedule"])],
        "games": d["games"],
        "standings_after_week_12": [dict(r, team_name=TEAMS[r["team"]][0]) for r in a["table"]],
        "status_after_week_12": {TEAMS[t][0]: a["status12"][t] for t in range(N)},
        "week13_featured": [TEAMS[t][0] for t in info["featured"]],
        "week13_scenarios": [dict(s, team=TEAMS[s["team"]][0]) for s in info["scenarios"]],
        "history": [{"year": s["year"], "champion": TEAMS[s["champion"]][1], "runner_up": TEAMS[s["runner_up"]][1],
                     "final": s["final"], "seeds": [TEAMS[t][1] for t in s["seeds"]],
                     "records": {TEAMS[t][1]: v for t, v in s["record"].items()}, "games": s["games"]}
                    for s in d["history"]],
        "all_time_regular_season": {TEAMS[t][1]: v for t, v in hf["alltime"].items()},
    }
    (HERE / "season.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    print("seed", SEED, "featured", [TEAMS[t][0] for t in info["featured"]],
          "comeback", info["comeback"]["deficit"], "scenarios_ok", info["scenarios_ok"])


if __name__ == "__main__":
    main()
