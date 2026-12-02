#!/usr/bin/env python3
"""Build the made-up Harbor Twelve season and render every League Desk page from it.

Everything here is invented: league, teams, owners, players, transactions and scores.
One seeded run writes season.json and every HTML page, so no number on any
page can disagree with another. The run also checks itself (self_test) before it
writes anything: 72-72 records, the tiebreak rules on made-up cases, and the
tiebreak order of every tied group in the real standings.

Run from anywhere:  python3 league-media/sample/_data/season.py
Python 3 standard library only.
"""
import html
import itertools
import json
import random
import re
from collections import defaultdict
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
TRADE_WEEK = 6
WAIVER_WEEK = 7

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

# Invented player names: ordinary first names and surnames, paired at random.
# Every player in the league gets a first name and a surname no other player has,
# so no team and no page repeats either one. Surnames of well-known football
# players were left out of the list.
FIRST = """Adam Alex Andre Andy Ben Blake Brad Brandon Brent Brett Brian Bryce Caleb Cam Carl Carlos
Casey Chad Charlie Chris Clay Cody Cole Connor Corey Craig Curtis Dale Damon Dan Danny Darius Darren
Derek Devin Dillon Doug Drew Dustin Dylan Eddie Eli Eric Ethan Evan Frank Gabe Garrett Gavin Glenn
Grant Greg Hank Hector Ian Isaac Jack Jake Jamal James Jared Jason Jay Jeff Jeremy Jesse Joel Jordan
Jorge Josh Juan Julian Justin Kai Keith Ken Kevin Kyle Lance Leo Levi Logan Lucas Malik Marco Mark
Martin Matt Max Micah Miles Mitch Neil Nick Noah Omar Owen Pat Paul Phil Quinn Rashad Ray Reggie Rick
Rob Rory Ross Ryan Sam Scott Sean Seth Shane Shawn Simon Spencer Steve Ted Terrell Tim Toby Todd Tom
Tony Travis Trent Trey Troy Ty Tyler Victor Vince Walt Warren Will Xavier Zach Zane Abe Archie Barry
Benny Bobby Bruce Calvin Cedric Clint Colin Dean Dennis Desmond Dominic Don Duane Earl Edgar Elijah
Emmett Felix Floyd Fred Gene Gordon Hugh Ivan Jerome Joey Kurt Larry Lewis Lloyd Lonnie Luke Manny
Marvin Mason Maurice Mel Mike Norm Oscar Pablo Perry Ralph Randy Rex Roger Ron Roy Rudy Ruben Sal Stan
Stuart Terry Theo Vern Wayne""".split()
LAST = """Abbott Ackerman Aldridge Ames Arnett Ashby Atwood Babcock Bain Barlow Becker Bellamy Benton
Bishop Blackwell Blaine Bolton Bowen Boyle Brennan Buckley Burgess Burnett Cahill Carver Cash Childs
Corbett Cormier Crane Crowley Cullen Darby Delaney Dennison Draper Duffy Dunbar Durham Easton Eckert
Ellison Emery Ennis Esposito Farley Farrow Fenton Finch Fleming Fowler Gaines Garland Garrity Gentry
Goodwin Gorman Greer Griffith Hadley Hale Halsey Hammond Hanley Harlan Hatcher Hawley Healy Hendricks
Holloway Horton Hoyt Hudson Hurley Jarvis Jensen Judd Keane Keller Kendrick Kerr Kirby Knapp Lambert
Larkin Lawler Leary Lennon Lowell Lyons Mahoney Malloy Marsh McCann McGrath Mercer Merritt Monroe
Morrow Mullins Nash Nolan Norris Oakley Odom Pace Parrish Pearce Pender Pruitt Quinlan Radley Rand
Rawlings Reilly Ritter Rourke Rowe Rudd Salter Sawyer Sexton Shea Shelton Sherwood Sloan Stanton
Talley Thorne Tierney Toomey Truitt Tully Upton Vance Weaver Whalen Whitaker Wilder Wolfe Woodard Wray
Yates York Ziegler Albright Archer Bancroft Barrow Beckett Birch Blevins Bracken Bramley Brewster
Briggs Burrell Cagle Carlisle Carmody Chalmers Colfax Connolly Cowan Daley Danforth Dillard Donnelly
Dowd Driscoll Dutton Eames Eldridge Fairbanks Farrell Fitch Flanagan Fogarty Foley Gallagher Garber
Gilroy Gough Granger Hagen Halloran Hartley Hastings Heath Hollis Hopper Huber Hyland Kearney Kimball
Kinsella Linden Lockhart Lundy Mallory Meade Molloy Mooney Nagle Ness Nugent Ogden Packard Pelham
Penner Prentice Quarles Raines Rigby Rollins Sadler Schuler Seward Shipley Skinner Slocum Sumner
Tanner Teague Thayer Tolbert Trask Tuttle Vail Varner Voss Wakefield Wendt Whitley Wickham Witt
Yeager""".split()

ROSTER_SHAPE = [  # (position, starter slot or None for bench)
    ("QB", "QB"), ("RB", "RB"), ("RB", "RB"), ("WR", "WR"), ("WR", "WR"), ("WR", "WR"),
    ("TE", "TE"), ("RB", "FLEX"), ("K", "K"),
    ("QB", None), ("RB", None), ("WR", None), ("WR", None), ("TE", None),
]
POS_MEAN = {"QB": 21, "RB": 14, "WR": 13, "TE": 9, "K": 9}
POS_SD = {"QB": 7, "RB": 7, "WR": 7, "TE": 5, "K": 4}
POS_WORD = {"QB": "quarterback", "RB": "running back", "WR": "receiver", "TE": "tight end", "K": "kicker"}
FLEX_OK = {"RB", "WR", "TE"}
DAYS = ["Thursday", "Sunday", "Monday"]
NB = "\u2011"  # non-breaking hyphen, used inside scores and records


# ---------------------------------------------------------------- helpers
def round_robin(order):
    arr = list(order)
    rounds = []
    for _ in range(len(arr) - 1):
        rounds.append([(arr[i], arr[len(arr) - 1 - i]) for i in range(len(arr) // 2)])
        arr = [arr[0], arr[-1]] + arr[1:-1]
    return rounds


def tally(games, n=N):
    """games: list of dicts with a, b, sa, sb. Returns wins, losses, pf, pa, h2h."""
    w = [0] * n
    l = [0] * n
    pf = [0] * n
    pa = [0] * n
    h2h = [[0] * n for _ in range(n)]
    for g in games:
        a, b, sa, sb = g["a"], g["b"], g["sa"], g["sb"]
        pf[a] += sa; pa[a] += sb; pf[b] += sb; pa[b] += sa
        win, lose = (a, b) if sa > sb else (b, a)
        w[win] += 1; l[lose] += 1; h2h[win][lose] += 1
    return w, l, pf, pa, h2h


def h2h_among(group, h2h):
    return {t: (sum(h2h[t][o] for o in group if o != t), sum(h2h[o][t] for o in group if o != t))
            for t in group}


def order_group(group, h2h, pf, pf_known, notes=None):
    """Every possible order of a group tied on wins.

    Rule: head-to-head winning percentage in games among all the tied teams; teams
    still level go through the same rule again among just themselves; if head to
    head cannot split them (a circular 1-1, or they never met), points for decides.
    When pf_known is False (games still to play) a points-for tie stays open, so
    every order is possible. notes, when given, collects each step for the
    tiebreak line under the standings."""
    if len(group) == 1:
        return [list(group)]
    rec = h2h_among(group, h2h)

    def pct(t):
        won, lost = rec[t]
        return won / (won + lost) if won + lost else 0.5

    p = {t: pct(t) for t in group}
    levels = sorted(set(p.values()), reverse=True)
    if len(levels) > 1:
        if notes is not None:
            notes.append(("h2h", list(group), rec))
        out = [[]]
        for lv in levels:
            sub = [t for t in group if p[t] == lv]
            out = [r + s for r in out for s in order_group(sub, h2h, pf, pf_known, notes)]
        return out
    if pf_known:
        if notes is not None:
            notes.append(("pf", list(group), rec))
        return [sorted(group, key=lambda t: (-pf[t], t))]
    return [list(x) for x in itertools.permutations(group)]


def standings_orders(w, h2h, pf, pf_known=True, notes=None, n=N):
    out = [[]]
    for wins in sorted(set(w), reverse=True):
        group = [t for t in range(n) if w[t] == wins]
        out = [r + s for r in out for s in order_group(group, h2h, pf, pf_known, notes)]
    return out


def status_table(played, remaining):
    """Enumerate every result of the remaining games.
    Returns list of (results tuple, {team: (playoff_state, bye_state)}, orders) where a
    state is 'in', 'out' or 'pf' (points for decides)."""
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
        rows.append((res, st, orders))
    return rows


def summarize_status(rows):
    s = {}
    for t in range(N):
        po = {st[t][0] for _, st, _ in rows}
        by = {st[t][1] for _, st, _ in rows}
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
ORD_WORDS = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth", 7: "seventh"}


def word(n):
    return WORDS.get(n, str(n))


def join_and(items, conj="and"):
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    if len(items) == 2:
        return f"{items[0]} {conj} {items[1]}"
    return ", ".join(items[:-1]) + f" {conj} {items[-1]}"


def plural(n, one, many=None):
    return one if n == 1 else (many or one + "s")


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


def play_week(rng, rosters, pairs, wk, kind="regular"):
    """One week of games with full box scores. Each starter's points count; bench points do not."""
    games = []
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
                      "type": kind, "box": {str(a): box[a], str(b): box[b]}})
    return games


def build(seed=SEED):
    rng = random.Random(seed)
    history = [simulate_past_season(rng, y) for y in range(FIRST_SEASON, SEASON)]

    strength = [rng.uniform(0.9, 1.12) for _ in range(N)]
    # The first build drew names from a 900-name pool here. The draw is kept so the
    # seeded scores stay the same; the names now come from their own generator.
    rng.sample(range(900), N * len(ROSTER_SHAPE))
    nrng = random.Random(seed + 1)
    firsts = nrng.sample(FIRST, N * len(ROSTER_SHAPE) + 1)
    lasts = nrng.sample(LAST, N * len(ROSTER_SHAPE) + 1)
    names = [f"{f} {l}" for f, l in zip(firsts, lasts)]
    rosters = []
    k = 0
    for t in range(N):
        team = []
        for pos, slot in ROSTER_SHAPE:
            mean = POS_MEAN[pos] * strength[t] * rng.uniform(0.8, 1.2) * (0.8 if slot is None else 1)
            team.append({"name": names[k], "pos": pos, "slot": slot, "mean": round(mean, 1)})
            k += 1
        rosters.append(team)
    spare_name = names[k]  # the player a waiver claim sends back to the pool

    rounds = round_robin(rng.sample(range(N), N))
    extra = rng.sample(range(len(rounds)), 2)
    schedule = rounds + [rounds[extra[0]], rounds[extra[1]]]

    games = []
    for wk, pairs in enumerate(schedule, 1):
        if wk > PLAYED_WEEKS:
            break
        games += play_week(rng, rosters, pairs, wk)
    remaining = [tuple(p) for p in schedule[REG_WEEKS - 1]]
    return {"seed": seed, "history": history, "rosters": rosters, "schedule": schedule,
            "games": games, "remaining": remaining, "spare_name": spare_name, "transactions": []}


# ---------------------------------------------------------------- transactions
def rename_before(d, team, slot_index, week, old_name):
    """Before `week`, the roster spot at slot_index on `team` was held by old_name."""
    for g in d["games"]:
        if g["week"] < week and str(team) in g["box"]:
            g["box"][str(team)][slot_index]["name"] = old_name


def add_trade(d, fa, fb):
    """A Week 6 trade of starting receivers between the two Week 13 rivals.
    Picks the pair where the receiver the Week 11 winner got scored most in that game."""
    meet = next(g for g in d["games"] if {g["a"], g["b"]} == {fa, fb} and g["week"] > TRADE_WEEK)
    win = winner_of(meet)[0]
    lose = fb if win == fa else fa
    wr = [i for i, (pos, slot) in enumerate(ROSTER_SHAPE) if pos == "WR" and slot == "WR"]
    best = max(((i, j) for i in wr for j in wr),
               key=lambda ij: (meet["box"][str(win)][ij[0]]["pts"], -ij[1]))
    i_win, i_lose = best
    got_by_win = d["rosters"][win][i_win]["name"]    # came from `lose` in the trade
    got_by_lose = d["rosters"][lose][i_lose]["name"]  # came from `win`
    rename_before(d, win, i_win, TRADE_WEEK, got_by_lose)
    rename_before(d, lose, i_lose, TRADE_WEEK, got_by_win)
    d["transactions"].append({"type": "trade", "week": TRADE_WEEK, "teams": [lose, win],
                              "players": {str(win): got_by_win, str(lose): got_by_lose},
                              "slots": {str(win): i_win, str(lose): i_lose}})


def add_waiver(d, team, slot_index):
    claimed = d["rosters"][team][slot_index]["name"]
    dropped = d["spare_name"]
    rename_before(d, team, slot_index, WAIVER_WEEK, dropped)
    d["transactions"].append({"type": "waiver", "week": WAIVER_WEEK, "team": team,
                              "claimed": claimed, "dropped": dropped, "slot": slot_index})


# ---------------------------------------------------------------- analysis
def winner_of(g):
    return (g["a"], g["sa"], g["b"], g["sb"]) if g["sa"] > g["sb"] else (g["b"], g["sb"], g["a"], g["sa"])


def analyse(d):
    games = d["games"]
    remaining = d["remaining"]
    w, l, pf, pa, h2h = tally(games)
    notes = []
    order = standings_orders(w, h2h, pf, notes=notes)[0]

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
        for res, st, _ in rows:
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
            "swing": swing, "tiebreak_notes": notes}


def tiebreak_lines(games, w, l, pf, notes):
    """One sentence per tied group, naming the results that decide it."""
    def meetings(group):
        gs = [g for g in games if g["a"] in group and g["b"] in group]
        return sorted(gs, key=lambda g: g["week"])

    def rec_s(r):
        return f"{r[0]}{NB}{r[1]}"

    out = []
    seen_groups = []
    by_top = defaultdict(list)
    for kind, group, rec in notes:
        by_top[w[group[0]]].append((kind, group, rec))
    for wins in sorted(by_top, reverse=True):
        steps = by_top[wins]
        top_group = max((g for _, g, _ in steps), key=len)
        if tuple(sorted(top_group)) in seen_groups:
            continue
        seen_groups.append(tuple(sorted(top_group)))
        n = len(top_group)
        parts = []
        for kind, group, rec in steps:
            gs = meetings(group)
            results = join_and(f"{TEAMS[winner_of(g)[0]][1]} beat {TEAMS[winner_of(g)[2]][1]} in Week {g['week']}"
                               for g in gs)
            if kind == "h2h":
                ranked = sorted(group, key=lambda t: (-(rec[t][0] / max(1, sum(rec[t]))), t))
                if len(group) == 2:
                    a, b = ranked
                    parts.append(f"{TEAMS[a][1]} is ahead of {TEAMS[b][1]} on head to head, "
                                 f"{rec_s(rec[a])} ({results})")
                else:
                    who = "the " + word(len(group)) if len(group) > 2 else "them"
                    parts.append(f"in games among {who}, " + join_and(
                        f"{TEAMS[t][1]} went {rec_s(rec[t])}" for t in ranked) + f" ({results})")
            else:
                ranked = sorted(group, key=lambda t: -pf[t])
                if gs:
                    why = (f"{join_and(TEAMS[t][1] for t in group)} split their games ({results})"
                           if len(group) == 2 else
                           f"{join_and(TEAMS[t][1] for t in group)} each went {rec_s(rec[group[0]])} "
                           f"against the others ({results})")
                else:
                    why = f"{join_and(TEAMS[t][1] for t in group)} have not played each other"
                parts.append(why + ", so points for decides: " + join_and(
                    f"{TEAMS[t][1]} {fmt(pf[t])}" for t in ranked))
        lead = f"At {wins}{NB}{l[top_group[0]]}"
        s = lead + ", " + "; then ".join(parts) + "."
        out.append(s)
    return out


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
                sub = [(res, s) for res, s, _ in rows if (res[gi] == 0) == (t_wins == t_is_a)]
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


FIRST_ROUND = {3: 6, 6: 3, 4: 5, 5: 4}


def winner_paths(d, a, fi):
    """Where the Week 13 featured winner lands: seed and first-round opponent, grouped
    by the other Week 13 results that change it."""
    rem = d["remaining"]
    other = [i for i in range(len(rem)) if i != fi]
    outs = {}
    for res, st, orders in a["rows12"]:
        x, y = rem[fi]
        win = x if res[fi] == 0 else y
        s = set()
        for o in orders:
            seed = o.index(win) + 1
            opp = o[FIRST_ROUND[seed] - 1] if seed in FIRST_ROUND else None
            s.add((seed, opp))
        outs[res] = (win, frozenset(s))
    relevant = []
    for i in other:
        for res in outs:
            flip = list(res)
            flip[i] = 1 - flip[i]
            if outs[tuple(flip)][1] != outs[res][1]:
                relevant.append(i)
                break
    paths = defaultdict(set)
    for res, (win, s) in outs.items():
        key = (win, tuple((i, res[i]) for i in relevant))
        paths[key] |= s
    return relevant, paths


# ---------------------------------------------------------------- history and box helpers
def history_facts(d):
    hist = d["history"]
    allg = [g for s in hist for g in s["games"]] + d["games"]
    titles = {t: [s["year"] for s in hist if s["champion"] == t] for t in range(N)}
    scores = sorted([(g["sa"], g["a"], g["season"], g["week"], g["b"], g["sb"]) for g in allg] +
                    [(g["sb"], g["b"], g["season"], g["week"], g["a"], g["sa"]) for g in allg],
                    key=lambda x: (-x[0], x[2], x[3]))
    alltime = {t: [0, 0] for t in range(N)}
    for g in allg:
        if g["type"] != "regular":
            continue
        win, lose = (g["a"], g["b"]) if g["sa"] > g["sb"] else (g["b"], g["a"])
        alltime[win][0] += 1
        alltime[lose][1] += 1
    champ_seed = {s["year"]: s["seeds"].index(s["champion"]) + 1 for s in hist}
    no1 = sum(1 for s in hist if champ_seed[s["year"]] == 1)
    return {"titles": titles, "scores": scores, "alltime": alltime, "no1_titles": no1,
            "champ_seed": champ_seed, "all_games": allg}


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


def comeback(g):
    """Score of each side before Monday night, and Monday starters."""
    out = {}
    for t in (g["a"], g["b"]):
        box = g["box"][str(t)]
        pre = sum(x["pts"] for x in box if x["slot"] and x["day"] != "Monday")
        mon = [x for x in box if x["slot"] and x["day"] == "Monday"]
        out[t] = (pre, mon)
    win, ws, lose, ls = winner_of(g)
    deficit = out[lose][0] - out[win][0]
    return {"winner": win, "loser": lose, "deficit": deficit, "pre": out}


def starters(g, t):
    return [x for x in g["box"][str(t)] if x["slot"]]


def top_scorer(g, t):
    return max(starters(g, t), key=lambda x: (x["pts"], x["name"]))


def best_swap(g, t):
    """The bench player who would have added the most points in place of a starter he could
    legally replace (same position, or the FLEX spot for a running back, receiver or tight end)."""
    box = g["box"][str(t)]
    best = None
    for b in (x for x in box if not x["slot"]):
        for s in (x for x in box if x["slot"]):
            ok = s["pos"] == b["pos"] if s["slot"] != "FLEX" else b["pos"] in FLEX_OK
            if ok and b["pts"] > s["pts"]:
                gain = b["pts"] - s["pts"]
                if best is None or gain > best[0]:
                    best = (gain, b, s)
    return best


# ---------------------------------------------------------------- copy
def tn(t):
    return TEAMS[t][0]


def on(t):
    return TEAMS[t][1]


def team_owner(t):
    return f"{TEAMS[t][0]} ({TEAMS[t][1]})"


def sc(x, y):
    return f"{x}-{y}"


def week12_lines(d, a, wk12, cb, seat):
    """One line per Week 12 game, each built in its own sentence shape. Shapes are handed out
    by what each game's data offers, and no two games share one."""
    s11, s12 = a["status11"], a["status12"]

    def news(g):
        win, ws, lose, ls = winner_of(g)
        if s12[win]["bye"] == "clinched" and s11[win]["bye"] != "clinched":
            return ("bye", win)
        if s12[win]["playoff"] == "clinched" and s11[win]["playoff"] != "clinched":
            return ("seat", win)
        if s12[lose]["playoff"] == "eliminated" and s11[lose]["playoff"] != "eliminated":
            return ("out", lose)
        return (None, None)

    sides = [(g["sa"], g["a"]) for g in wk12] + [(g["sb"], g["b"]) for g in wk12]
    low = min(sides)
    bench = {(g["week"], t): sum(x["pts"] for x in g["box"][str(t)] if not x["slot"]) for g in wk12 for t in (g["a"], g["b"])}
    most_bench = max(bench.values())
    margins = {id(g): winner_of(g)[1] - winner_of(g)[3] for g in wk12}

    def fit_comeback(g):
        return 100 if g is cb["game"] else None

    def fit_lineup(g):
        win, ws, lose, ls = winner_of(g)
        sw = best_swap(g, lose)
        if sw and sw[0] > ws - ls:
            return 50 - (ws - ls)
        return None

    def fit_duel(g):
        win, ws, lose, ls = winner_of(g)
        pw, pl = top_scorer(g, win), top_scorer(g, lose)
        if pw["pos"] == pl["pos"] and abs(pw["pts"] - pl["pts"]) <= 2 and min(pw["pts"], pl["pts"]) >= 30:
            return 40
        return None

    def fit_bench(g):
        lose = winner_of(g)[2]
        return 30 if bench[(g["week"], lose)] == most_bench else None

    def fit_blowout(g):
        return 20 if margins[id(g)] == max(margins.values()) else None

    def fit_any(g):
        return 1

    shapes = [("comeback", fit_comeback), ("lineup", fit_lineup), ("duel", fit_duel),
              ("bench", fit_bench), ("blowout", fit_blowout), ("waiver", fit_any),
              ("behind", fit_any), ("held", fit_any)]
    assigned = {}
    for name, fit in shapes:
        cands = [(fit(g), i) for i, g in enumerate(wk12) if i not in assigned and fit(g) is not None]
        if cands:
            assigned[max(cands)[1]] = name

    waiver_game = next(wk12[i] for i, s in assigned.items() if s == "waiver")
    ww = winner_of(waiver_game)[0]
    wp = top_scorer(waiver_game, ww)
    add_waiver(d, ww, waiver_game["box"][str(ww)].index(wp))

    lines = {}
    lineup_story = None
    for i, g in enumerate(wk12):
        shape = assigned[i]
        win, ws, lose, ls = winner_of(g)
        m = ws - ls
        kind, who = news(g)
        if shape == "comeback":
            tail = {"out": f"and {on(lose)} is out of the playoff race",
                    "seat": f"and {on(win)} is in the playoffs",
                    "bye": f"and {on(win)} has a first-round bye"}.get(kind, f"and {on(win)} stays alive")
            text = (f"The comeback at the top of this page: {tn(win)} {ws}, {tn(lose)} {ls}, {tail}.")
        elif shape == "lineup":
            gain, b, s = best_swap(g, lose)
            text = (f"{on(lose)} lost {sc(ls, ws)} to {team_owner(win)} with {b['name']} on his bench. "
                    f"{b['name'].split()[0]} scored {b['pts']}; {s['name']}, the {POS_WORD[s['pos']]} who started "
                    f"ahead of him, scored {s['pts']}. Swap them and {tn(lose)} wins by {gain - m}.")
            if kind == "seat":
                text += f" Instead {on(win)} clinched a playoff seat."
            elif kind == "bye":
                text += f" Instead {on(win)} clinched a first-round bye."
            elif kind == "out":
                text += f" Instead {on(lose)} is out."
            lineup_story = {"team": lose, "winner": win, "bench": b, "starter": s, "gain": gain,
                            "margin": m, "score": (ws, ls)}
        elif shape == "duel":
            pw, pl = top_scorer(g, win), top_scorer(g, lose)
            text = (f"{pw['name']} and {pl['name']} each scored {pw['pts'] if pw['pts'] == pl['pts'] else str(pw['pts']) + ' and ' + str(pl['pts'])} "
                    f"at {POS_WORD[pw['pos']]}, so this one came down to everybody else, and {on(win)}'s other "
                    f"starters beat {on(lose)}'s {sc(ws - pw['pts'], ls - pl['pts'])}. {tn(win)} won {sc(ws, ls)}")
            text += {"bye": f", which gives {on(win)} a first-round bye.",
                     "seat": f", which puts {on(win)} in the playoffs.",
                     "out": f", and {on(lose)} is eliminated."}.get(kind, ".")
        elif shape == "bench":
            gain_bench = bench[(g["week"], lose)]
            pw = top_scorer(g, win)
            text = (f"{tn(lose)} left {gain_bench} points on the bench, the most of any team this week, "
                    f"and lost {sc(ls, ws)} to {tn(win)}, whose {POS_WORD[pw['pos']]} {pw['name']} scored {pw['pts']}. "
                    f"{on(lose)} still holds seat {seat[lose]}.")
        elif shape == "blowout":
            zeros = [x for x in starters(g, lose) if x["pts"] == 0]
            if zeros:
                zs = join_and(f"{x['name']} ({x['pos']})" for x in zeros)
                text = (f"Two of {on(lose)}'s starters, {zs}, finished with 0, " if len(zeros) == 2 else
                        f"{on(lose)} got 0 from {zs}, ")
                text += f"and {team_owner(win)} won by {m}, {sc(ws, ls)}, the widest margin of the week."
            else:
                text = (f"{team_owner(win)} won by {m}, {sc(ws, ls)}, the widest margin of the week.")
            if kind == "seat":
                text += f" That puts {on(win)} in the playoffs."
            elif kind == "bye":
                text += f" That gives {on(win)} a first-round bye."
            elif kind == "out":
                text += f" {on(lose)} is out."
        elif shape == "waiver":
            tr = d["transactions"][-1]
            since = [x for gg in d["games"] if gg["week"] >= WAIVER_WEEK and str(ww) in gg["box"]
                     for x in gg["box"][str(ww)] if x["name"] == tr["claimed"]]
            text = (f"Back in Week {WAIVER_WEEK}, {on(win)} claimed {tr['claimed']} off waivers and dropped "
                    f"{tr['dropped']}. {tr['claimed'].split()[0]} scored {wp['pts']} in the {sc(ws, ls)} win over "
                    f"{tn(lose)} and has {sum(x['pts'] for x in since)} in {word(len(since))} starts since the claim.")
            if kind == "out":
                text += f" The loss knocks {on(lose)} out of the playoff race."
            elif kind == "seat":
                text += f" {on(win)} is in the playoffs."
        elif shape == "held":
            lp = top_scorer(g, lose)
            text = (f"{team_owner(win)} held off {team_owner(lose)} {sc(ws, ls)}, even with {lp['pts']} "
                    f"from {lp['name']} for {on(lose)}.")
        else:  # behind
            pw = top_scorer(g, win)
            text = f"{pw['pts']} points from {pw['name']} carried {tn(win)} past {tn(lose)}, {sc(ws, ls)}."
        lines[i] = (shape, text)
    return assigned, lines, lineup_story


# ---------------------------------------------------------------- html
NAV = [("", "Offer"), ("sample/", "League"), ("sample/recap/", "Recap"),
       ("sample/preview/", "Preview"), ("sample/editor/", "Editor")]
NOTE_SAMPLE = "Sample league. Every name, team, player and number on these pages is made up."
NOTE_OFFER = "The sample league on this site is made up: every name, team, player and number."


def esc(s):
    return html.escape(str(s), quote=True)


def nw(s):
    return f'<span class="nw">{esc(s)}</span>'


def unbreak(body):
    """Non-breaking hyphens inside scores and records, in text only (never inside tags)."""
    parts = re.split(r"(<[^>]+>)", body)
    for i, p in enumerate(parts):
        if not p.startswith("<"):
            parts[i] = re.sub(r"(?<=\d)-(?=\d)", NB, p).replace("W-L", f"W{NB}L")
    return "".join(parts)


def page(path, title, desc, line, body, note, jsonld=None, offer_link=True):
    depth = path.count("/")
    up = "../" * depth
    cur = path.rsplit("index.html", 1)[0]
    nav = "".join(
        f'<a href="{up}{href}"' + (' aria-current="page"' if href == cur else "") + f">{esc(label)}</a>"
        for href, label in NAV)
    ld = f'\n<script type="application/ld+json">{json.dumps(jsonld)}</script>' if jsonld else ""
    foot_offer = f'<a href="{up}">Get League Desk for your league, $200</a>' if offer_link else ""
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
{unbreak(body)}
</main>
<footer><div class="wrap">
<p>Data holder: Wyatt Sparks Limited.</p>
<p class="links">{foot_offer}<a href="{up}privacy/">Privacy notice</a></p>
</div></footer>
</body>
</html>
"""
    assert "\u2014" not in out and "\u2013" not in out, path
    target = SITE / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(out, encoding="utf-8")
    return out


def render(d, a, sim):
    rem = d["remaining"]
    fi = a["featured_index"]
    order = a["order"]
    seat = {t: order.index(t) + 1 for t in range(N)}
    fa, fb = sorted(rem[fi], key=lambda t: seat[t])
    hf = history_facts(d)
    wk12 = [g for g in d["games"] if g["week"] == PLAYED_WEEKS]
    cbs = sorted((dict(comeback(g), game=g) for g in wk12), key=lambda c: -c["deficit"])
    cb = cbs[0]
    cg = cb["game"]
    cw, cws, cl, cls = winner_of(cg)
    mon_w = cb["pre"][cw][1]
    mon_l = cb["pre"][cl][1]
    mon_w_pts = sum(x["pts"] for x in mon_w)
    mon_l_pts = sum(x["pts"] for x in mon_l)

    # transactions first: they rename players in earlier box scores, never change points
    add_trade(d, fa, fb)
    assigned, glines, lineup = week12_lines(d, a, wk12, cb, seat)
    scen, ok = scenarios(d, a)
    tb_lines = tiebreak_lines(d["games"], a["w"], a["l"], a["pf"], a["tiebreak_notes"])

    # week 12 awards
    sides = [(g["sa"], g["a"], g) for g in wk12] + [(g["sb"], g["b"], g) for g in wk12]
    hi = max(sides, key=lambda x: x[0])
    lo = min(sides, key=lambda x: x[0])
    close = min(wk12, key=lambda g: abs(g["sa"] - g["sb"]))
    blow = max(wk12, key=lambda g: abs(g["sa"] - g["sb"]))
    players = []
    for g in wk12:
        for t in (g["a"], g["b"]):
            won = winner_of(g)[0] == t
            team_pts = g["sa"] if g["a"] == t else g["sb"]
            for x in starters(g, t):
                players.append({"x": x, "t": t, "won": won, "share": x["pts"] / team_pts, "g": g})
    top_pts = max(p["x"]["pts"] for p in players)
    tied = [p for p in players if p["x"]["pts"] == top_pts]
    tied.sort(key=lambda p: (not p["won"], -p["share"], p["x"]["name"]))
    best = tied[0]
    if len(tied) == 1:
        top_note = ""
    else:
        rest = [p for p in tied[1:]]
        if best["won"] and not any(p["won"] for p in rest):
            why = "a tie goes to the player whose team won"
        else:
            why = "a tie goes to the player whose points were the bigger share of his team's score"
        top_note = (f" {word(len(tied)).capitalize()} players scored {top_pts}: "
                    + join_and(f"{p['x']['name']} for {on(p['t'])}" for p in tied) + f". By the league's rule, {why}.")
    bench = [(sum(x["pts"] for x in g["box"][str(t)] if not x["slot"]), t) for g in wk12 for t in (g["a"], g["b"])]
    bench_top = max(bench)

    allscores = hf["scores"]
    record = allscores[0]
    cw_titles = [s_["year"] for s_ in d["history"] if s_["champion"] == cw]
    cw_finals = [s_ for s_ in d["history"] if s_["runner_up"] == cw]
    if cw_titles:
        hist_line = (f"{on(cw)} has won the league {word(len(cw_titles))} {plural(len(cw_titles), 'time')}, "
                     f"most recently in {cw_titles[-1]}.")
    elif cw_finals:
        f0 = cw_finals[-1]
        hist_line = (f"{on(cw)} has never won the league. "
                     + (f"His one trip to the final was in {f0['year']}" if len(cw_finals) == 1 else
                        f"His last of {word(len(cw_finals))} trips to the final was in {f0['year']}")
                     + f", a {sc(f0['final']['winner_score'], f0['final']['loser_score'])} loss to {on(f0['champion'])}.")
    else:
        hist_line = f"{on(cw)} has not reached a final since the league began in {FIRST_SEASON}."

    t13 = a["table"]
    row = {r["team"]: r for r in t13}
    status = a["status12"]
    clinched = [t for t in order if status[t]["playoff"] == "clinched"]
    alive = [t for t in order if status[t]["playoff"] == "alive"]
    out = [t for t in order if status[t]["playoff"] == "eliminated"]

    def rec(t):
        return f"{row[t]['w']}-{row[t]['l']}"

    # ---------- the comeback, told two ways (home brief, recap lead)
    def plist(ps):
        return join_and(f"{x['name']} ({x['pos']}) {x['pts']}" for x in sorted(ps, key=lambda x: -x["pts"]))

    k_games = sorted((x["pts"] for g in d["games"] for t in (g["a"], g["b"]) for x in starters(g, t)
                      if x["pos"] == "K"), reverse=True)
    mon_k = [x for x in mon_w if x["pos"] == "K"]
    cb_head = f"{tn(cw)} Win by {cws - cls} After Trailing by {cb['deficit']} Going Into Monday"
    cb_r1 = (f"{on(cl)} led {on(cw)} {cb['pre'][cl][0]}-{cb['pre'][cw][0]} when Sunday's games ended. "
             f"{tn(cw)} still had {word(len(mon_w))} {plural(len(mon_w), 'starter')} to play on Monday night, "
             f"and {tn(cl)} had {word(len(mon_l)) if mon_l else 'nobody'}.")
    if len(mon_l) == 1:
        lx = mon_l[0]
        l_mon = f"{on(cl)}'s {POS_WORD[lx['pos']]}, {lx['name']}, scored {lx['pts']}"
    elif mon_l:
        l_mon = f"{on(cl)}'s {word(len(mon_l))} scored {mon_l_pts}"
    else:
        l_mon = f"{on(cl)} had no one left"
    cb_r2 = (f"{on(cw)}'s {word(len(mon_w))} scored {mon_w_pts}: {plist(mon_w)}. {l_mon}, and the final was "
             f"{tn(cw)} {cws}, {tn(cl)} {cls}.")
    if mon_k and k_games and mon_k[0]["pts"] >= k_games[0]:
        cb_r2 += (f" Nobody has scored more at kicker in a Harbor Twelve game this season than "
                  f"{mon_k[0]['name']}'s {mon_k[0]['pts']}.")
    stake = ""
    if cw in (fa, fb):
        stake = (f"The win keeps {on(cw)} alive for the last playoff seat, and Thursday's preview is "
                 f"about that game.")
    elif cl in (fa, fb):
        stake = f"The loss leaves {on(cl)} needing a win in Week 13 against {tn(fb if cl == fa else fa)}."
    cb_home = (f"{on(cw)}'s {word(len(mon_w))} Monday {plural(len(mon_w), 'starter')} scored {mon_w_pts} "
               f"and turned a {cb['deficit']}-point deficit into a {sc(cws, cls)} win over {team_owner(cl)}.")

    # ---------- shared bits
    def standings_table():
        rows = []
        for r in t13:
            t = r["team"]
            gb = "0" if r["gb"] == 0 else (f"{r['gb']:.1f}".rstrip("0").rstrip("."))
            rows.append(f'<tr><td class="n">{r["seat"]}</td><td>{nw(tn(t))}<br><span class="byline">{esc(on(t))}</span></td>'
                        f'<td class="n">{r["w"]}-{r["l"]}</td><td class="n">{fmt(r["pf"])}</td>'
                        f'<td class="n wide">{fmt(r["pa"])}</td><td class="n wide">{r["streak"]}</td>'
                        f'<td class="n wide">{gb}</td></tr>')
        return ('<table class="standings"><thead><tr><th class="n">#</th><th>Team</th><th class="n">W-L</th><th class="n">PF</th>'
                '<th class="n wide">PA</th><th class="n wide">Strk</th><th class="n wide">GB</th></tr></thead><tbody>'
                + "".join(rows) + "</tbody></table>")

    tiebreak = ("Ties in the standings are broken by head-to-head record in games among all the tied teams, "
                "then by points for.")

    # ================================================================ sample home
    champs = []
    for s in reversed(d["history"]):
        seed_no = hf["champ_seed"][s["year"]]
        champs.append(f'<tr><td>{s["year"]}</td><td>{esc(on(s["champion"]))}</td><td class="n">{seed_no}</td>'
                      f'<td class="n">{s["final"]["winner_score"]}-{s["final"]["loser_score"]}</td>'
                      f'<td>{esc(on(s["runner_up"]))}</td><td class="n wide">{s["seeds"].index(s["runner_up"]) + 1}</td></tr>')
    titles = hf["titles"]
    most = max(titles.values(), key=len)
    most_owners = [t for t in range(N) if len(titles[t]) == len(most)]
    never = [t for t in range(N) if not titles[t]]
    most_line = (join_and(f"{on(t)} ({', '.join(map(str, titles[t]))})" for t in most_owners) +
                 f" {'has' if len(most_owners) == 1 else 'have'} the most titles, {word(len(most))}"
                 f"{' each' if len(most_owners) > 1 else ''}.")
    never_line = (f"{join_and(on(t) for t in never)} {'has' if len(never) == 1 else 'have'} never won one."
                  if never else "Every owner has won at least one title.")
    no1 = hf["no1_titles"]
    past = len(d["history"])
    no1_line = (f"The No. 1 seed has won {word(no1)} of the {word(past)} titles"
                + (f" ({', '.join(str(y) for y, s_ in hf['champ_seed'].items() if s_ == 1)})." if no1 else "."))

    def seat_line(t):
        st = status[t]
        if st["bye"] == "clinched":
            tag = "clinched a first-round bye"
        elif st["playoff"] == "clinched":
            tag = "clinched a playoff seat" + (", still alive for a bye" if st["bye"] == "alive" else "")
        else:
            tag = "holds the seat today, not clinched"
        return f"<li>No. {seat[t]}: {esc(team_owner(t))}, {rec(t)}, {tag}.</li>"

    picture = "".join(seat_line(t) for t in order[:SEATS])
    chasers = [t for t in alive if seat[t] > SEATS]
    chase_line = ("Still alive outside the top six: " + join_and(
        f"{team_owner(t)}, {rec(t)}" for t in chasers) + ".") if chasers else \
        "Nobody outside the top six is still alive."
    out_line = "Eliminated: " + join_and(tn(t) for t in out) + "."

    race_lead = (f"Week 12 settled {word(len(clinched))} of the six playoff seats. The last one goes to the winner of "
                 f"{tn(fa)} against {tn(fb)}: {on(fa)} is {rec(fa)} and holds seat {seat[fa]}, "
                 f"{on(fb)} is {rec(fb)} and sits {ordinal(seat[fb])}.")
    rec_tbl = (f'<table><thead><tr><th>Record</th><th>Who</th><th class="n">Score</th><th>When</th></tr></thead><tbody>'
               f'<tr><td>Highest score</td><td>{esc(on(record[1]))} vs {esc(on(record[4]))}</td>'
               f'<td class="n">{record[0]}-{record[5]}</td><td>Week {record[3]}, {record[2]}</td></tr>')
    lows = sorted(allscores, key=lambda x: (x[0], x[2], x[3]))[0]
    rec_tbl += (f'<tr><td>Lowest score</td><td>{esc(on(lows[1]))} vs {esc(on(lows[4]))}</td>'
                f'<td class="n">{lows[0]}-{lows[5]}</td><td>Week {lows[3]}, {lows[2]}</td></tr>')
    big_final = max(d["history"], key=lambda s_: s_["final"]["winner_score"] - s_["final"]["loser_score"])
    rec_tbl += (f'<tr><td>Widest final</td><td>{esc(on(big_final["champion"]))} vs {esc(on(big_final["runner_up"]))}</td>'
                f'<td class="n">{big_final["final"]["winner_score"]}-{big_final["final"]["loser_score"]}</td>'
                f'<td>Week 16, {big_final["year"]}</td></tr></tbody></table>')

    body = f"""<section>
<p class="lede">A made-up league showing League Desk, a playoff newspaper for fantasy football leagues. <a href="../">Get it for yours: $200.</a></p>
<p class="byline">How a real league's data gets in: the commissioner sends the league ID from Sleeper or ESPN (a private ESPN league also grants read access), and League Desk reads the scores, rosters and past seasons from there.</p>
<h1>{esc(LEAGUE)}</h1>
<p class="for">Twelve owners, the same twelve since {FIRST_SEASON}. This is season {SEASON - FIRST_SEASON + 1}, and one week of the regular season is left.</p>
<h2>{esc(tn(fa))} and {esc(tn(fb))} Play for the Last Playoff Seat</h2>
<p>{esc(race_lead)}</p>
<p class="inline"><a href="preview/">Read the Week 13 preview</a></p>
<h2>{esc(cb_head)}</h2>
<p>{esc(cb_home)}</p>
<p class="inline"><a href="recap/">Read the Week 12 recap</a></p>
</section>
<section>
<h2>Standings after Week 12</h2>
{standings_table()}
<p class="byline">PF is points for, PA points against, Strk the current streak, GB games behind first. On a phone, PA, Strk and GB are hidden. {tiebreak}</p>
<h3>How the ties were broken</h3>
{''.join(f'<p class="byline">{esc(x)}</p>' for x in tb_lines)}
</section>
<section>
<h2>The playoff picture</h2>
<p>Six teams make the playoffs. Seeds 1 and 2 get a first-round bye. In Week 14, seed 3 plays seed 6 and seed 4 plays seed 5. The semifinals are Week 15 and the final is Week 16.</p>
<ul class="plain">{picture}</ul>
<p>{esc(chase_line)}</p>
<p>{esc(out_line)}</p>
<p class="inline"><a href="preview/">Every Week 13 scenario is in the preview</a></p>
</section>
<section id="champions">
<h2>Past champions</h2>
<table class="champs"><thead><tr><th>Year</th><th>Champion</th><th class="n">Seed</th><th class="n">Final</th><th>Runner-up</th><th class="n wide">Seed</th></tr></thead><tbody>
{''.join(champs)}
</tbody></table>
<p>{esc(most_line)} {esc(never_line)} {esc(no1_line)}</p>
<h3>Record book</h3>
{rec_tbl}
</section>"""
    page("sample/index.html", f"{LEAGUE}: a League Desk sample league",
         "A made-up fantasy league printed by League Desk: standings, the playoff picture and past champions.",
         f"{esc(LEAGUE)} · Week 12", body, NOTE_SAMPLE)

    # ================================================================ recap
    order12 = sorted(range(len(wk12)), key=lambda i: (wk12[i] is not cg, -max(wk12[i]["sa"], wk12[i]["sb"])))
    stories = "".join(f"<li>{esc(glines[i][1])}</li>" for i in order12)
    awards = [
        f"High score: {team_owner(hi[1])}, {hi[0]}.",
        f"Low score: {team_owner(lo[1])}, {lo[0]}.",
        "Closest game: {} over {}, {}-{}.".format(tn(winner_of(close)[0]), tn(winner_of(close)[2]),
                                                  winner_of(close)[1], winner_of(close)[3]),
        "Biggest margin: {} over {} by {}.".format(tn(winner_of(blow)[0]), tn(winner_of(blow)[2]),
                                                   winner_of(blow)[1] - winner_of(blow)[3]),
        f"Top player: {best['x']['name']} ({best['x']['pos']}, {tn(best['t'])}), {best['x']['pts']}.{top_note}",
        f"Most points left on the bench: {team_owner(bench_top[1])}, {bench_top[0]}.",
    ]
    body = f"""<section>
<h1>{esc(cb_head)}</h1>
<p class="byline">By {esc(EDITOR)}, editor. Week 12 recap, written from the league's own data.</p>
<p>{esc(cb_r1)}</p>
<p>{esc(cb_r2)}</p>
<p>{esc(stake)} {esc(hist_line)}</p>
<p class="inline"><a href="../#champions">Every past final</a></p>
</section>
<section>
<h2>Every Week 12 game</h2>
<ul class="games">{stories}</ul>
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
            for x in starters(g, t):
                tot[(x["name"], x["pos"])] = tot.get((x["name"], x["pos"]), 0) + x["pts"]
        (nm, pos), pts = max(tot.items(), key=lambda kv: (kv[1], kv[0]))
        return nm, pos, pts

    def scores_of(t):
        return [(g["sa"] if g["a"] == t else g["sb"]) for g in team_games(t)]

    meet = [g for g in d["games"] if {g["a"], g["b"]} == {fa, fb}]
    tape = []
    for label, fn in [
        ("Record", rec),
        ("Seat today", lambda t: str(seat[t])),
        ("Points for", lambda t: fmt(row[t]["pf"])),
        ("Points against", lambda t: fmt(row[t]["pa"])),
        ("Average score", lambda t: f"{row[t]['pf'] / PLAYED_WEEKS:.1f}"),
        ("Best week", lambda t: str(max(scores_of(t)))),
        ("Worst week", lambda t: str(min(scores_of(t)))),
        ("Last three", lambda t: f"{row[t]['last3'].count('W')}-{row[t]['last3'].count('L')}"),
        ("Streak", lambda t: row[t]["streak"]),
        ("This season vs each other", lambda t: f"{sum(1 for g in meet if winner_of(g)[0] == t)}-{sum(1 for g in meet if winner_of(g)[0] != t)}"),
    ]:
        tape.append(f'<tr><td>{label}</td><td class="n">{esc(fn(fa))}</td><td class="n">{esc(fn(fb))}</td></tr>')
    ta, tb = season_top(fa), season_top(fb)
    tape.append(f'<tr><td>Top scorer</td><td class="r">{esc(ta[0])}, {ta[2]}</td><td class="r">{esc(tb[0])}, {tb[2]}</td></tr>')

    common_rows = []
    crec = {fa: [0, 0], fb: [0, 0]}
    for o in order:
        if o in (fa, fb):
            continue
        ga = [g for g in team_games(fa) if o in (g["a"], g["b"])]
        gb_ = [g for g in team_games(fb) if o in (g["a"], g["b"])]
        if not ga or not gb_:
            continue
        for t, gs in ((fa, ga), (fb, gb_)):
            for g in gs:
                crec[t][0 if winner_of(g)[0] == t else 1] += 1
        common_rows.append(f'<tr class="opp"><th colspan="2" scope="colgroup">{nw(tn(o))}</th></tr>'
                           f'<tr><td>{"<br>".join(f"Wk {g["week"]}: {res_str(g, fa)}" for g in ga)}</td>'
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
        h2h_sent += f" That includes {word(len(po_meet))} playoff {plural(len(po_meet), 'game')}."
    else:
        h2h_sent += f" All {word(len(h2h_all))} meetings were in the regular season; they have never met in the playoffs."
    last = meet[-1]
    lw, lws, ll, lls = winner_of(last)

    # the story: what is at stake
    fsc = {x["team"]: x for x in scen if x["race"] == "a playoff seat"}
    others_alive = [t for t in alive if t not in (fa, fb)]
    story1 = (f"{team_owner(fa)} is {rec(fa)} and holds seat {seat[fa]}. "
              f"{team_owner(fb)} is {rec(fb)} and sits {ordinal(seat[fb])}. "
              f"{word(len(clinched)).capitalize()} teams have already clinched, so this game is for the last seat.")
    simple = all(fa in fsc and fb in fsc and fsc[t]["text"] == f"With a win, {tn(t)} clinches a playoff seat. With a loss, {tn(t)} is out."
                 for t in (fa, fb))
    if simple and not others_alive:
        story2 = ("Nothing else on the Week 13 slate changes who gets the last seat. Whoever wins this game "
                  "is in the playoffs, and whoever loses is done for the season.")
    else:
        story2 = " ".join(fsc[t]["text"] for t in [fa, fb] + others_alive if t in fsc)

    # whom the winner plays in round one
    relevant, paths = winner_paths(d, a, fi)
    opps = sorted({o for s in paths.values() for _, o in s if o is not None}, key=lambda t: seat[t])
    story_opp = (f"The winner plays in Week 14 against {join_and([on(o) for o in opps], 'or')}"
                 + (", depending on " + join_and(
                     f"{tn(rem[i][0])} against {tn(rem[i][1])}" for i in relevant) +
                    " and, in some cases, points for." if relevant else "."))

    def path_text(s):
        items = sorted(s, key=lambda x: x[0])
        by_seed = defaultdict(list)
        for seed_no, o in items:
            by_seed[seed_no].append(o)
        bits = []
        for seed_no, os_ in sorted(by_seed.items()):
            if os_ == [None]:
                bits.append(f"No. {seed_no} seed, first-round bye")
            else:
                bits.append(f"No. {seed_no} seed, plays " + join_and(sorted((on(o) for o in os_), key=lambda nm: [on(t) for t in order].index(nm)), "or"))
        txt = join_and(bits, "or")
        if len(items) > 1:
            txt += " (points for decides)"
        return txt

    def owner_lit(lit):
        i, r = lit
        x, y = rem[i]
        wn, ls_ = (x, y) if r == 0 else (y, x)
        return f"{on(wn)} beats {on(ls_)}"

    path_rows = []
    for t in (fa, fb):
        for key, s in sorted(paths.items(), key=lambda kv: kv[0][1]):
            if key[0] != t:
                continue
            cond = join_and(owner_lit(lit) for lit in key[1]) if key[1] else "Any other results"
            path_rows.append(f"<tr><td>{nw(on(t))} wins</td><td>{esc(cond)}</td><td>{esc(path_text(s))}</td></tr>")

    # the trade, and the player-against-player matchup inside the game
    trade = next(x for x in d["transactions"] if x["type"] == "trade")
    t_lose, t_win = trade["teams"]
    p_to_win = trade["players"][str(t_win)]
    p_to_lose = trade["players"][str(t_lose)]

    def since(t, name, wk_from):
        xs = [x["pts"] for g in team_games(t) if g["week"] >= wk_from for x in starters(g, t) if x["name"] == name]
        return xs

    def before(t, name):
        return [x["pts"] for g in team_games(t) if g["week"] < TRADE_WEEK for x in starters(g, t) if x["name"] == name]

    a_since, b_since = since(t_win, p_to_win, TRADE_WEEK), since(t_lose, p_to_lose, TRADE_WEEK)
    a_wk11 = next(x["pts"] for x in starters(last, t_win) if x["name"] == p_to_win)
    b_wk11 = next(x["pts"] for x in starters(last, t_lose) if x["name"] == p_to_lose)
    trade_p1 = (f"These two traded receivers in Week {TRADE_WEEK}: {on(t_lose)} sent {p_to_win} to {on(t_win)} "
                f"for {p_to_lose}. When they met in Week {last['week']}, {p_to_win.split()[0]} scored {a_wk11} against "
                f"his old team and {p_to_lose.split()[0]} scored {b_wk11} against his.")
    mx = [("Points per game before the trade", lambda nm, t0, t1: f"{sum(before(t0, nm)) / len(before(t0, nm)):.1f}"),
          ("Points per game since", lambda nm, t0, t1: f"{sum(since(t1, nm, TRADE_WEEK)) / len(since(t1, nm, TRADE_WEEK)):.1f}"),
          ("Best game since", lambda nm, t0, t1: str(max(since(t1, nm, TRADE_WEEK)))),
          ("Week 12", lambda nm, t0, t1: str(since(t1, nm, PLAYED_WEEKS)[0]))]
    pvp_rows = "".join(
        f'<tr><td>{lab}</td><td class="n">{fn(p_to_win, t_lose, t_win)}</td><td class="n">{fn(p_to_lose, t_win, t_lose)}</td></tr>'
        for lab, fn in mx)
    pvp = (f'<table><thead><tr><th></th><th class="n">{esc(p_to_win)}<br><span class="byline">WR, now {esc(on(t_win))}</span></th>'
           f'<th class="n">{esc(p_to_lose)}<br><span class="byline">WR, now {esc(on(t_lose))}</span></th></tr></thead>'
           f'<tbody>{pvp_rows}</tbody></table>')

    slate = []
    for i, (x, y) in enumerate(rem):
        if i == fi:
            continue
        x, y = sorted((x, y), key=lambda t: seat[t])
        notes = []
        for t in (x, y):
            own = [s["text"] for s in scen if s["team"] == t]
            if own:
                notes += own
            elif status[t]["bye"] == "clinched":
                notes.append(f"{tn(t)} has clinched a first-round bye.")
            elif status[t]["playoff"] == "clinched":
                notes.append(f"{tn(t)} has clinched a playoff seat.")
            else:
                notes.append(f"{tn(t)} is out of the playoff race.")
        generic = [n for n in notes if n.endswith(("is out of the playoff race.", "has clinched a playoff seat.", "has clinched a first-round bye."))]
        if len(notes) == 2 and len(generic) == 2 and notes[0][len(tn(x)):] == notes[1][len(tn(y)):]:
            tail = notes[0][len(tn(x)) + 1:]
            notes = ["Both teams " + tail.replace("is out", "are out").replace("has clinched a playoff seat", "have clinched playoff seats").replace("has clinched a first-round bye", "have clinched first-round byes")]
        slate.append(f"<li><strong>{esc(tn(x))}</strong> ({rec(x)}, seat {seat[x]}) vs "
                     f"<strong>{esc(tn(y))}</strong> ({rec(y)}, seat {seat[y]}). "
                     f"{esc(' '.join(notes))}</li>")
    scen_lines = "".join(f"<li>{esc(s['text'])}</li>" for s in scen)
    vs = (f'<div class="vs"><div class="team"><p class="big">{rec(fa)}</p><p>{esc(tn(fa))}</p>'
          f'<p class="byline">{esc(on(fa))}, seat {seat[fa]}</p></div><p class="big">vs</p>'
          f'<div class="team"><p class="big">{rec(fb)}</p><p>{esc(tn(fb))}</p>'
          f'<p class="byline">{esc(on(fb))}, seat {seat[fb]}</p></div></div>')
    pv_head = f"{tn(fa)} and {tn(fb)} Play for the Last Playoff Seat"
    lwp = top_scorer(last, lw)
    story3 = (f"{on(lw)} won the Week {last['week']} meeting {sc(lws, lls)}, with {lwp['pts']} from {lwp['name']} ({lwp['pos']}).")
    body = f"""<section>
<h1>{esc(pv_head)}</h1>
<p class="byline">By {esc(EDITOR)}, editor. Week 13 preview, written from the league's own data.</p>
{vs}
<p>{esc(story1)}</p>
<p>{esc(story2)} {esc(story_opp)}</p>
<p>{esc(story3)}</p>
</section>
<section>
<h2>Who the winner plays in Week 14</h2>
<p>Seed 3 plays seed 6 and seed 4 plays seed 5. Where the winner lands depends on these Week 13 results:</p>
<table><thead><tr><th>If</th><th>And</th><th>Then</th></tr></thead><tbody>
{''.join(path_rows)}
</tbody></table>
</section>
<section>
<h2>Player against player</h2>
<p>{esc(trade_p1)}</p>
{pvp}
</section>
<section>
<h2>Tale of the tape</h2>
<table><thead><tr><th></th><th class="n">{nw(on(fa))}</th><th class="n">{nw(on(fb))}</th></tr></thead><tbody>
{''.join(tape)}
</tbody></table>
</section>
<section>
<h2>Common opponents</h2>
<p>Both teams have played all {word(n_common)} other teams in the league. Against them, {esc(on(fa))} went {crec[fa][0]}-{crec[fa][1]} and {esc(on(fb))} went {crec[fb][0]}-{crec[fb][1]}. Opponents are listed in standings order, {esc(on(fa))} on the left.</p>
<table class="common"><thead><tr><th>{nw(on(fa))}</th><th>{nw(on(fb))}</th></tr></thead><tbody>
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
         "The Week 13 game for the last playoff seat in a made-up sample league: where the winner lands, the traded receivers, tale of the tape, common opponents, head to head and clinch scenarios.",
         f"{esc(LEAGUE)} · Week 13 preview", body, NOTE_SAMPLE)

    # ================================================================ editor
    lu = lineup
    voice = ""
    if lu:
        voice = (f"I read the bench before I read the score. In Week 12, {on(lu['team'])} lost by {word(lu['margin'])} "
                 f"with {lu['bench']['name']} on his bench, and {lu['bench']['name'].split()[0]} outscored the "
                 f"{POS_WORD[lu['starter']['pos']]} who started ahead of him {lu['bench']['pts']} to {lu['starter']['pts']}. "
                 f"A league remembers a game like that longer than it remembers the final score, so I write it down.")
    body = f"""<section>
<h1>{esc(EDITOR)} edits the Harbor Twelve paper</h1>
<p class="for">{esc(EDITOR)} is a made-up editor for a made-up league. Each league that signs up gets its own editor, with a name and a voice picked to fit that league.</p>
<p>I write the preview before each playoff round and the recap after it. {esc(voice)}</p>
<p>I also keep the league's long memory: who has won it, who keeps losing finals, which trade from October is still paying off in December. If a sentence of mine can't be checked against the league's own data, it does not run.</p>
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
<p>{esc(no1_line)} {esc(most_line)}</p>
<p class="inline"><a href="../#champions">See every past champion and seed</a></p>
</section>"""
    page("sample/editor/index.html", f"The editor: {EDITOR}",
         "How the made-up editor of the League Desk sample league works.",
         f"{esc(LEAGUE)} · The editor", body, NOTE_SAMPLE)

    # ================================================================ offer
    feat = sim["feature"]
    body = f"""<section class="top">
<h1>A newspaper for your fantasy league's playoffs</h1>
<p class="for">For fantasy football commissioners on Sleeper or ESPN, for leagues whose playoffs start in Week 15 or later. Yahoo is not supported yet.</p>
<p class="price">$200 for the whole playoff run</p>
<p class="ask">Want it? Comment, reply or message "in" on the post that sent you here.</p>
</section>
<section>
<p class="label">Sample from a made-up league: part of the championship feature League Desk wrote for the Harbor Twelve, from a simulated playoff.</p>
<blockquote><p class="kicker">{esc(feat['head'])}</p>{''.join(f'<p>{esc(p)}</p>' for p in feat['paras'])}</blockquote>
<p class="inline"><a href="sample/">See the sample league</a></p>
</section>
<section>
<h2>Why pay when your app already recaps for free?</h2>
<p>League Desk writes from your league's whole record as well as this week's scores: past champions, all-time records and every head-to-head, as far back as your platform keeps your league.</p>
</section>
<section>
<h2>What your league gets</h2>
<ul>
<li>A preview before each playoff round, by 9 a.m. Eastern on the Thursday before it.</li>
<li>A recap after each round before the final, by 9 a.m. Eastern on the Tuesday after it.</li>
<li>A championship feature, by 9 a.m. Eastern on the Tuesday after the final.</li>
<li>That is four pieces for a 4-team bracket and six for a 6-team bracket.</li>
<li>League history in every piece, from your league's own data.</li>
<li>An editor of your own, with a name and a voice that fit your league.</li>
<li>Nothing about anyone's health, family, job or money, and no quotes.</li>
</ul>
</section>
<section>
<h2>How it works</h2>
<ol>
<li>Tell us you're in: comment, reply or message "in" on the post that sent you here.</li>
<li>We'll tell you by December 9 whether League Desk runs this year.</li>
<li>If it runs, you send your Sleeper or ESPN league ID. For a private ESPN league, we also ask for read access.</li>
<li>Once you confirm your league, we ask for the $200, before the first piece. If any piece misses its time, we refund the full $200.</li>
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
              "serviceType": "Fantasy football league playoff recaps and previews",
              "offers": {"@type": "Offer", "price": "200", "priceCurrency": "USD"}}
    page("index.html", "League Desk: a newspaper for your league's playoffs",
         "League Desk writes up your fantasy football league's playoff run from your Sleeper or ESPN league's own data. $200 for the whole playoff run.",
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
    return {"featured": [fa, fb], "comeback": cb, "scenarios": scen, "scenarios_ok": ok,
            "history_line": hist_line, "tiebreak_lines": tb_lines, "shapes": assigned, "lines": glines,
            "lineup": lineup, "top_player": best, "top_tied": tied, "paths": paths}


# ---------------------------------------------------------------- simulated playoffs (offer excerpt)
def simulate_playoffs(d, seed=SEED):
    """Week 13 and the playoffs, simulated from the same rosters for the offer's sample feature.
    Its own generator, so the Week 1 to 12 season never changes."""
    rng = random.Random(seed + 13)
    rosters = d["rosters"]
    wk13 = play_week(rng, rosters, d["remaining"], REG_WEEKS)
    reg = d["games"] + wk13
    w, l, pf, pa, h2h = tally(reg)
    order = standings_orders(w, h2h, pf)[0]
    seeds = order[:SEATS]
    games = []

    def play(x, y, wk, kind):
        g = play_week(rng, rosters, [(x, y)], wk, kind)[0]
        games.append(g)
        return winner_of(g)[0]

    w1 = play(seeds[2], seeds[5], 14, "playoff")
    w2 = play(seeds[3], seeds[4], 14, "playoff")
    low, high = sorted([w1, w2], key=lambda t: -seeds.index(t))
    f1 = play(seeds[0], low, 15, "playoff")
    f2 = play(seeds[1], high, 15, "playoff")
    play(f1, f2, 16, "final")
    final = games[-1]
    champ, cs, runner, rs = winner_of(final)
    hist = d["history"]
    prior = [s for s in hist if s["champion"] == champ]
    lost_finals = [s["year"] for s in hist if s["runner_up"] == champ]
    r_lost = [s["year"] for s in hist if s["runner_up"] == runner]
    r_won = [s["year"] for s in hist if s["champion"] == runner]
    seed_c = seeds.index(champ) + 1
    same_seed = sum(1 for s in hist if s["seeds"].index(s["champion"]) + 1 == seed_c) + 1
    top = top_scorer(final, champ)
    rtop = top_scorer(final, runner)
    head = f"{on(champ)} Wins the Harbor Twelve"
    p1 = (f"{tn(champ)} beat {tn(runner)} {sc(cs, rs)} in the Week 16 final, and {on(champ)} has "
          + ("his first title. " if not prior else f"his {ORD_WORDS.get(len(prior) + 1, ordinal(len(prior) + 1))} title. ")
          + f"{top['name']} led the way with {top['pts']} at {POS_WORD[top['pos']]}; {on(runner)}'s best was "
          f"{rtop['name']}, with {rtop['pts']}.")
    if lost_finals and not prior:
        p2 = (f"{on(champ)} had been to the final {word(len(lost_finals))} {plural(len(lost_finals), 'time')} and lost "
              f"{'it' if len(lost_finals) == 1 else 'them all'} ({', '.join(map(str, lost_finals))}).")
    elif prior:
        p2 = f"His other {plural(len(prior), 'title')} came in {join_and(str(s['year']) for s in prior)}."
    else:
        p2 = f"{on(champ)} had never reached a final before this one."
    p2 += (f" He came in as the No. {seed_c} seed; a No. {seed_c} seed has now won {word(same_seed)} of the league's "
           f"{word(len(hist) + 1)} titles.")
    if r_lost:
        p3 = (f"For {on(runner)}, it is a {ORD_WORDS.get(len(r_lost) + 1, ordinal(len(r_lost) + 1))} lost final, "
              f"after {join_and(map(str, r_lost))}.")
    elif r_won:
        p3 = (f"It is the first final {on(runner)} has lost. He won "
              + (f"his only other one, in {r_won[0]}." if len(r_won) == 1 else
                 f"the other {word(len(r_won))}, in {join_and(map(str, r_won))}."))
    else:
        p3 = f"It was {on(runner)}'s first trip to the final."
    return {"week13": wk13, "order": order, "seeds": seeds, "games": games, "champion": champ,
            "runner_up": runner, "feature": {"head": head, "paras": [p1, p2, p3]}}


# ---------------------------------------------------------------- checks
def checks(d, a):
    w, l = a["w"], a["l"]
    assert sum(w) == sum(l) == N // 2 * PLAYED_WEEKS == 72, (sum(w), sum(l))
    assert sum(a["pf"]) == sum(a["pa"])
    for g in d["games"]:
        for t, s in ((g["a"], g["sa"]), (g["b"], g["sb"])):
            assert s == sum(x["pts"] for x in g["box"][str(t)] if x["slot"])
        assert g["sa"] != g["sb"]
    for wk, pairs in enumerate(d["schedule"], 1):
        assert sorted(x for p in pairs for x in p) == list(range(N)), wk
    for s in d["history"]:
        assert sum(v[0] for v in s["record"].values()) == sum(v[1] for v in s["record"].values()) == 78


def self_test(d, a):
    """Tiebreak rules on made-up cases, then on the real standings."""
    def mk(results, n):
        return [{"a": x, "b": y, "sa": 2, "sb": 1} for x, y in results]

    # circular 1-1 among three: 0 beat 1, 1 beat 2, 2 beat 0. Points for decides.
    games = mk([(0, 1), (1, 2), (2, 0)], 3)
    w = [1, 1, 1]
    _, _, _, _, h2h = tally(games, 3)
    pf = [100, 300, 200]
    notes = []
    assert standings_orders(w, h2h, pf, notes=notes, n=3) == [[1, 2, 0]], "circular"
    assert notes[0][0] == "pf"
    assert len(standings_orders(w, h2h, pf, pf_known=False, n=3)) == 6
    # two teams: head to head beats points for
    _, _, _, _, h2h = tally(mk([(1, 0)], 2), 2)
    assert standings_orders([1, 1], h2h, [500, 100], n=2) == [[1, 0]], "two-team h2h"
    # two teams split 1-1: points for
    _, _, _, _, h2h = tally(mk([(1, 0), (0, 1)], 2), 2)
    assert standings_orders([1, 1], h2h, [500, 100], n=2) == [[0, 1]], "split"
    # three teams, one sweeps, the other two split by their own game (restart)
    _, _, _, _, h2h = tally(mk([(0, 1), (0, 2), (2, 1)], 3), 3)
    assert standings_orders([1, 1, 1], h2h, [100, 300, 200], n=3) == [[0, 2, 1]], "restart"
    # four teams, never met: points for
    _, _, _, _, h2h = tally([], 4)
    assert standings_orders([0] * 4, h2h, [4, 3, 2, 1], n=4) == [[0, 1, 2, 3]]

    # the real standings: recompute each tied group by hand and compare
    order = a["order"]
    for wins in set(a["w"]):
        group = [t for t in range(N) if a["w"][t] == wins]
        if len(group) < 2:
            continue
        rec = h2h_among(group, a["h2h"])
        exp = sorted(group, key=lambda t: (-(rec[t][0] / sum(rec[t]) if sum(rec[t]) else 0.5)))
        # a pairwise restart only matters if two teams share a percentage
        pcts = [rec[t][0] / sum(rec[t]) if sum(rec[t]) else 0.5 for t in exp]
        got = [t for t in order if t in group]
        if len(set(pcts)) == len(pcts):
            assert got == exp, (wins, [on(t) for t in got], [on(t) for t in exp])
        # every adjacent pair in a group is either ahead on group h2h, or level and ahead on pf
        for x, y in zip(got, got[1:]):
            px = rec[x][0] / sum(rec[x]) if sum(rec[x]) else 0.5
            py = rec[y][0] / sum(rec[y]) if sum(rec[y]) else 0.5
            assert px >= py, (on(x), on(y))
    # names: every player name, first name and surname is unique in the league
    allp = [p["name"] for r in d["rosters"] for p in r] + [d["spare_name"]]
    assert len({n.split()[0] for n in allp}) == len(allp)
    assert len({n.split()[1] for n in allp}) == len(allp)
    owners = {o for _, o in TEAMS} | set(EDITOR.split())
    assert not ({n.split()[0] for n in allp} | {n.split()[1] for n in allp}) & owners


def page_checks(info, d):
    # six game lines, six shapes, no shared opening
    shapes = [s for s, _ in info["lines"].values()]
    assert len(set(shapes)) == len(shapes) == 6, shapes
    opens = [" ".join(t.split()[:3]) for _, t in info["lines"].values()]
    assert len(set(opens)) == len(opens), opens
    assert info["lineup"] is not None
    for path in ("index.html", "sample/index.html", "sample/recap/index.html", "sample/preview/index.html",
                 "sample/editor/index.html", "privacy/index.html"):
        txt = (SITE / path).read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, path
        assert 'name="robots" content="noindex' in txt, path
        assert "John" not in txt, path
        plain = re.sub(r"<[^>]+>", " ", txt)
        # no player first name or surname appears for two different players on one page
        allp = [p["name"] for r in d["rosters"] for p in r] + [d["spare_name"]]
        present = [n for n in allp if n in plain]
        firsts = [n.split()[0] for n in present]
        lasts = [n.split()[1] for n in present]
        assert len(set(firsts)) == len(firsts) and len(set(lasts)) == len(lasts), path


# ---------------------------------------------------------------- main
def main():
    d = build(SEED)
    a = analyse(d)
    checks(d, a)
    self_test(d, a)
    sim = simulate_playoffs(d)
    info = render(d, a, sim)
    page_checks(info, d)
    hf = history_facts(d)
    data = {
        "note": "Made up. Every name, team, player and number in this file is invented for the League Desk sample.",
        "seed": SEED, "league": LEAGUE, "season": SEASON, "editor": EDITOR,
        "tiebreak": "head-to-head winning percentage in games among all the tied teams (teams still level go through it again among themselves), then points for",
        "teams": [{"id": i, "name": t, "owner": o} for i, (t, o) in enumerate(TEAMS)],
        "rosters": [[{k: p[k] for k in ("name", "pos", "slot")} for p in r] for r in d["rosters"]],
        "transactions": [dict(x) for x in d["transactions"]],
        "schedule": [{"week": i + 1, "games": [list(p) for p in wk]} for i, wk in enumerate(d["schedule"])],
        "games": d["games"],
        "standings_after_week_12": [dict(r, team_name=TEAMS[r["team"]][0]) for r in a["table"]],
        "tiebreak_after_week_12": info["tiebreak_lines"],
        "status_after_week_12": {TEAMS[t][0]: a["status12"][t] for t in range(N)},
        "week13_featured": [TEAMS[t][0] for t in info["featured"]],
        "week13_scenarios": [dict(s, team=TEAMS[s["team"]][0]) for s in info["scenarios"]],
        "history": [{"year": s["year"], "champion": TEAMS[s["champion"]][1], "runner_up": TEAMS[s["runner_up"]][1],
                     "final": s["final"], "seeds": [TEAMS[t][1] for t in s["seeds"]],
                     "records": {TEAMS[t][1]: v for t, v in s["record"].items()}, "games": s["games"]}
                    for s in d["history"]],
        "all_time_regular_season": {TEAMS[t][1]: v for t, v in hf["alltime"].items()},
        "simulated_playoffs": {
            "note": "Simulated, for the offer page's sample championship feature only. Not shown as played on the sample pages, which stop after Week 12.",
            "week13": sim["week13"], "seeds": [TEAMS[t][1] for t in sim["seeds"]], "games": sim["games"],
            "champion": TEAMS[sim["champion"]][1], "runner_up": TEAMS[sim["runner_up"]][1],
            "feature": sim["feature"]},
    }
    (HERE / "season.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    print("seed", SEED, "featured", [TEAMS[t][0] for t in info["featured"]],
          "comeback", info["comeback"]["deficit"], "scenarios_ok", info["scenarios_ok"])
    print("top 6:", [f"{on(r['team'])} {r['w']}-{r['l']}" for r in a["table"][:6]])
    for x in info["tiebreak_lines"]:
        print("TB:", x)
    print("shapes:", info["shapes"])
    print("champion (sim):", on(sim["champion"]), "over", on(sim["runner_up"]))


if __name__ == "__main__":
    main()
