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
import math
import random
import re
from collections import Counter, defaultdict
from fractions import Fraction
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
HYPHEN_TEAMS = [t for t, _ in TEAMS if "-" in t]  # printed with non-breaking hyphens

# Invented player names: ordinary first names and surnames, paired at random.
# Every player in the league gets a first name and a surname no other player has,
# so no team and no page repeats either one. Surnames of well-known football
# players were left out of the list.
FIRST = """Adam Alex Andre Andy Ben Blake Brad Brandon Brent Brett Bryce Caleb Cam Carl Carlos Casey Chad Charlie Clay Cody Connor Corey Curtis Dale Damon Darius Darren Derek Devin Dillon Doug Drew Dustin Dylan Eddie Eli Eric Ethan Evan Frank Gabe Garrett Gavin Glenn Grant Greg Hank Hector Ian Isaac Jack Jamal Jared Jason Jay Jeff Jeremy Jesse Joel Jordan Jorge Josh Juan Julian Justin Kai Ken Kevin Kyle Lance Leo Levi Logan Lucas Malik Marco Mark Martin Matt Max Micah Miles Mitch Neil Nick Noah Omar Owen Pat Phil Quinn Rashad Ray Reggie Rob Rory Ryan Sam Scott Sean Seth Shane Shawn Simon Spencer Steve Ted Terrell Tim Toby Todd Tom Tony Travis Trent Trey Troy Ty Tyler Victor Vince Walt Warren Will Xavier Zach Zane Abe Archie Barry Benny Bobby Bruce Calvin Cedric Clint Colin Dean Dennis Desmond Dominic Don Duane Earl Edgar Elijah Emmett Felix Floyd Fred Gene Gordon Hugh Ivan Jerome Kurt Larry Lewis Lloyd Lonnie Luke Manny Marvin Mason Maurice Mel Mike Norm Oscar Pablo Perry Ralph Randy Rex Roger Ron Roy Rudy Ruben Sal Stan Stuart Terry Theo Vern Wayne""".split()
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
# The roster has a defense (DEF) in the starting lineup, as Sleeper's default does. The
# sixth roster spot, first drawn as a third starting receiver, is that defense: its points
# are drawn exactly as before (draw_pos), so every score, result and seed is unchanged.
# Defenses are named for made-up towns.
DEF_INDEX = 5
DEFENSES = ["Alderpoint", "Brannock", "Corvale", "Dunmere", "Esterwick", "Fallowby", "Greywater", "Hollinford",
            "Iverton", "Juniper", "Kestrel", "Lanmore"]
POS_MEAN = {"QB": 21, "RB": 14, "WR": 13, "TE": 9, "K": 9}
POS_SD = {"QB": 7, "RB": 7, "WR": 7, "TE": 5, "K": 4}
POS_WORD = {"QB": "quarterback", "RB": "running back", "WR": "receiver", "TE": "tight end", "K": "kicker", "DEF": "defense"}
POS_ORDER = ["QB", "RB", "WR", "TE", "K", "DEF"]
LINEUP = ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "K", "DEF"]  # the starting slots, as Sleeper sets them by default
FLEX_OK = {"RB", "WR", "TE"}
DAYS = ["Thursday", "Sunday", "Monday"]
NB = "\u2011"  # non-breaking hyphen, used inside scores and records
# Lowest score a past-season team can post. It was 50, which clipped six games to
# the same 50 and left the record book with a six-way tie for the low. At 30 no
# score is clipped, the seeded draws are unchanged, and the low is one game.
FLOOR = 30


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


TIEBREAK = ("Tiebreak: teams level on wins are placed one at a time. Step one is head-to-head winning "
            "percentage in games among all the teams still tied. Step two, used only when step one leaves "
            "every one of them level, is points for. When a step puts one team alone at the top, that team "
            "takes the place and the rule starts again among the teams still tied. When head to head leaves "
            "two or more teams level at the top, the rule is run among just those teams to decide which one "
            "takes the place.")


def pct_among(group, h2h):
    rec = h2h_among(group, h2h)
    return rec, {t: (rec[t][0] / sum(rec[t]) if sum(rec[t]) else 0.5) for t in group}


def first_of(group, h2h, pf, pf_known):
    """Who can take the top place in a tied group, and the steps that decide it.
    Returns (possible teams, steps). A step is (kind, group, rec, placed); placed is None
    when head to head only narrows the group to the teams level at the top."""
    rec, p = pct_among(group, h2h)
    best = max(p.values())
    top = [t for t in group if p[t] == best]
    if len(top) == 1:
        return [top[0]], [("h2h", list(group), rec, top[0])]
    if len(top) < len(group):
        firsts, steps = first_of(top, h2h, pf, pf_known)
        return firsts, [("h2h", list(group), rec, None)] + steps
    if pf_known:
        first = max(group, key=lambda t: (pf[t], -t))
        return [first], [("pf", list(group), rec, first)]
    return list(group), []


def order_group(group, h2h, pf, pf_known, notes=None):
    """Every possible order of a group tied on wins, by the one rule in TIEBREAK.
    When pf_known is False (games still to play) a points-for step stays open, so each
    team it could place is tried. notes, when given, collects each step for the
    tiebreak line under the standings."""
    group = list(group)
    if len(group) <= 1:
        return [group]
    firsts, steps = first_of(group, h2h, pf, pf_known)
    if notes is not None:
        notes.extend(steps)
    out = []
    for f in firsts:
        rest = [t for t in group if t != f]
        for o in order_group(rest, h2h, pf, pf_known, notes if len(firsts) == 1 else None):
            out.append([f] + o)
    return out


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


def alliterative(first, last):
    """A first name and surname that start with the same letter (Quinn Quinlan) read as made up."""
    return first[0].lower() == last[0].lower()


def pair_names(firsts, lasts):
    """Pair first names with surnames in order, swapping surnames where a pair would alliterate."""
    lasts = list(lasts)
    for i, f in enumerate(firsts):
        if not alliterative(f, lasts[i]):
            continue
        j = next(j for j in list(range(i + 1, len(lasts))) + list(range(i))
                 if not alliterative(f, lasts[j]) and not alliterative(firsts[j], lasts[i]))
        lasts[i], lasts[j] = lasts[j], lasts[i]
    names = [f"{f} {l}" for f, l in zip(firsts, lasts)]
    assert not any(alliterative(*n.split()) for n in names)
    return names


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
                sa = max(FLOOR, round(rng.gauss(strength[a], 24)))
                sb = max(FLOOR, round(rng.gauss(strength[b], 24)))
                if sa != sb:
                    break
            games.append({"season": year, "week": wk, "a": a, "b": b, "sa": sa, "sb": sb, "type": "regular"})
    w, l, pf, pa, h2h = tally(games)
    order = standings_orders(w, h2h, pf)[0]
    seeds = order[:SEATS]

    def play(a, b, wk, kind):
        while True:
            sa = max(FLOOR, round(rng.gauss(strength[a], 24)))
            sb = max(FLOOR, round(rng.gauss(strength[b], 24)))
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
                pts = max(0, round(rng.gauss(p["mean"], POS_SD[p.get("draw_pos", p["pos"])] * (1 if p["slot"] else 0.8))))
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
    names = pair_names(firsts, lasts)
    rosters = []
    k = 0
    for t in range(N):
        team = []
        for pos, slot in ROSTER_SHAPE:
            mean = POS_MEAN[pos] * strength[t] * rng.uniform(0.8, 1.2) * (0.8 if slot is None else 1)
            team.append({"name": names[k], "pos": pos, "slot": slot, "mean": round(mean, 1)})
            k += 1
        rosters.append(team)
    for t in range(N):
        p = rosters[t][DEF_INDEX]
        p.update(name=DEFENSES[t], pos="DEF", slot="DEF", draw_pos="WR")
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
    add_projections(games, rosters, seed + 29)
    return {"seed": seed, "history": history, "rosters": rosters, "schedule": schedule,
            "games": games, "remaining": remaining, "spare_name": spare_name, "transactions": []}


def add_projections(games, rosters, seed):
    """A projection for every rostered player in every game, starters and bench, as the app
    shows before kickoff. Its own generator, so no score changes: a player's projection is his
    season mean times a draw between 0.85 and 1.15, to one decimal."""
    rng = random.Random(seed)
    for g in sorted(games, key=lambda g: (g["week"], g["a"])):
        for t in (g["a"], g["b"]):
            for i, x in enumerate(g["box"][str(t)]):
                x["proj"] = round(max(1.0, rosters[t][i]["mean"] * rng.uniform(0.85, 1.15)), 1)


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
    wr = [i for i, p in enumerate(d["rosters"][win]) if p["pos"] == "WR" and p["slot"] == "WR"]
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


def tiebreak_lines(games, w, l, pf, notes, order):
    """One sentence per tied group, walking the steps of TIEBREAK in order and naming the
    results that decide each one."""
    def meetings(group):
        gs = [g for g in games if g["a"] in group and g["b"] in group]
        return sorted(gs, key=lambda g: g["week"])

    def rec_s(r):
        return f"{r[0]}{NB}{r[1]}"

    rank = order.index

    def names(group):
        return join_and(TEAMS[t][1] for t in sorted(group, key=rank))

    by_level = defaultdict(list)
    for step in notes:
        by_level[w[step[1][0]]].append(step)
    out = []
    for wins in sorted(by_level, reverse=True):
        steps = by_level[wins]
        full = steps[0][1]
        parts = []
        for kind, group, rec, placed in steps:
            gs = meetings(group)
            results = join_and(f"{TEAMS[winner_of(g)[0]][1]} beat {TEAMS[winner_of(g)[2]][1]} in Week {g['week']}"
                               for g in gs)
            where = ("the " + word(len(group))) if group == full and len(group) > 2 else names(group)
            if kind == "h2h":
                pct = lambda t: rec[t][0] / sum(rec[t]) if sum(rec[t]) else 0.5
                ranked = sorted(group, key=lambda t: (-pct(t), rank(t)))
                if len(group) == 2:
                    a, b = ranked
                    parts.append(f"{TEAMS[a][1]} is ahead of {TEAMS[b][1]} on head to head, "
                                 f"{rec_s(rec[a])} ({results})")
                    continue
                said = f"in games among {where}, " + join_and(
                    f"{TEAMS[t][1]} went {rec_s(rec[t])}" for t in ranked) + f" ({results})"
                if placed is not None:
                    parts.append(said + f", so {TEAMS[placed][1]} is placed")
                else:
                    top = [t for t in ranked if pct(t) == pct(ranked[0])]
                    parts.append(said + f", so the rule runs among {names(top)} alone")
            else:
                ranked = sorted(group, key=lambda t: -pf[t])
                if gs:
                    why = (f"{names(group)} split their games ({results})" if len(group) == 2 else
                           f"{names(group)} each went {rec_s(rec[group[0]])} against the others ({results})")
                else:
                    why = f"{names(group)} have not played each other"
                parts.append(why + ", so points for decides: " + join_and(
                    f"{TEAMS[t][1]} {fmt(pf[t])}" for t in ranked))
        lead = f"At {wins}{NB}{l[full[0]]}"
        out.append(lead + ", " + "; then ".join(parts) + ".")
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
                    tail = (f" If not, {TEAMS[t][0]} is out." if key == 0 else
                            f" If not, {TEAMS[t][0]} cannot get a bye.")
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
ROUND_NAME = {14: "First round", 15: "Semifinal", 16: "Final"}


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


def lost_finals(d):
    """The owner with the most lost finals, from the champions table, and how far ahead he is."""
    counts = {t: sum(1 for s_ in d["history"] if s_["runner_up"] == t) for t in range(N)}
    ranked = sorted(set(counts.values()), reverse=True)
    top = [t for t in range(N) if counts[t] == ranked[0]]
    assert len(top) == 1
    owner = top[0]
    wins = sum(1 for s_ in d["history"] if s_["champion"] == owner)
    assert wins == 0
    finals_any = {t: counts[t] + sum(1 for s_ in d["history"] if s_["champion"] == t) for t in range(N)}
    assert all(finals_any[t] < counts[owner] for t in range(N) if t != owner)
    return {"owner": owner, "counts": counts, "second": ranked[1], "third": ranked[2],
            "finals": [s_ for s_ in d["history"] if s_["runner_up"] == owner]}


def record_book(d):
    """Highest score, lowest score and widest final, from every game the league has played:
    every past season (regular season and playoffs) and this season so far. A record two or
    more teams share is listed once for each of them."""
    hf = history_facts(d)
    sides = [{"s": s_, "who": who, "season": yr, "week": wk, "vs": vs, "o": o}
             for s_, who, yr, wk, vs, o in hf["scores"]]
    hi = max(x["s"] for x in sides)
    lo = min(x["s"] for x in sides)
    finals = [g for g in hf["all_games"] if g["type"] == "final"]
    wide = max(abs(g["sa"] - g["sb"]) for g in finals)
    wide_rows = []
    for g in finals:
        if abs(g["sa"] - g["sb"]) == wide:
            w_, ws, l_, ls = winner_of(g)
            wide_rows.append({"s": ws, "who": w_, "season": g["season"], "week": g["week"], "vs": l_, "o": ls})
    key = lambda x: (x["season"], x["week"])
    return [("Highest score", sorted([x for x in sides if x["s"] == hi], key=key)),
            ("Lowest score", sorted([x for x in sides if x["s"] == lo], key=key)),
            ("Widest final", sorted(wide_rows, key=key))]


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


def cap(s):
    return s[:1].upper() + s[1:]


def scored_at(x):
    """A player's line in words: "Noah Stanton scored 40 at quarterback", "the Greywater defense scored 26"."""
    if x["pos"] == "DEF":
        return f"the {x['name']} defense scored {x['pts']}"
    return f"{x['name']} scored {x['pts']} at {POS_WORD[x['pos']]}"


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
            # The swap itself is told once, in the bench note above this list; here it gets a few words.
            gain, b, s = best_swap(g, lose)
            ref = "the bench note above names the players."
            if kind in ("seat", "bye"):
                what = "a playoff seat" if kind == "seat" else "a first-round bye"
                text = (f"{team_owner(win)} clinched {what} by beating {tn(lose)} {sc(ws, ls)}, though "
                        f"{on(lose)}'s bench had the points to win it; " + ref)
            elif kind == "out":
                text = (f"{on(lose)} is out after a {sc(ls, ws)} loss to {team_owner(win)}, with the points to "
                        f"win it on his bench; " + ref)
            else:
                text = (f"{on(lose)} lost {sc(ls, ws)} to {team_owner(win)} with the points to win it on his "
                        f"bench; " + ref)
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
            share = pw["pts"] / ls
            text = (f"{tn(lose)} left {gain_bench} points on the bench, the most of any team this week, "
                    f"and lost {sc(ls, ws)} to {tn(win)}, whose {POS_WORD[pw['pos']]}, {pw['name']}, scored {pw['pts']}")
            if 0.3 <= share < 0.37:
                text += f" by himself, about a third of what {on(lose)}'s whole starting lineup managed."
            else:
                text += "."
        elif shape == "blowout":
            zeros = [x for x in starters(g, lose) if x["pts"] == 0]
            if kind in ("seat", "bye"):
                what = "a playoff seat" if kind == "seat" else "a first-round bye"
                text = (f"{team_owner(win)} clinched {what} with the widest margin of the week, "
                        f"{sc(ws, ls)} over {tn(lose)}.")
            else:
                text = (f"{team_owner(win)} beat {tn(lose)} {sc(ws, ls)}, the widest margin of the week"
                        + (f", and {on(lose)} is out." if kind == "out" else "."))
            if len(zeros) >= 2:
                zs = join_and(f"{x['name']} ({x['pos']})" for x in zeros)
                text += f" {on(lose)} started {word(len(zeros))} players who scored 0 between them: {zs}."
            elif zeros:
                text += f" {on(lose)} got 0 from his {POS_WORD[zeros[0]['pos']]}, {zeros[0]['name']}."
            else:
                lp = top_scorer(g, lose)
                text += f" {on(lose)}'s best starter was {lp['name']}, with {lp['pts']}."
        elif shape == "waiver":
            tr = d["transactions"][-1]
            since = [x for gg in d["games"] if gg["week"] >= WAIVER_WEEK and str(ww) in gg["box"]
                     for x in gg["box"][str(ww)] if x["name"] == tr["claimed"]]
            picked_up = any(t_.get("claimed") == tr["dropped"] for t_ in d["transactions"])
            text = (f"Back in Week {WAIVER_WEEK}, {on(win)} claimed {tr['claimed']} off waivers and dropped "
                    f"{tr['dropped']}. {tr['claimed'].split()[0]} scored {wp['pts']} in the {sc(ws, ls)} win over "
                    f"{tn(lose)}" + (f", which ends {on(lose)}'s season." if kind == "out" else ".")
                    + f" He has {sum(x['pts'] for x in since)} points in {word(len(since))} starts since the claim")
            text += (f", and {tr['dropped'].split()[0]} is still on the waiver wire." if not picked_up else ".")
        elif shape == "held":
            lp = top_scorer(g, lose)
            text = (f"{team_owner(win)} held off {team_owner(lose)} {sc(ws, ls)}, even with {lp['pts']} "
                    f"from {lp['name']} for {on(lose)}.")
        else:  # behind
            pw = top_scorer(g, win)
            text = f"{pw['pts']} points from {pw['name']} carried {tn(win)} past {tn(lose)}, {sc(ws, ls)}."
        lines[i] = (shape, text)
    return assigned, lines, lineup_story


# ---------------------------------------------------------------- the app's weekly cards (rubric P11)
# The free app's weekly report shows these cards. Each one is worked out here from the box
# scores, and recheck_awards works every one out again a second way for the self-test.
def team_score(g, t):
    return g["sa"] if g["a"] == t else g["sb"]


def opp_of(g, t):
    return g["b"] if g["a"] == t else g["a"]


def tenths(v):
    return round(v * 10)


def team_proj10(g, t):
    """A team's projection, in tenths of a point: the sum of its starters' projections."""
    return sum(tenths(x["proj"]) for x in starters(g, t))


def max_lineup(box):
    """The most points a roster could have started under the league's lineup (LINEUP): the best
    player at each fixed slot by position, then the best running back, receiver or tight end left
    for FLEX. Filling the fixed slots first is safe because FLEX takes any of those players."""
    left = sorted(box, key=lambda x: (-x["pts"], x["name"]))
    picks = []
    for slot in LINEUP:
        x = next(x for x in left if (x["pos"] in FLEX_OK if slot == "FLEX" else x["pos"] == slot))
        left.remove(x)
        picks.append((slot, x))
    return sum(x["pts"] for _, x in picks), picks


def legal_lineup(players):
    """True when these players can fill LINEUP: one QB, one K, one DEF, at least two RB, two WR
    and one TE, and the one player left over is a RB, WR or TE for FLEX."""
    c = Counter(x["pos"] for x in players)
    return (len(players) == len(LINEUP) and c["QB"] == 1 and c["K"] == 1 and c["DEF"] == 1
            and c["RB"] >= 2 and c["WR"] >= 2 and c["TE"] >= 1)


def brute_max(box):
    """max_lineup the slow way, for the self-test: every set of nine players on the roster."""
    return max(sum(x["pts"] for x in combo) for combo in itertools.combinations(box, len(LINEUP))
               if legal_lineup(combo))


def lead(rows, key):
    if not rows:
        return []
    top = max(key(r) for r in rows)
    return [r for r in rows if key(r) == top]


def week_awards(games):
    rows, players = [], []
    for g in games:
        for t in (g["a"], g["b"]):
            o = opp_of(g, t)
            s = team_score(g, t)
            mx, picks = max_lineup(g["box"][str(t)])
            p10 = team_proj10(g, t)
            won = winner_of(g)[0] == t
            rows.append({"team": t, "opp": o, "score": s, "opp_score": team_score(g, o), "won": won,
                         "proj10": p10, "max": mx, "pct": Fraction(s, mx), "diff10": s * 10 - p10,
                         "game": g, "picks": picks})
            for x in g["box"][str(t)]:
                players.append({"x": x, "team": t, "opp": o, "won": won, "starter": bool(x["slot"]),
                                "share": Fraction(x["pts"], s), "game": g})

    def by_pos(starter):
        out = {}
        for pos in POS_ORDER:
            pool = [p for p in players if p["starter"] == starter and p["x"]["pos"] == pos]
            if not pool:
                out[pos] = None
                continue
            top = max(p["x"]["pts"] for p in pool)
            # the league's tie rule for player awards: the player whose team won, then the one
            # whose points were the bigger share of his team's score
            tied = sorted((p for p in pool if p["x"]["pts"] == top),
                          key=lambda p: (not p["won"], -p["share"], p["x"]["name"]))
            out[pos] = {"pick": tied[0], "tied": tied}
        return out

    return {"rows": rows, "players": by_pos(True), "bench": by_pos(False),
            "best_team": lead(rows, lambda r: r["score"]), "worst_team": lead(rows, lambda r: -r["score"]),
            "best_manager": lead(rows, lambda r: r["pct"]), "worst_manager": lead(rows, lambda r: -r["pct"]),
            "high_loss": lead([r for r in rows if not r["won"]], lambda r: r["score"]),
            "low_win": lead([r for r in rows if r["won"]], lambda r: -r["score"]),
            "over": lead(rows, lambda r: r["diff10"]), "under": lead(rows, lambda r: -r["diff10"]),
            "performance": sorted(rows, key=lambda r: (-r["pct"], -r["score"], r["team"]))}


def recheck_awards(games):
    """Every card again, a second way, for the self-test: team scores summed from the starters'
    slot flags, the maximum by brute force over every legal lineup, plain loops throughout.
    Returns {award: (the names that share the top, the value as the page prints it)}."""
    teams, pl = {}, []
    for g in games:
        for t, o in ((g["a"], g["b"]), (g["b"], g["a"])):
            box = g["box"][str(t)]
            score = sum(x["pts"] for x in box if x["slot"])
            opp = sum(x["pts"] for x in g["box"][str(o)] if x["slot"])
            proj = sum(round(x["proj"] * 10) for x in box if x["slot"])
            teams[tn(t)] = {"score": score, "won": score > opp, "diff": score * 10 - proj, "max": brute_max(box)}
            pl += [(x, score > opp) for x in box]
    out = {}

    def top(pool, f, show):
        if not pool:
            return
        best = max(f(v) for v in pool.values())
        return sorted(k for k, v in pool.items() if f(v) == best), show(best)

    out["best-team"] = top(teams, lambda v: v["score"], str)
    out["worst-team"] = top(teams, lambda v: -v["score"], lambda b: str(-b))
    out["high-loss"] = top({k: v for k, v in teams.items() if not v["won"]}, lambda v: v["score"], str)
    out["low-win"] = top({k: v for k, v in teams.items() if v["won"]}, lambda v: -v["score"], lambda b: str(-b))
    out["over"] = top(teams, lambda v: v["diff"], lambda b: f"{b / 10:.1f}")
    out["under"] = top(teams, lambda v: -v["diff"], lambda b: f"{-b / 10:.1f}")
    out["best-manager"] = top(teams, lambda v: Fraction(v["score"], v["max"]), lambda b: pct_s(b))
    out["worst-manager"] = top(teams, lambda v: -Fraction(v["score"], v["max"]), lambda b: pct_s(-b))
    for pos in POS_ORDER:
        for kind, starter in (("player", True), ("bench", False)):
            pool = {x["name"]: x["pts"] for x, _ in pl if bool(x["slot"]) == starter and x["pos"] == pos}
            r = top(pool, lambda v: v, str)
            if r:
                out[f"{kind}-{pos}"] = r
    out["performance"] = [k for k, v in sorted(teams.items(), key=lambda kv: (-Fraction(kv[1]["score"], kv[1]["max"]),
                                                                          -kv[1]["score"], [x[0] for x in TEAMS].index(kv[0])))]
    return out


def pct_s(fr):
    return "100" if fr == 1 else f"{float(fr) * 100:.1f}"


def proj_s(p10):
    return f"{p10 / 10:.1f}"


# ---------------------------------------------------------------- art (rubric P12)
# Original art for the made-up league, drawn as SVG in the paper's own tokens (league.css):
# ink is currentColor, the accent and paper come from var(--accent) and var(--paper), so light
# and dark mode follow the page. No typed colors, no gradients, no glows, no photos.
def star_points(cx, cy, r_out, r_in, n=5):
    pts = []
    for i in range(2 * n):
        r = r_out if i % 2 == 0 else r_in
        ang = math.radians(-90 + i * 180 / n)
        pts.append((round(cx + r * math.cos(ang), 2), round(cy + r * math.sin(ang), 2)))
    return pts


def poly_d(pts):
    return "M" + " L".join(f"{x} {y}" for x, y in pts) + " Z"


INK = 'fill="currentColor"'
ACC = 'style="fill:var(--accent)"'
ACC_S = 'style="stroke:var(--accent)"'
_STAR = poly_d(star_points(16, 20.5, 5.5, 2.3))
_STAR_SMALL = poly_d(star_points(25, 6.5, 4.2, 1.8))
# One mark per team, each on a 32 x 32 grid, told apart by shape first and color second.
MARKS = {
    # Fourth and Forever: four tally marks in a frame
    0: '<rect x="3.5" y="3.5" width="25" height="25" rx="3" fill="none" stroke="currentColor" stroke-width="3"/>'
       + "".join(f'<rect x="{x}" y="9" width="3" height="14" rx="1" {ACC}/>' for x in (8.5, 13, 17.5, 22)),
    # Lake Effect: three waves, the lowest in the accent
    1: "".join(f'<path d="M3 {y} q3.25 -4.5 6.5 0 t6.5 0 t6.5 0 t6.5 0" fill="none" stroke-width="3" '
               f'stroke-linecap="round" ' + ('stroke="currentColor"' if i < 2 else ACC_S) + "/>"
               for i, y in enumerate((9, 16.5, 24))),
    # Kickers Matter: a ball on a tee
    2: f'<path d="M9 29.5 L16 20.5 L23 29.5 Z" {ACC}/>'
       '<ellipse cx="16" cy="11" rx="10.5" ry="6" transform="rotate(-30 16 11)" fill="currentColor"/>',
    # Garbage Time All-Stars: a can with a star cut out of it
    3: f'<rect x="5" y="6.5" width="22" height="3.5" rx="1" {INK}/>'
       '<rect x="12.5" y="2.5" width="7" height="4" rx="1" fill="none" stroke="currentColor" stroke-width="2"/>'
       f'<path fill-rule="evenodd" {INK} d="M7.5 12 H24.5 L22.5 29.5 H9.5 Z {_STAR}"/>',
    # The Handoff: two arrows passing
    4: f'<path d="M3 7 H19 V3 L27.5 9 L19 15 V11 H3 Z" {INK}/>'
       f'<path d="M29 21 H13 V17 L4.5 23 L13 29 V25 H29 Z" {ACC}/>',
    # Prevent Defense: a shield with two bars cut out
    5: f'<path fill-rule="evenodd" {INK} d="M16 2.5 L28 6.5 V15 C28 22 22.5 27 16 30 C9.5 27 4 22 4 15 V6.5 Z '
       'M9 11 H23 V14 H9 Z M9 17.5 H23 V20.5 H9 Z"/>',
    # Two-Minute Drill: a stopwatch, its first sixth in the accent
    6: '<circle cx="16" cy="18.5" r="11" fill="none" stroke="currentColor" stroke-width="3"/>'
       f'<rect x="12.5" y="1.5" width="7" height="3.5" rx="1" {INK}/><rect x="15" y="4" width="2" height="4" {INK}/>'
       f'<path d="M16 18.5 L16 10 A8.5 8.5 0 0 1 23.36 14.25 Z" {ACC}/>',
    # Practice Squad Heroes: a training cone on its base
    7: f'<path d="M12 3 H20 L21.9 10.5 H10.1 Z" {ACC}/><path d="M9.4 13.5 H22.6 L24 19 H8 Z" {ACC}/>'
       f'<path d="M7.3 21.5 H24.7 L25.8 25.5 H6.2 Z" {ACC}/><rect x="3" y="26.5" width="26" height="3" rx="1" {INK}/>',
    # Bye Week Bandits: a mask with eye holes
    8: f'<path fill-rule="evenodd" {INK} d="M1.5 10 Q16 3 30.5 10 V21 Q23 25 16 20.5 Q9 25 1.5 21 Z '
       'M5 14.8 a5 3.6 0 1 0 10 0 a5 3.6 0 1 0 -10 0 Z M17 14.8 a5 3.6 0 1 0 10 0 a5 3.6 0 1 0 -10 0 Z"/>'
       f'<path d="M16 24 V30" fill="none" stroke-width="3" stroke-linecap="round" {ACC_S}/>',
    # Punt Return Club: a U-turn arrow
    9: '<path d="M8 29 V14 A8 8 0 0 1 24 14 V20" fill="none" stroke="currentColor" stroke-width="3.5"/>'
       f'<path d="M18 19 L24 28.5 L30 19 Z" {ACC}/>',
    # The Commissioner's Nephew: a gavel over its block
    10: f'<g transform="rotate(-40 17 13)"><rect x="7" y="2.5" width="20" height="9" rx="1.5" {INK}/>'
        f'<rect x="15" y="11" width="4" height="16" rx="1" {INK}/></g>'
        f'<rect x="2" y="25" width="17" height="4.5" rx="1" {ACC}/>',
    # Waiver Wire Wizards: a wizard's hat and a star
    11: f'<path d="M14 3 L23.5 25 H6 Z" {INK}/><rect x="2.5" y="24" width="25" height="4.5" rx="2" {INK}/>'
        f'<path d="{_STAR_SMALL}" {ACC}/>',
}
MARK_IDEA = ["four tally marks in a frame", "three waves", "a ball on a tee", "a can with a star cut out",
             "two arrows passing", "a shield with two bars", "a stopwatch", "a training cone",
             "a mask", "a U-turn arrow", "a gavel over its block", "a wizard's hat and a star"]


def marks_sprite():
    return ('<svg class="sprite" width="0" height="0" aria-hidden="true" focusable="false">'
            + "".join(f'<symbol id="mk{t}" viewBox="0 0 32 32">{MARKS[t]}</symbol>' for t in range(N)) + "</svg>")


def mark(t, size=32, label=False):
    a11y = (f'role="img" aria-label="{esc(tn(t))} team mark: {MARK_IDEA[t]}"' if label else 'aria-hidden="true"')
    return f'<svg class="mk" width="{size}" height="{size}" viewBox="0 0 32 32" {a11y}><use href="#mk{t}"/></svg>'


_chart_ids = itertools.count(1)


def svg_head(title, desc, height, cls="chart"):
    i = next(_chart_ids)
    return (f'<svg class="{cls}" width="100%" height="{height}" role="img" aria-labelledby="g{i}t g{i}d">'
            f'<title id="g{i}t">{esc(title)}</title><desc id="g{i}d">{esc(desc)}</desc>')


def bar_chart(items, title, desc):
    """Horizontal bars with a label above each bar. x is in percent and y in pixels, so the text
    stays at its real size at every width. An item is a bar (label, value, frac, tip, and
    optional tick, alt, data) or a heading row (head) or a rule row (rule)."""
    y = 0
    body = []
    for it in items:
        if "head" in it:
            body.append(f'<text x="0" y="{y + 20}" class="ch">{esc(it["head"])}</text>')
            y += 28
            continue
        if "rule" in it:
            body.append(f'<line x1="0" x2="100%" y1="{y + 8}" y2="{y + 8}" class="cut"/>'
                        f'<text x="0" y="{y + 28}" class="cm">{esc(it["rule"])}</text>')
            y += 40
            continue
        data = "".join(f' data-{k}="{esc(v)}"' for k, v in it.get("data", {}).items())
        tick = ""
        if it.get("tick") is not None:
            tick = (f'<line x1="{100 * it["tick"]:.2f}%" x2="{100 * it["tick"]:.2f}%" y1="{y + 21}" y2="{y + 39}" '
                    f'class="tick"/>')
        body.append(f'<g{data}><title>{esc(it["tip"])}</title>'
                    f'<text x="0" y="{y + 16}" class="cl">{esc(it["label"])}</text>'
                    f'<text x="100%" y="{y + 16}" class="cv" text-anchor="end">{esc(it["value"])}</text>'
                    f'<rect x="0" y="{y + 24}" width="100%" height="12" rx="4" class="track"/>'
                    f'<rect x="0" y="{y + 24}" width="{100 * it["frac"]:.2f}%" height="12" rx="4" '
                    f'class="bar{" alt" if it.get("alt") else ""}"/>{tick}</g>')
        y += 48
    return svg_head(title, desc, y + 4) + "".join(body) + "</svg>"


END_GAP = 24  # px between end labels on a line chart


def line_chart(series, n_weeks, title, desc, lo, hi, step):
    """Weekly scores as lines. series: [(label, values, style)], style "a" (ink, circles),
    "b" (accent, dashed, squares) or "avg" (muted, dotted, no markers)."""
    H, top, bot = 256, 12, 224
    xl, xr = 10, 80
    X = lambda w: xl + (w - 1) * (xr - xl) / (n_weeks - 1)
    Y = lambda v: bot - (v - lo) / (hi - lo) * (bot - top)
    out = [svg_head(title, desc, H)]
    for v in range(lo, hi + 1, step):
        out.append(f'<line x1="{xl}%" x2="{xr}%" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="grid"/>'
                   f'<text x="{xl - 2}%" y="{Y(v) + 5:.1f}" text-anchor="end" class="ax">{v}</text>')
    for w in range(1, n_weeks + 1):
        out.append(f'<text x="{X(w):.2f}%" y="{H - 8}" text-anchor="middle" class="ax">{w}</text>')
    ends = []
    for label, vals, style in series:
        cls = {"a": "ln", "b": "ln alt", "avg": "ln avg"}[style]
        for w in range(1, len(vals)):
            out.append(f'<line x1="{X(w):.2f}%" y1="{Y(vals[w - 1]):.1f}" x2="{X(w + 1):.2f}%" y2="{Y(vals[w]):.1f}" class="{cls}"/>')
        for w, v in enumerate(vals, 1):
            tip = f"<title>{esc(label)}, Week {w}: {v:g}</title>"
            if style == "a":
                out.append(f'<circle cx="{X(w):.2f}%" cy="{Y(v):.1f}" r="4.5" class="pt">{tip}</circle>')
            elif style == "b":
                out.append(f'<rect x="{X(w):.2f}%" y="{Y(v) - 4.5:.1f}" width="9" height="9" transform="translate(-4.5 0)" class="pt alt">{tip}</rect>')
        ends.append([Y(vals[-1]), label, Y(vals[-1])])
    # End labels never touch: each sits at least END_GAP below the one above it (a 15px label with
    # an accent above and a descender below is about 19px tall), pushed down and then, if that runs
    # past the plot, back up. A label moved off its line's end gets a short leader line to it.
    ends.sort()
    for i in range(1, len(ends)):
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + END_GAP)
    if ends and ends[-1][0] > bot:
        ends[-1][0] = bot
        for i in range(len(ends) - 2, -1, -1):
            ends[i][0] = min(ends[i][0], ends[i + 1][0] - END_GAP)
    for yv, label, y0 in ends:
        if abs(yv - y0) > 1:
            out.append(f'<line x1="{xr + 0.6:.1f}%" y1="{y0:.1f}" x2="{xr + 1.6:.1f}%" y2="{yv:.1f}" class="lead"/>')
        out.append(f'<text x="{xr + 2}%" y="{yv + 5:.1f}" class="cl end">{esc(label)}</text>')
    out.append("</svg>")
    return "".join(out)


def poster(sim, d, card=False):
    """The championship poster for the sample's simulated final: the champion's mark, the score,
    and his road through the bracket drawn to scale."""
    champ, runner = sim["champion"], sim["runner_up"]
    seeds = sim["seeds"]
    road = [g for g in sim["games"] if champ in (g["a"], g["b"])]
    final = road[-1]
    cs, rs = team_score(final, champ), team_score(final, runner)
    scale = max(max(g["sa"], g["sb"]) for g in road)
    rows = []
    y = 600
    if seeds.index(champ) < BYES:
        rows.append(("First round", "Bye as the No. %d seed" % (seeds.index(champ) + 1), None, None))
    for g in road:
        o = opp_of(g, champ)
        rows.append((ROUND_NAME[g["week"]], f"Beat {tn(o)}", (team_score(g, champ), team_score(g, o)), o))
    body = [f'<line x1="48" x2="552" y1="{y - 36}" y2="{y - 36}" class="pl"/>']
    for name_, what, sc_, o in rows:
        body.append(f'<text x="48" y="{y}" class="ps"><tspan font-weight="700">{esc(name_)}</tspan>  {esc(what)}</text>')
        if sc_:
            for k, (v, cl, who) in enumerate(((sc_[0], "pbar", on(champ)), (sc_[1], "pbar o", on(o)))):
                yy = y + 16 + k * 30
                body.append(f'<rect x="48" y="{yy}" width="{380 * v / scale:.1f}" height="16" rx="4" class="{cl}"/>'
                            f'<text x="{58 + 380 * v / scale:.1f}" y="{yy + 15}" class="pn">{v} {esc(who)}</text>')
            y += 112
        else:
            y += 56
    if card:  # the share card shows the poster's top: the mark, the name and the final's score
        body, y = [], 536
    name = tn(champ)
    fs = 52 if len(name) <= 16 else 40
    desc = (f"Poster: {name}, {on(champ)}'s team, wins the made-up Harbor Twelve's {SEASON} final over {tn(runner)}, "
            f"{cs} to {rs}. " + " ".join(f"{a}: {b}" + (f", {c[0]} to {c[1]}" if c else "") + "." for a, b, c, _ in rows))
    h = y + 40
    return (f'<svg class="poster" viewBox="0 0 600 {h}" role="img" aria-labelledby="pst psd">'
            f'<title id="pst">{esc(LEAGUE)} {SEASON} champion: {esc(name)}</title><desc id="psd">{esc(desc)}</desc>'
            f'<rect x="6" y="6" width="588" height="{h - 12}" rx="4" class="pf"/>'
            f'<rect x="16" y="16" width="568" height="{h - 32}" rx="2" class="pl"/>'
            f'<text x="300" y="72" text-anchor="middle" class="pk">{esc(LEAGUE.upper())}</text>'
            f'<text x="300" y="128" text-anchor="middle" class="pt1">{SEASON} Champion</text>'
            f'<svg x="210" y="152" width="180" height="180" viewBox="0 0 32 32" class="pmk"><use href="#mk{champ}"/></svg>'
            f'<text x="300" y="392" text-anchor="middle" class="pt2" style="font-size:{fs}px">{esc(name)}</text>'
            f'<text x="300" y="430" text-anchor="middle" class="ps">{esc(on(champ))}\'s team</text>'
            f'<text x="300" y="490" text-anchor="middle" class="pt3">{cs}{NB}{rs}</text>'
            + (f'<text x="300" y="540" text-anchor="middle" class="ps">over {esc(tn(runner))} in the final</text>' if card else
               f'<text x="300" y="518" text-anchor="middle" class="ps">over {esc(tn(runner))} in the Week 16 final</text>')
            + "".join(body)
            + ("" if card else f'<text x="300" y="{h - 44}" text-anchor="middle" class="pm">Made-up sample league, simulated</text>')
            + "</svg>")


# ---------------------------------------------------------------- the privacy graphic
# Facts from packet field 9 only: what is kept if you say you're in, what these pages never
# have, and the deletion within 30 days after the test ends (sooner if you ask).
PRIV_KEPT = ["Your name", "How you reached us", "Your reply", "Your league ID"]
PRIV_NEVER = ["Forms", "Cookies", "Tracking", "Sold or shared"]


def privacy_graphic():
    """Two columns, kept and never, then the 30 days after the test ends on a line. x is in percent
    and y in pixels, as in bar_chart, so the text keeps its size at every width."""
    col2 = 61
    body = [f'<text x="0" y="16" class="ch">Kept if you\'re in</text>',
            f'<text x="{col2}%" y="16" class="ch">Never</text>']
    for i, (k, n) in enumerate(zip(PRIV_KEPT, PRIV_NEVER)):
        y = 44 + 26 * i
        body.append(f'<rect x="0" y="{y - 11}" width="11" height="11" rx="2" class="bar"/>'
                    f'<text x="16" y="{y}" class="cl">{esc(k)}</text>')
        body.append(f'<rect x="{col2}%" y="{y - 10}" width="9" height="9" rx="1" class="no"/>'
                    f'<text x="{col2}%" dx="16" y="{y}" class="cl">{esc(n)}</text>')
    t = 44 + 26 * 3 + 40
    body.append(f'<text x="0" y="{t}" class="ch">After the test ends</text>'
                f'<rect x="0" y="{t + 12}" width="100%" height="12" rx="4" class="track"/>'
                f'<rect x="0" y="{t + 12}" width="100%" height="12" rx="4" class="bar alt"/>'
                f'<line x1="0" x2="0" y1="{t + 6}" y2="{t + 30}" class="tick"/>'
                f'<line x1="100%" x2="100%" y1="{t + 6}" y2="{t + 30}" class="tick"/>'
                f'<text x="0" y="{t + 50}" class="cl">Test ends</text>'
                f'<text x="100%" y="{t + 50}" text-anchor="end" class="cl">Deleted by day 30</text>'
                f'<text x="0" y="{t + 74}" class="cm">Sooner if you ask.</text>')
    desc = ("If you tell us you're in, we keep your name, how you reached us, your reply and your league ID. "
            "These pages never have forms, cookies or tracking, and we do not sell or share what we keep. "
            "We delete it within 30 days after the test ends, or sooner if you ask. The host, GitHub Pages, "
            "keeps standard visitor logs, such as IP addresses, for security.")
    return svg_head("What the League Desk test keeps, and for how long", desc, t + 82) + "".join(body) + "</svg>"


# ---------------------------------------------------------------- the bench note
def bench_flips(aw):
    """Every bench player who, swapped in for one starter, would have turned his team's loss into a
    win or a tie. A swap counts when the nine left still make a legal lineup (the others may move
    between slots, as the app allows). For each, the starter whose swap adds the most (the
    lowest-scoring one he could replace). Sorted by the margin of the loss, then by name."""
    out = []
    for r in aw["rows"]:
        if r["won"]:
            continue
        margin = r["opp_score"] - r["score"]
        box = r["game"]["box"][str(r["team"])]
        st = [x for x in box if x["slot"]]
        for b in (x for x in box if not x["slot"]):
            can = [s for s in st if legal_lineup([x for x in st if x is not s] + [b])]
            if not can:
                continue
            s = min(can, key=lambda x: (x["pts"], x["name"]))
            gain = b["pts"] - s["pts"]
            if gain >= margin:
                out.append({"bench": b, "starter": s, "team": r["team"], "opp": r["opp"], "margin": margin,
                            "gain": gain, "by": gain - margin})
    return sorted(out, key=lambda f: (f["margin"], -f["gain"], f["bench"]["name"]))


def bench_note(aw, unit):
    """Marlowe's bench note, every claim worked out from the box scores. The bench players who
    would have changed a result are grouped by team and by the starter they would replace: a
    group of two or more gets one line ("Four of Ramon's bench players outscored Brett Abbott's 7,
    and any one of them would have won it: ..."), a single swap gets its own short line. The
    benchwarmers on the card are mentioned only when no line names them."""
    flips = bench_flips(aw)
    if not flips:
        return f"No bench player would have changed a result {unit}."
    groups = {}
    for f in flips:  # flips come sorted by the margin of the loss, so the closest loss leads
        groups.setdefault((f["team"], f["starter"]["name"]), []).append(f)
    lines = []
    for (team, _), fs in groups.items():
        s = fs[0]["starter"]
        if len(fs) == 1:
            f = fs[0]
            b = f["bench"]
            res = f"wins it for {on(team)} by {word(f['by'])}" if f["by"] else f"ties it for {on(team)}"
            lines.append(f"{b['name']} ({b['pts']}) in for {s['name']} ({s['pts']}) {res}.")
            continue
        won = [f for f in fs if f["by"]]
        res = "won it" if len(won) == len(fs) else ("tied it" if not won else "won or tied it")
        lines.append(f"{word(len(fs)).capitalize()} of {on(team)}'s bench players outscored {s['name']}'s "
                     f"{s['pts']}, and any one of them would have {res}: "
                     + join_and(f"{f['bench']['name']} ({f['bench']['pts']})" for f in fs) + ".")
    carded = [p["x"]["name"] for pos in POS_ORDER if aw["bench"][pos] for p in aw["bench"][pos]["tied"]]
    named = {f["bench"]["name"] for f in flips}
    lead_ = []
    if carded and not named & set(carded):
        lead_ = [BENCH_LEAD_NONE]
    return " ".join(lead_ + lines)


# ---------------------------------------------------------------- the cards, as the paper prints them
def card_says(aw, pool, scope, season_aws=None):
    """Marlowe's line beside each card, each one worked out from the data. pool is every score
    the card is measured against (this season's weeks, or every playoff game since the start);
    scope names it."""
    rows = aw["rows"]
    others = len(rows) - 1
    say = {}
    b, w_ = aw["best_team"][0], aw["worst_team"][0]
    higher = sum(1 for s in pool if s > b["score"])
    own_best = season_aws and max(r["score"] for a_ in season_aws for r in a_["rows"] if r["team"] == b["team"]) == b["score"]
    if higher and own_best:
        say["teams"] = f"{b['score']} is {on(b['team'])}'s best score of the season."
    elif higher == 0:
        say["teams"] = f"{b['score']} is the most any team has scored {scope['in_one']} {scope['span']}."
    else:
        say["teams"] = (f"{word(higher).capitalize()} {scope.get('kind', '')}{plural(higher, 'score')} {scope['span']} "
                        f"{'has' if higher == 1 else 'have'} been higher than {on(b['team'])}'s {b['score']}.")
    if season_aws:
        own = [r["score"] for a_ in season_aws for r in a_["rows"] if r["team"] == w_["team"]]
        if min(own) == w_["score"]:
            say["teams"] += f" {w_['score']} is {on(w_['team'])}'s lowest of the season."
    wm = aw["worst_manager"][0]
    gap = wm["max"] - wm["score"]
    if not wm["won"] and wm["max"] > wm["opp_score"]:
        m_ = (f"{on(wm['team'])} left {gap} points out of his lineup; his best one scored {wm['max']}, "
              f"enough to beat {on(wm['opp'])}'s {wm['opp_score']}.")
    elif not wm["won"]:
        m_ = f"{on(wm['team'])} left {gap} points out of his lineup, and his best one would still have lost."
    else:
        m_ = f"{on(wm['team'])} left {gap} points out of his lineup and won anyway."
    perfect = [r for r in rows if r["pct"] == 1]
    if perfect:
        m_ = (join_and(on(r["team"]) for r in perfect) + f" started the best lineup {'his' if len(perfect) == 1 else 'their'} "
              f"{'roster' if len(perfect) == 1 else 'rosters'} allowed. " + m_)
    say["managers"] = m_
    hl, lw = aw["high_loss"][0], aw["low_win"][0]
    beat = sum(1 for r in rows if r is not hl and r["score"] < hl["score"])
    lost = sum(1 for r in rows if r is not lw and r["score"] > lw["score"])
    say["close"] = (f"{on(hl['team'])}'s {hl['score']} would have beaten {word(beat)} of the other {word(others)} teams "
                    f"{scope['unit']}; {on(lw['team'])}'s {lw['score']} would have lost to {word(lost)} of them.")
    ov, un = aw["over"][0], aw["under"][0]
    sx = lambda r: starters(r["game"], r["team"])
    po = max(sx(ov), key=lambda x: (tenths(x["pts"]) - tenths(x["proj"]), x["name"]))
    pu = min(sx(un), key=lambda x: (tenths(x["pts"]) - tenths(x["proj"]), x["name"]))
    nm = lambda x: f"the {x['name']} defense" if x["pos"] == "DEF" else x["name"]
    say["proj"] = (f"{cap(nm(po))} did the most for {on(ov['team'])}, {po['pts']} against a projection of {po['proj']:.1f}. "
                   f"For {on(un['team'])}, {nm(pu)} scored {pu['pts']} against {pu['proj']:.1f}.")
    bits = []
    for pos in POS_ORDER:
        c = aw["players"][pos]
        if c and len(c["tied"]) > 1:
            bits.append(f"{join_and(p['x']['name'] for p in c['tied'])} each scored {c['pick']['x']['pts']} at "
                        f"{POS_WORD[pos]}; the league's rule gives a tie to the player whose team won, then to the "
                        f"one whose points were the bigger share of his team's score, so the card goes to "
                        f"{c['pick']['x']['name'].split()[0]}.")
    if season_aws:
        led = []
        for pos in POS_ORDER:
            c = aw["players"][pos]
            n_ = sum(1 for a_ in season_aws if a_["players"][pos] and
                     any(p["x"]["name"] == c["pick"]["x"]["name"] for p in a_["players"][pos]["tied"]))
            led.append((n_, pos, c["pick"]["x"]))
        n_, pos, x = max(led, key=lambda z: (z[0], -POS_ORDER.index(z[1])))
        if n_ >= 2:
            who = f"The {x['name']} defense has" if pos == "DEF" else f"{x['name'].split()[0]} has"
            bits.append(f"{who} led the league at {POS_WORD[pos]} in {word(n_)} of the {word(len(season_aws))} weeks.")
    say["players"] = " ".join(bits) or None
    say["bench"] = bench_note(aw, scope["unit"])
    tot_s, tot_m = sum(r["score"] for r in rows), sum(r["max"] for r in rows)
    say["perf"] = (f"Together the {word(len(rows))} teams started {pct_s(Fraction(tot_s, tot_m))}% of the points "
                   f"their rosters had: {fmt(tot_s)} of {fmt(tot_m)}.")
    return say


def say_p(text):
    return f'<p class="say"><b>Marlowe:</b> {esc(text)}</p>' if text else ""


def cards_html(aw, say, label, period="week"):
    def block(award, tag, lst, value, num, sub):
        who = "|".join(tn(r["team"]) for r in lst)
        rows = "".join(
            f'<div class="row">{mark(r["team"])}<p class="who"><span class="tag">{tag}</span><br>{esc(tn(r["team"]))}'
            f'<br><span class="byline">{esc(on(r["team"]))}</span></p><p class="num">{num(r)}</p></div>'
            f'<p class="sub">{esc(sub(r))}</p>' for r in lst)
        return f'<div class="aw" data-award="{award}" data-who="{esc(who)}" data-value="{value(lst[0])}">{rows}</div>'

    res = lambda r: (f"Beat {tn(r['opp'])} {sc(r['score'], r['opp_score'])}" if r["won"]
                     else f"Lost to {tn(r['opp'])} {sc(r['score'], r['opp_score'])}")
    sc_v = lambda r: str(r["score"])
    pct_v = lambda r: pct_s(r["pct"])
    dif_v = lambda r: f"{r['diff10'] / 10:.1f}"
    teams = (block("best-team", "Best team", aw["best_team"], sc_v, sc_v, lambda r: f"Projected {proj_s(r['proj10'])}. {res(r)}.")
             + block("worst-team", "Worst team", aw["worst_team"], sc_v, sc_v, lambda r: f"Projected {proj_s(r['proj10'])}. {res(r)}."))
    mgrs = (block("best-manager", "Best manager", aw["best_manager"], pct_v, lambda r: pct_s(r["pct"]) + "%",
                  lambda r: f"{r['score']} of a possible {r['max']}.")
            + block("worst-manager", "Worst manager", aw["worst_manager"], pct_v, lambda r: pct_s(r["pct"]) + "%",
                    lambda r: f"{r['score']} of a possible {r['max']}."))
    close = (block("high-loss", "Highest in a loss", aw["high_loss"], sc_v, sc_v, lambda r: res(r) + ".")
             + block("low-win", "Lowest in a win", aw["low_win"], sc_v, sc_v, lambda r: res(r) + "."))
    proj = (block("over", "Overachiever", aw["over"], dif_v, lambda r: f"+{r['diff10'] / 10:.1f}",
                  lambda r: f"{r['score']} against a projection of {proj_s(r['proj10'])}.")
            + block("under", "Underachiever", aw["under"], dif_v, lambda r: f"{r['diff10'] / 10:.1f}".replace("-", "−"),
                    lambda r: f"{r['score']} against a projection of {proj_s(r['proj10'])}."))

    def tile(pos):
        c = aw["players"][pos]
        p = c["pick"]
        x = p["x"]
        nm = f"{x['name']} defense" if pos == "DEF" else x["name"]
        return (f'<div class="pc" data-award="player-{pos}" data-who="{esc(x["name"])}" data-value="{x["pts"]}">'
                f'<div class="tile">{mark(p["team"], 56, label=True)}<p class="pos"><b>{pos}</b>'
                f'<span>{POS_WORD[pos]}</span></p></div>'
                f'<p class="pn">{esc(nm)}</p><p class="num">{x["pts"]}</p>'
                f'<p class="sub">{esc(tn(p["team"]))} vs {esc(tn(p["opp"]))}. Projected {x["proj"]:.1f}.</p></div>')

    bench = []
    for pos in POS_ORDER:
        c = aw["bench"][pos]
        if not c:
            continue
        p = c["pick"]
        also = ""
        if len(c["tied"]) > 1:
            also = " Tied with " + join_and(f"{q['x']['name']} ({on(q['team'])})" for q in c["tied"][1:]) + "."
        bench.append(f'<li data-award="bench-{pos}" data-who="{esc(p["x"]["name"])}" data-value="{p["x"]["pts"]}">'
                     f'<b>{pos}</b> {esc(p["x"]["name"])}, {p["x"]["pts"]}, on {esc(on(p["team"]))}\'s bench '
                     f'(projected {p["x"]["proj"]:.1f}).{esc(also)}</li>')
    missing = [pos for pos in POS_ORDER if not aw["bench"][pos]]
    if missing:
        bench.append(f'<li><b>{" and ".join(missing)}</b> No team carries a bench '
                     f'{join_and([POS_WORD[p_] for p_ in missing], "or")}.</li>')
    perf = aw["performance"]
    chart = bar_chart(
        [{"label": f"{i}. {tn(r['team'])}", "value": pct_s(r["pct"]) + "%", "frac": float(r["pct"]),
          "tip": f"{tn(r['team'])}: {r['score']} of a possible {r['max']}",
          "data": {"team": tn(r["team"]), "value": pct_s(r["pct"])}} for i, r in enumerate(perf, 1)],
        f"Team performance, {label}", f"Each team's points as a share of the most its roster could have started, "
        f"highest first. Bar length is the share; the full width is 100 percent. " + " ".join(
            f"{tn(r['team'])} {pct_s(r['pct'])} percent, {r['score']} of {r['max']}." for r in perf))
    return f"""<div class="cards">
<article class="card"><h3>Best and worst team</h3>{teams}{say_p(say["teams"])}</article>
<article class="card"><h3>Best and worst manager</h3>{mgrs}<p class="byline">Points scored as a share of the best lineup each roster could have started.</p>{say_p(say["managers"])}</article>
<article class="card"><h3>Highest in a loss, lowest in a win</h3>{close}{say_p(say["close"])}</article>
<article class="card"><h3>Overachiever and underachiever</h3>{proj}<p class="byline">Points scored against the starters' projection.</p>{say_p(say["proj"])}</article>
</div>
<h3>Players of the {period}</h3>
<p class="byline">The top-scoring starter at each position.</p>
<div class="pcs">{''.join(tile(pos) for pos in POS_ORDER)}</div>
{say_p(say["players"])}
<h3>Benchwarmers of the {period}</h3>
<p class="byline">The most points left on a bench at each position.</p>
<ul class="bench">{''.join(bench)}</ul>
{say_p(say["bench"])}
<h3>Team performance</h3>
<p class="byline">Each team's points as a share of its best possible lineup. The full bar is 100 percent.</p>
{chart}
{say_p(say["perf"])}"""


# ---------------------------------------------------------------- share previews and the icon
BASE_URL = "https://wehelpforless.com/league-media/"
# One share card per page (rubric S1), keyed by page. Each is drawn from an HTML source in
# _data/art/ and rendered to img/og-<key>.png at 1200 x 630, the privacy page included.
OG_PAGES = {"offer": "index.html", "sample": "sample/index.html", "recap": "sample/recap/index.html",
            "preview": "sample/preview/index.html", "round-1": "sample/playoffs/round-1/index.html",
            "editor": "sample/editor/index.html", "privacy": "privacy/index.html"}
CARDS = {}  # key -> {"kicker", "headline", "art", "alt"}, filled as each page is written
CARD_MIN_PX = 28  # the smallest text on a card, at 1200 wide (7px when the card is shown 300 wide)
KICKER_PX = 36  # the kicker ("Made-up sample league ..."), the card's honesty label: 9px at 300 wide


def og_png(key):
    return f"img/og-{key}.png"


def card(key, kicker, headline, art, alt):
    """Register a page's share card: a short kicker, one headline and art from the paper's own set."""
    CARDS[key] = {"kicker": kicker, "headline": headline, "art": art, "alt": alt}


def tokens_css():
    """The paper's token lines from league.css, pasted as they are into the art's own files."""
    lines = (SITE / "league.css").read_text(encoding="utf-8").splitlines()
    return lines[0], lines[1]


def art_css():
    """The chart and poster rules from league.css, so the art on a card is drawn as on the page."""
    return "\n".join(l for l in (SITE / "league.css").read_text(encoding="utf-8").splitlines()
                     if l.startswith((".chart", ".poster", ".mk")))


def share_card_html(key):
    c = CARDS[key]
    light, _ = tokens_css()
    sprite = marks_sprite() if "#mk" in c["art"] else ""
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{esc(c['headline'])}</title><style>
{light}
{art_css()}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1200px;height:630px;overflow:hidden;background:var(--paper);color:var(--ink);font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;display:flex}}
.side{{width:540px;flex:none;background:var(--ink);color:var(--paper);padding:52px 48px;display:flex;flex-direction:column}}
.name{{font-family:Georgia,"Times New Roman",serif;font-weight:700;font-size:44px;line-height:1.1;padding-bottom:16px;border-bottom:6px double var(--paper)}}
.kicker{{font-size:{KICKER_PX}px;line-height:1.2;margin-top:20px;color:var(--rule)}}
h1{{font-family:Georgia,"Times New Roman",serif;font-weight:700;font-size:54px;line-height:1.12;margin-top:auto}}
.art{{flex:1;display:flex;align-items:center;justify-content:center;padding:28px 40px}}
.marks{{display:grid;grid-template-columns:repeat(4,104px);gap:28px 40px}}
.marks .mk{{width:104px;height:104px}}
.duo{{display:flex;align-items:flex-start;gap:24px;width:100%;justify-content:center}}
.duo .t{{width:236px;text-align:center}}
.duo .mk{{width:200px;height:200px;margin:0 auto}}
.duo .big{{font-family:Georgia,"Times New Roman",serif;font-weight:700;font-size:72px;line-height:1.1;margin-top:18px}}
.duo .who{{font-size:30px;line-height:1.2;margin-top:6px;color:var(--muted)}}
.duo .vs{{font-family:Georgia,"Times New Roman",serif;font-size:40px;font-weight:700;align-self:center;color:var(--accent)}}
.zoom{{zoom:2;width:290px}}
.zoom .chart{{margin:0}}
.cap{{font-size:30px;line-height:1.2;margin-bottom:20px;font-weight:600}}
.cap.sub{{font-weight:400;color:var(--muted);margin:16px 0 0}}
.posterbox .poster{{height:540px;width:563px;max-width:none;margin:0}}
.posterbox .poster .pk,.posterbox .poster .ps{{font-size:30px}}
</style></head><body>{sprite}<div class="side"><p class="name">League Desk</p><p class="kicker">{esc(c['kicker']).replace(" · ", "<br>")}</p>
<h1>{esc(c['headline']).replace("-", NB)}</h1></div><div class="art">{c['art']}</div></body></html>"""


def icon_svg():
    light, dark = tokens_css()
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><style>
{light}
{dark}
.g{{fill:var(--paper);stroke:var(--ink);stroke-width:2}} .i{{fill:var(--ink)}} .a{{fill:var(--accent)}}
</style><rect class="g" x="2" y="2" width="28" height="28" rx="3"/><rect class="i" x="7" y="7" width="18" height="5"/>
<rect class="i" x="7" y="14" width="18" height="1.5"/><rect class="i" x="7" y="17" width="18" height="1.5"/>
<rect class="a" x="7" y="21" width="8" height="4"/><rect class="i" x="17" y="21" width="8" height="1.5"/>
<rect class="i" x="17" y="23.5" width="8" height="1.5"/></svg>
"""


def png_size(path):
    with open(path, "rb") as fh:
        head = fh.read(24)
    assert head[:8] == b"\x89PNG\r\n\x1a\n", path
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def render_art():
    """Write the icon. The share cards are drawn after the pages (render_cards), since each one
    carries art from its own page."""
    (SITE / "img").mkdir(exist_ok=True)
    (SITE / "img/icon.svg").write_text(icon_svg(), encoding="utf-8")


MEASURE_JS = """() => {
  // every piece of text on the card: its size as drawn (CSS zoom and SVG scaling included),
  // and whether any of it falls outside the 1200 x 630 frame
  const out = {w: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight, text: [], outside: []};
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const n = walk.currentNode, el = n.parentElement;
    if (!n.textContent.trim() || el.closest('title, desc, symbol, style')) continue;
    const r = document.createRange(); r.selectNodeContents(n);
    for (const b of r.getClientRects())
      if (b.width && (b.right > 1200.5 || b.bottom > 630.5 || b.left < -0.5 || b.top < -0.5)) out.outside.push(n.textContent.trim());
    let px = parseFloat(getComputedStyle(el).fontSize);
    if (el instanceof SVGElement) { const m = el.getScreenCTM(); px *= Math.hypot(m.a, m.b); }
    else { for (let e = el; e; e = e.parentElement) px *= parseFloat(getComputedStyle(e).zoom) || 1; }
    out.text.push([px, n.textContent.trim().slice(0, 40), el.closest('.kicker') ? 'kicker' : '']);
  }
  return out;
}"""


def render_cards():
    """Write each page's share card source to _data/art/ and render it to img/ with Playwright
    (deviceScaleFactor 1). Without Playwright, the PNGs already in img/ stay, and the self-test
    still checks each one exists at 1200 x 630."""
    art = HERE / "art"
    art.mkdir(exist_ok=True)
    for old in art.glob("og-*.html"):
        if old.stem[3:] not in CARDS:
            old.unlink()
    for old in (SITE / "img").glob("og-*.png"):
        if old.stem[3:] not in CARDS:
            old.unlink()
    for key in CARDS:
        (art / f"og-{key}.html").write_text(share_card_html(key), encoding="utf-8")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("art: Playwright not installed, share cards not re-rendered")
        return
    with sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception:
            b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        for key in CARDS:
            pg.goto((art / f"og-{key}.html").as_uri())
            pg.wait_for_timeout(200)
            m = pg.evaluate(MEASURE_JS)
            assert m["w"] <= 1200 and m["h"] <= 630, (key, m["w"], m["h"])
            assert not m["outside"], (key, m["outside"])
            tiny = [x for x in m["text"] if x[0] < CARD_MIN_PX - 0.5]
            assert not tiny, (key, tiny)
            # the kicker is measured like every other text, and must be found at its own size
            kick = [x for x in m["text"] if x[2] == "kicker"]
            assert len(kick) == CARDS[key]["kicker"].count(" · ") + 1, (key, "kicker not measured", kick)
            assert all(x[0] >= max(CARD_MIN_PX, KICKER_PX) - 0.5 for x in kick), (key, kick)
            CARDS[key]["measured_min_px"] = round(min(x[0] for x in m["text"]), 1)
            pg.screenshot(path=str(SITE / og_png(key)))
        b.close()


LAYOUT_JS = """() => {
  const boxes = [...document.querySelectorAll('svg.chart text.end')].map(e => {
    const r = e.getBoundingClientRect();
    return {t: e.textContent, l: r.left, r: r.right, top: r.top, b: r.bottom};
  });
  return {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, ends: boxes};
}"""


def layout_checks():
    """In a browser, at 390 and 1280 wide: no page scrolls sideways, and no two end labels on a
    line chart overlap (their drawn boxes, accents and descenders included)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("layout: Playwright not installed, end labels and page widths not measured")
        return
    n_ends = 0
    with sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception:
            b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
        for w in (390, 1280):
            pg = b.new_page(viewport={"width": w, "height": 900})
            for path in ALL_PAGES:
                pg.goto((SITE / path).as_uri())
                m = pg.evaluate(LAYOUT_JS)
                assert m["sw"] <= m["cw"], (path, w, "scrolls sideways", m["sw"], m["cw"])
                e = m["ends"]
                for i, x in enumerate(e):
                    for y in e[i + 1:]:
                        apart = x["r"] <= y["l"] or y["r"] <= x["l"] or x["b"] <= y["top"] or y["b"] <= x["top"]
                        assert apart, (path, w, "end labels overlap", x, y)
                n_ends += len(e)
            pg.close()
        b.close()
    assert n_ends, "no end labels measured"
    print(f"layout: no sideways scroll at 390 or 1280; {n_ends // 2} end labels measured, none overlap")


# ---------------------------------------------------------------- html
NAV = [("", "Offer"), ("sample/", "League"), ("sample/playoffs/round-1/", "Recap"),
       ("sample/preview/", "Preview"), ("sample/editor/", "Editor")]
STATUS = "This is a test. We'll confirm by December 9 whether League Desk runs this year. Nothing is charged now."
NOTE_SAMPLE = "Sample league. Every name, team, player and number on these pages is made up."
NOTE_OFFER = "The sample league on this site is made up: every name, team, player and number."


def pieces(teams):
    """Pieces in a playoff run: a preview before every round, a recap after every round but the
    final, and the championship feature after the final. Byes fill a bracket to the next power of two."""
    rounds = (teams - 1).bit_length()
    return rounds + (rounds - 1) + 1


def esc(s):
    return html.escape(str(s), quote=True)


def nw(s):
    return f'<span class="nw">{esc(s)}</span>'


def unbreak(body):
    """Non-breaking hyphens inside scores and records, in text only (never inside tags)."""
    parts = re.split(r"(<[^>]+>)", body)
    for i, p in enumerate(parts):
        if not p.startswith("<"):
            p = re.sub(r"(?<=\d)-(?=\d)", NB, p).replace("W-L", f"W{NB}L")
            for name in HYPHEN_TEAMS:
                p = p.replace(name, name.replace("-", NB))
            p = p.replace(" a.m.", "\u00a0a.m.")
            parts[i] = p
    return "".join(parts)


def page(path, title, desc, line, body, note, jsonld=None, offer_link=True, og="offer"):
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
<meta property="og:type" content="website">
<meta property="og:site_name" content="League Desk">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{BASE_URL}{cur}">
<meta property="og:image" content="{BASE_URL}{og_png(og)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(CARDS[og]['alt'])}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{BASE_URL}{og_png(og)}">
<meta name="twitter:image:alt" content="{esc(CARDS[og]['alt'])}">
<link rel="icon" href="{up}img/icon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{up}league.css">{ld}
</head>
<body>
{marks_sprite() if "#mk" in body else ""}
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


# ---------------------------------------------------------------- privacy notice
# Word for word the text approved in field 9 of the test packet
# (ventures-lab/shiva-as-a-service/tests/2026-12-02-l1-league-desk/packet.md).
PRIVACY_NOTICE = ("Wyatt Sparks Limited is the data holder for the League Desk test. These pages have no forms, "
                  "cookies or tracking. The site's host, GitHub Pages, keeps standard visitor logs, such as IP "
                  "addresses, for security. If you tell us you're in, we keep your name, how you reached us, your "
                  "reply and your league ID only to confirm whether your league is in this year's run. We do not "
                  "sell or share it, and we delete it within 30 days after the test ends. To ask what we hold, or "
                  "to have it deleted sooner, tell the person who sent you the link, or reply to their message.")
PACKET = SITE.parent.parent / "ventures-lab/shiva-as-a-service/tests/2026-12-02-l1-league-desk/packet.md"


def privacy_paragraphs():
    """The notice split into paragraphs at sentence ends; no word is added, dropped or changed."""
    sents = re.split(r"(?<=\.) ", PRIVACY_NOTICE)
    paras = [sents[0:1], sents[1:3], sents[3:5], sents[5:]]
    out = [" ".join(p) for p in paras]
    assert " ".join(out) == PRIVACY_NOTICE
    return out


# ---------------------------------------------------------------- playoff round one (simulated)
R1_PATH = "sample/playoffs/round-1/index.html"
ROUND_WORD = {14: "first round", 15: "semifinals", 16: "final"}


def round_one_facts(d, sim):
    """Everything the first-round recap prints, from the regular season, the simulated Week 13
    and the simulated Week 14. Week 15 and 16 results are never read here."""
    hist_games = [g for s_ in d["history"] for g in s_["games"]]
    reg = d["games"] + sim["week13"]
    w, l, pf, pa, h2h = tally(reg)
    notes = []
    order = standings_orders(w, h2h, pf, notes=notes)[0]
    seeds = order[:SEATS]
    r1 = [g for g in sim["games"] if g["week"] == 14]
    played = hist_games + reg + r1

    def meetings(x, y):
        return sorted((g for g in played if {g["a"], g["b"]} == {x, y}), key=lambda g: (g["season"], g["week"]))

    def series(x, y):
        m = meetings(x, y)
        wx = sum(1 for g in m if winner_of(g)[0] == x)
        return m, wx, len(m) - wx

    titles = {t: [s_["year"] for s_ in d["history"] if s_["champion"] == t] for t in range(N)}
    lost = {t: [s_["year"] for s_ in d["history"] if s_["runner_up"] == t] for t in range(N)}
    champ_of = {s_["year"]: s_["champion"] for s_ in d["history"]}

    def po_record(t, games):
        gs = [g for g in games if g["type"] != "regular" and t in (g["a"], g["b"])]
        won = sum(1 for g in gs if winner_of(g)[0] == t)
        return won, len(gs) - won

    seed_titles = defaultdict(int)
    for s_ in d["history"]:
        seed_titles[s_["seeds"].index(s_["champion"]) + 1] += 1
    return {"reg": reg, "w": w, "l": l, "pf": pf, "order": order, "seeds": seeds, "notes": notes,
            "r1": r1, "played": played, "hist_games": hist_games, "meetings": meetings, "series": series,
            "titles": titles, "lost": lost, "champ_of": champ_of, "po_record": po_record,
            "seed_titles": seed_titles}


def render_round_one(d, a, sim):
    f = round_one_facts(d, sim)
    seeds, w, l, pf = f["seeds"], f["w"], f["l"], f["pf"]
    seed = {t: i + 1 for i, t in enumerate(seeds)}
    rec = lambda t: f"{w[t]}-{l[t]}"
    # the bigger seed gap first: the lower seed beating the higher one leads the page
    r1 = sorted(f["r1"], key=lambda g: (-abs(seed[g["a"]] - seed[g["b"]]), seed[min(g["a"], g["b"], key=seed.get)]))
    rb_now = record_book({"history": d["history"], "games": f["reg"] + f["r1"]})
    rb_then = record_book(d)
    assert rb_now == rb_then, "Week 13 or Week 14 changed the record book"
    wide = rb_now[2][1][0]

    def owner_line(t):
        ti, lo = f["titles"][t], f["lost"][t]
        po_w, po_l = f["po_record"](t, f["played"])
        bits = []
        if ti:
            times = {1: "once", 2: "twice"}.get(len(ti), f"{word(len(ti))} times")
            bits.append(f"{on(t)} has won the title {times} ({', '.join(map(str, ti))})")
        if lo and not ti:
            most = all(len(lo) > len(f["lost"][u]) for u in range(N) if u != t)
            bits.append(f"{on(t)} has never won the title and has lost {word(len(lo))} {plural(len(lo), 'final')} "
                        f"({', '.join(map(str, lo))}){', more than anyone in the league' if most else ''}")
        elif lo:
            bits.append(f"lost {word(len(lo))} {plural(len(lo), 'final')} ({', '.join(map(str, lo))})")
        if not ti and not lo:
            bits.append(f"{on(t)} has never reached a final")
        return join_and(bits) + f", and his playoff record is now {po_w}-{po_l}."

    def meeting_text(g):
        wn, ws, ls_, lsc = winner_of(g)
        what = "final" if g["type"] == "final" else ROUND_WORD[g["week"]]
        extra = ""
        if g["type"] == "playoff" and f["champ_of"].get(g["season"]) == wn:
            extra = f" on the way to his {g['season']} title"
        return f"the {g['season']} {what}, a {sc(ws, lsc)} win for {on(wn)}{extra}"

    def history_text(x, y, this_game):
        m, wx, wy = f["series"](x, y)
        prior_po = [g for g in m if g["type"] != "regular" and g is not this_game]
        this_season = [g for g in m if g["season"] == SEASON and g["type"] == "regular"]
        if not prior_po:
            s1 = "They had never met in the playoffs."
        elif len(prior_po) == 1:
            s1 = f"They had met once before in the playoffs, in {meeting_text(prior_po[0])}."
        else:
            s1 = (f"They had met {word(len(prior_po))} times before in the playoffs: "
                  + join_and(meeting_text(g) for g in prior_po) + ".")
        lead, trail, lw, lt = (x, y, wx, wy) if wx >= wy else (y, x, wy, wx)
        since = min(g["season"] for g in m)
        if lw == lt:
            s2 = f"Since {since}, {on(x)} and {on(y)} are {lw}-{lt} against each other"
        else:
            s2 = f"Since {since}, {on(lead)} leads {on(trail)} {lw}-{lt}"
        if this_season:
            g = this_season[-1]
            gw, gws, _, gls = winner_of(g)
            s2 += f"; {on(gw)} won this season's meeting, {sc(gws, gls)} in Week {g['week']}"
        return s1 + " " + s2 + ".", (lead, trail, lw, lt)

    games_html = []
    series_facts = []
    winners = []
    for g in r1:
        wn, ws, ls_, lsc = winner_of(g)
        winners.append(wn)
        tw, tl = top_scorer(g, wn), top_scorer(g, ls_)
        upset = seed[wn] > seed[ls_]
        seed_note = ""
        if upset:
            n_ = f["seed_titles"][seed[wn]]
            yrs = [s_["year"] for s_ in d["history"] if s_["seeds"].index(s_["champion"]) + 1 == seed[wn]]
            seed_note = (f" A No. {seed[wn]} seed has won {word(n_)} of the league's {word(len(d['history']))} titles"
                         + ("." if not n_ else f", in {yrs[0]}." if n_ == 1 else f", the last in {yrs[-1]}."))
        p1 = (f"{team_owner(wn)}, the No. {seed[wn]} seed, beat {team_owner(ls_)}, the No. {seed[ls_]} seed, "
              f"{sc(ws, lsc)}.{seed_note} {cap(scored_at(tw))}; {on(ls_)}'s best was "
              f"{tl['name']}, with {tl['pts']}.")
        hx, sf = history_text(wn, ls_, g)
        series_facts.append(sf)
        p2 = hx
        p3 = owner_line(wn) + " " + owner_line(ls_)
        games_html.append(
            f"<h2>{esc(on(wn))} Beats {esc(on(ls_))}, {sc(ws, lsc)}</h2>"
            f"<p>{esc(p1)}</p><p>{esc(p2)}</p><p>{esc(p3)}</p>")

    # the app's cards for the round, measured against every playoff game the league has played
    aw1 = week_awards(r1)
    po_pool = [team_score(g, t) for g in f["played"] if g["type"] != "regular" for t in (g["a"], g["b"])]
    say1 = card_says(aw1, po_pool, {"in_one": "in a playoff game", "span": f"since {FIRST_SEASON}", "unit": "this round", "kind": "playoff "})
    rscale = max(max(team_score(g, t), team_proj10(g, t) / 10) for g in r1 for t in (g["a"], g["b"]))
    rscale = -(-rscale // 20) * 20
    score_chart = bar_chart(
        [it for g in r1 for it in (
            [{"head": f"No. {seed[g['a']]} against No. {seed[g['b']]}"}]
            + [{"label": f"{tn(t)}" + (" (won)" if winner_of(g)[0] == t else ""), "value": str(team_score(g, t)),
                "frac": team_score(g, t) / rscale, "tick": team_proj10(g, t) / 10 / rscale,
                "tip": f"{tn(t)}: {team_score(g, t)}, projected {proj_s(team_proj10(g, t))}",
                "data": {"team": tn(t), "value": team_score(g, t)}}
               for t in sorted((g["a"], g["b"]), key=lambda t: -team_score(g, t))])],
        "First-round scores against projection",
        f"Each first-round game, the winner first. The bar is the team's score on a scale to {int(rscale)}; the short "
        f"mark across it is its starters' projection. " + " ".join(
            f"{tn(t)} scored {team_score(g, t)}, projected {proj_s(team_proj10(g, t))}." for g in r1 for t in (g["a"], g["b"])))
    _, _, _, pa13, _ = tally(f["reg"])

    def streak13(t):
        res_ = [("W" if winner_of(g)[0] == t else "L") for g in sorted((g for g in f["reg"] if t in (g["a"], g["b"])),
                                                                       key=lambda g: g["week"])]
        n_ = 1
        while n_ < len(res_) and res_[-n_ - 1] == res_[-1]:
            n_ += 1
        return f"{res_[-1]}{n_}"

    # the editor's bench note: the biggest gain left on a bench in the round
    swaps = [(best_swap(g, t), g, t) for g in r1 for t in (g["a"], g["b"]) if best_swap(g, t)]
    (gain, bp, sp), bg, bt = max(swaps, key=lambda x: (x[0][0], -seed[x[2]]))
    bw, bws, bl, bls = winner_of(bg)
    margin = bws - bls
    if bt == bw:
        after = f"{on(bt)} won by {word(margin)} anyway, so it cost him nothing this time."
    elif gain > margin:
        after = f"Swap them and {on(bt)} wins by {word(gain - margin)}, so his season ended on the bench."
    elif gain == margin:
        after = f"Swap them and the game is tied."
    else:
        after = f"Swap them and {on(bt)} still loses, by {word(margin - gain)}."
    bench_line = (f"{bp['name']} scored {bp['pts']} on {on(bt)}'s bench, the most points left on a bench this "
                  f"round; {sp['name']}, the {POS_WORD[sp['pos']]} who started ahead of him, scored {sp['pts']}. {after}")

    # how the bracket was set
    wk13 = sorted(sim["week13"], key=lambda g: min(f["order"].index(g["a"]), f["order"].index(g["b"])))
    rem = d["remaining"]
    fi = a["featured_index"]
    feat = next(g for g in sim["week13"] if {g["a"], g["b"]} == set(rem[fi]))
    fw, fws, fl, fls = winner_of(feat)
    open12 = [t for t in range(N) if a["status12"][t]["playoff"] == "alive"]
    n_open = SEATS - sum(1 for t in range(N) if a["status12"][t]["playoff"] == "clinched")
    assert fw in seeds and fl not in seeds, "the featured game decided a seat"
    set_line = (f"Week 13 settled the last {'seat' if n_open == 1 else word(n_open) + ' seats'}. "
                f"{team_owner(fw)} beat {team_owner(fl)} {sc(fws, fls)} in the game "
                f"the Week 13 preview was about, so {on(fw)} is in and {on(fl)} is out.")
    for t in sorted((t for t in open12 if t not in (fw, fl)), key=lambda t: f["order"].index(t)):
        g = next(g for g in sim["week13"] if t in (g["a"], g["b"]))
        gw, gws, gl, gls = winner_of(g)
        how = (f"he beat {on(gl)} {sc(gws, gls)}" if gw == t else f"he lost to {on(gw)} {sc(gws, gls)}")
        set_line += (f" {on(t)} is in too: {how}." if t in seeds else f" {on(t)} is out: {how}.")
    top_levels = sorted({w[t] for t in seeds}, reverse=True)
    tb = [x for x in tiebreak_lines(f["reg"], w, f["l"], pf, f["notes"], order=f["order"])
          if any(x.startswith(f"At {lv}{NB}") for lv in top_levels)]
    seed_rows = "".join(
        f'<tr><td class="n">{seed[t]}</td><td>{esc(tn(t))}<br><span class="byline">{esc(on(t))}</span></td>'
        f'<td class="n">{rec(t)}</td><td class="n">{fmt(pf[t])}</td><td class="n">{fmt(pa13[t])}</td><td class="n">{streak13(t)}</td>'
        f'<td>{"Bye" if seed[t] <= BYES else ("Won" if t in winners else "Lost")}</td></tr>'
        for t in seeds)
    wk13_rows = "".join(
        f"<li>{esc(team_owner(winner_of(g)[0]))} beat {esc(team_owner(winner_of(g)[2]))} "
        f"{sc(winner_of(g)[1], winner_of(g)[3])}.</li>" for g in wk13)

    # the semifinals: No. 1 plays the lowest seed left
    low, high = sorted(winners, key=lambda t: -seed[t])
    semis = [(seeds[0], low), (seeds[1], high)]
    semi_html = []
    for x, y in semis:
        m, wx, wy = f["series"](x, y)
        prior_po = [g for g in m if g["type"] != "regular"]
        lead, trail, lw, lt = (x, y, wx, wy) if wx >= wy else (y, x, wy, wx)
        s_ = (f"{on(x)}, the No. {seed[x]} seed at {rec(x)}, plays {on(y)}, the No. {seed[y]} seed. "
              + (f"Since {min(g['season'] for g in m)}, {on(lead)} leads {on(trail)} {lw}-{lt}." if lw != lt else
                 f"Since {min(g['season'] for g in m)}, {on(x)} and {on(y)} are {lw}-{lt} against each other."))
        if prior_po:
            bits = []
            for g in prior_po:
                t_ = meeting_text(g)
                if g["type"] == "final" and abs(g["sa"] - g["sb"]) == wide["s"] - wide["o"] and g["season"] == wide["season"]:
                    t_ += ", still the widest final in the league's record book"
                bits.append(t_)
            s_ += (" In the playoffs they have met " + ("once, in " if len(prior_po) == 1 else f"{word(len(prior_po))} times: ")
                   + ("; ".join(bits[:-1]) + "; and " + bits[-1] if len(bits) > 1 else bits[0]) + ".")
        else:
            s_ += " They have never met in the playoffs."
        semi_html.append(f"<li>{esc(s_)}</li>")

    rb_rows = "".join(
        f'<tr><td>{label}</td><td>{esc(on(e["who"]))} vs {esc(on(e["vs"]))}</td>'
        f'<td class="n">{e["s"]}-{e["o"]}</td><td>Week {e["week"]}, {e["season"]}</td></tr>'
        for label, entries in rb_now for e in entries)
    po_games = [g for g in f["played"] if g["type"] != "regular"]
    po_sides = sorted([(g["sa"], g["a"], g["season"], g["week"], g["b"], g["sb"]) for g in po_games] +
                      [(g["sb"], g["b"], g["season"], g["week"], g["a"], g["sa"]) for g in po_games],
                      key=lambda x: (-x[0], x[2], x[3]))
    ph = po_sides[0]
    assert ph[0] > po_sides[1][0]
    r1_best = max((winner_of(g)[1], winner_of(g)[0]) for g in r1)
    po_line = (f"The most in a playoff game is {on(ph[1])}'s {ph[0]}, against {on(ph[4])} in the "
               f"{ph[2]} {ROUND_WORD[ph[3]]}. The best score of this round was {on(r1_best[1])}'s {r1_best[0]}.")

    head = f"{on(winners[0])} and {on(winners[1])} Reach the Semifinals"
    body = f"""<section>
<h1>{esc(head)}</h1>
<p class="byline">By {esc(EDITOR)}, editor. First-round recap, written from the league's own data.</p>
<p class="label">In this made-up league, Week 13 and the playoffs are simulated from the same rosters as the rest of the season.</p>
{games_html[0]}
</section>
<section>
{games_html[1]}
</section>
<section id="cards">
<h2>The first round by the numbers</h2>
<p>The best and worst of the round, from the two box scores, measured against every playoff game since {FIRST_SEASON}.</p>
{score_chart}
<p class="byline">The bar is each team's score; the short mark across it is what its starters were projected to score.</p>
{cards_html(aw1, say1, "first round", period="round")}
</section>
<section>
<h2>Marlowe's bench note</h2>
<p>{esc(bench_line)}</p>
</section>
<section>
<h2>How the bracket was set</h2>
<p>{esc(set_line)}</p>
<ul>{wk13_rows}</ul>
<table class="seeds"><thead><tr><th class="n"><abbr title="Seed">No.</abbr></th><th>Team</th><th class="n">W-L</th><th class="n">PF</th><th class="n">PA</th><th class="n">Strk</th><th>Wk 14</th></tr></thead><tbody>
{seed_rows}
</tbody></table>
<p class="byline">Seeds after Week 13, numbered by seed. PF is points for, PA points against and Strk the streak at the end of the regular season; Wk 14 is the first round.</p>
<p class="byline">{esc(TIEBREAK)}</p>
<p class="byline">{esc(" ".join(tb))}</p>
</section>
<section>
<h2>The semifinals, Week 15</h2>
<p>The No. 1 seed plays the lowest seed left, and the No. 2 seed plays the other winner.</p>
<ul>{''.join(semi_html)}</ul>
</section>
<section>
<h2>The record book after Week 14</h2>
<p>Nothing in Week 13 or the first round changed the league's record book.</p>
<table class="records"><thead><tr><th>Record</th><th>Who</th><th class="n">Score</th><th>When</th></tr></thead><tbody>
{rb_rows}
</tbody></table>
<p>{esc(po_line)}</p>
</section>
<section>
<h2>How the season led here</h2>
<ul class="inline">
<li><a href="../../recap/">Week 12 recap</a></li>
<li><a href="../../preview/">Week 13 preview</a></li>
<li><a href="../../#champions">Every past champion and final</a></li>
<li><a href="../../../#feature">The championship feature, on the offer page</a></li>
</ul>
</section>"""
    card("round-1", "Made-up sample league · First-round recap", head,
         f'<div><p class="cap">First-round scores</p><div class="zoom">{score_chart}</div></div>',
         f"{head}: a bar chart of both first-round games, each team's score against its projection. "
         f"A made-up sample league.")
    page(R1_PATH, f"First-round recap: {head}",
         "The first playoff round in a made-up sample league, simulated: both games, how the bracket was set, the semifinals and the record book.",
         f"{esc(LEAGUE)} · First round", body, NOTE_SAMPLE, og="round-1")
    return {"head": head, "r1": r1, "winners": winners, "awards": aw1, "losers": [winner_of(g)[2] for g in r1],
            "series": series_facts, "seeds": seeds, "semis": semis, "facts": f,
            "bench": {"team": bt, "game": bg, "bench": bp, "starter": sp, "gain": gain, "line": bench_line}}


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
    tb_lines = tiebreak_lines(d["games"], a["w"], a["l"], a["pf"], a["tiebreak_notes"], order=a["order"])

    # the app's weekly cards, every week of the season (Week 12 is printed; the others give
    # Marlowe his season context)
    season_aws = [week_awards([g for g in d["games"] if g["week"] == wk]) for wk in range(1, PLAYED_WEEKS + 1)]
    aw12 = season_aws[-1]
    pool12 = [r["score"] for a_ in season_aws for r in a_["rows"]]
    say12 = card_says(aw12, pool12, {"in_one": "in a week", "span": "this season", "unit": "this week"}, season_aws)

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
    n_open = SEATS - len(clinched)
    race_word = "the Last Playoff Seat" if n_open == 1 else "a Playoff Seat"
    seat_phrase = "the last playoff seat" if n_open == 1 else "a playoff seat"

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
        stake = (f"The win keeps {on(cw)} alive for {seat_phrase}, and Thursday's preview is "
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

    def standings_full():
        rows = "".join(
            f'<tr><td class="n">{r["seat"]}</td><td>{esc(tn(r["team"]))}<br><span class="byline">{esc(on(r["team"]))}</span></td>'
            f'<td class="n">{r["w"]}-{r["l"]}</td><td class="n">{fmt(r["pf"])}</td><td class="n">{fmt(r["pa"])}</td>'
            f'<td class="n">{r["streak"]}</td></tr>' for r in t13)
        return ('<table class="standings full"><thead><tr><th class="n">#</th><th>Team</th><th class="n">W-L</th>'
                '<th class="n">PF</th><th class="n">PA</th><th class="n">Strk</th></tr></thead><tbody>' + rows + "</tbody></table>")

    pf_chart = bar_chart(
        [it for r in t13 for it in (
            [{"label": f"{r['seat']}. {tn(r['team'])}, {r['w']}-{r['l']}", "value": fmt(r["pf"]),
              "frac": r["pf"] / max(x["pf"] for x in t13), "tip": f"{tn(r['team'])}: {fmt(r['pf'])} points for, {r['w']}-{r['l']}",
              "data": {"team": tn(r["team"]), "value": r["pf"]}}]
            + ([{"rule": "The top six make the playoffs"}] if r["seat"] == SEATS else []))],
        "Points for after Week 12, in standings order",
        "One bar per team in standings order, its length the team's points for this season; a line marks the "
        "six playoff seats. " + " ".join(f"{r['seat']}. {tn(r['team'])}, {r['w']}-{r['l']}, {fmt(r['pf'])} points." for r in t13))

    tiebreak = TIEBREAK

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

    def bye_why(t):
        """The head-to-head results that settle a clinched bye: every team below t that can still
        reach t's win total, and its games against t this season."""
        chasers = [u for u in order if u != t and status[u]["bye"] != "clinched" and row[u]["w"] + 1 >= row[t]["w"]]
        if not chasers:
            return ""
        bits = []
        for u in chasers:
            gs = [g for g in d["games"] if {g["a"], g["b"]} == {t, u}]
            assert gs and all(winner_of(g)[0] == t for g in gs), (on(t), on(u))
            bits.append(f"{on(u)} ({rec(u)}) can still reach {word(row[t]['w'])} wins, but lost to {on(t)} "
                        + join_and(f"{sc(winner_of(g)[1], winner_of(g)[3])} in Week {g['week']}" for g in gs))
        return "; " + "; ".join(bits)

    def seat_line(t):
        st = status[t]
        if st["bye"] == "clinched":
            tag = "clinched a first-round bye" + bye_why(t)
        elif st["playoff"] == "clinched":
            tag = "clinched a playoff seat" + (", still alive for a bye" if st["bye"] == "alive" else "")
        else:
            tag = "holds the seat today, not clinched"
        return f"<li>No. {seat[t]}: {esc(team_owner(t))}, {rec(t)}, {tag}.</li>"

    picture = "".join(seat_line(t) for t in order[:SEATS])
    lf = lost_finals(d)
    loser = lf["owner"]
    assert status[loser]["playoff"] != "eliminated", "the lost-finals story needs its owner in the race"
    if status[loser]["playoff"] == "clinched":
        loser_now, loser_ed = f"{on(loser)} is in again.", "He has clinched a playoff seat again"
    else:
        lsc = next(x["text"] for x in scen if x["team"] == loser and x["race"] == "a playoff seat")
        m_ = re.fullmatch(rf"With a win, {re.escape(tn(loser))} clinches a playoff seat\. With a loss, "
                          rf"{re.escape(tn(loser))} clinches a playoff seat if (.+?)\. If not, {re.escape(tn(loser))} is out\.", lsc)
        assert m_, lsc
        loser_opp = next(x if y == loser else y for x, y in rem if loser in (x, y))
        loser_now = (f"{on(loser)} can get in again: a win over {on(loser_opp)} in Week 13 clinches a seat, "
                     f"and so does a loss if {m_.group(1)}.")
        loser_ed = "He is one win from a playoff seat again"
    lost_list = join_and(f"to {on(s_['champion'])} in {s_['year']}" for s_ in lf["finals"])
    others = [t for t in range(N) if t != loser and lf["counts"][t] == lf["second"]]
    finals_pic = (f"{loser_now} He has played in {word(len(lf['finals']))} finals, more than anyone else "
                  f"in the league, and lost all {word(len(lf['finals']))}: {lost_list}. "
                  f"{join_and(on(t) for t in others)} {'has' if len(others) == 1 else 'have'} lost "
                  f"{word(lf['second'])} {'finals each' if len(others) > 1 else 'finals'}"
                  + f", and nobody else has lost more than {word(lf['third'])}. "
                  + (f"So nobody can catch him this year: "
                     f"{join_and(on(t) for t in others)} would each need {word(len(lf['finals']) - lf['second'])} "
                     f"more lost finals just to tie him, and the league plays one final a year."
                     if len(lf['finals']) - lf['second'] >= 2 else
                     f"One more lost final would tie {join_and(on(t) for t in others)} with him."))
    chasers = [t for t in alive if seat[t] > SEATS]
    chase_line = ("Still alive outside the top six: " + join_and(
        f"{team_owner(t)}, {rec(t)}" for t in chasers) + ".") if chasers else \
        "Nobody outside the top six is still alive."
    out_line = "Eliminated: " + join_and(tn(t) for t in out) + "."

    if n_open == 1:
        race_lead = (f"Week 12 settled {word(len(clinched))} of the six playoff seats. The last one goes to the winner of "
                     f"{tn(fa)} against {tn(fb)}: {on(fa)} is {rec(fa)} and holds seat {seat[fa]}, "
                     f"{on(fb)} is {rec(fb)} and sits {ordinal(seat[fb])}.")
    else:
        race_lead = (f"Week 12 settled {word(len(clinched))} of the six playoff seats. {word(len(alive)).capitalize()} "
                     f"teams are alive for the last {word(n_open)}: " + join_and(f"{on(t)} ({rec(t)})" for t in alive)
                     + f". The game that moves the most is {tn(fa)} against {tn(fb)}: {on(fa)} holds seat {seat[fa]}, "
                     f"and {on(fb)} sits {ordinal(seat[fb])}.")
    rb = record_book(d)
    rec_rows = []
    for label, entries in rb:
        for e in entries:
            rec_rows.append(f'<tr><td>{label}</td><td>{esc(on(e["who"]))} vs {esc(on(e["vs"]))}</td>'
                            f'<td class="n">{e["s"]}-{e["o"]}</td><td>Week {e["week"]}, {e["season"]}</td></tr>')
    rec_tbl = ('<table class="records"><thead><tr><th>Record</th><th>Who</th><th class="n">Score</th><th>When</th></tr></thead><tbody>'
               + "".join(rec_rows) + "</tbody></table>")
    rec_note = ("Records count every game the league has played since " + str(FIRST_SEASON)
                + ", regular season and playoffs."
                + (" A tied record is listed once for each team that holds it." if any(len(e) > 1 for _, e in rb) else ""))

    body = f"""<section>
<p class="lede">A made-up league showing what League Desk sends a commissioner: a newspaper for the league's playoffs. League Desk is a test; nothing is charged now. <a href="../">Get it for yours: $200.</a></p>
<p class="byline">How a real league's data gets in: the commissioner sends the league ID from Sleeper or ESPN, and League Desk reads the scores, rosters and past seasons from there.</p>
<h1>{esc(LEAGUE)}</h1>
<p class="for">Twelve owners, the same twelve since {FIRST_SEASON}. This is season {SEASON - FIRST_SEASON + 1}, and one week of the regular season is left.</p>
<h2>{esc(tn(fa))} and {esc(tn(fb))} Play for {race_word}</h2>
<p>{esc(race_lead)}</p>
<p class="inline"><a href="preview/">Read the Week 13 preview</a></p>
<h2>{esc(cb_head)}</h2>
<p>{esc(cb_home)}</p>
<p class="inline"><a href="recap/">Read the Week 12 recap</a></p>
<p class="inline"><a href="playoffs/round-1/">Skip ahead: the first-round playoff recap, from a simulated finish</a></p>
</section>
<section>
<h2>Standings after Week 12</h2>
{standings_table()}
<p class="byline">PF is points for, PA points against, Strk the current streak, GB games behind first. On a phone, PA, Strk and GB are hidden. {tiebreak}</p>
<h3>How the ties were broken</h3>
{''.join(f'<p class="byline">{esc(x)}</p>' for x in tb_lines)}
<h3>Points for, in standings order</h3>
<p class="byline">Points for breaks a tie only when head to head cannot, so a team high on this chart can still sit below one with fewer points.</p>
{pf_chart}
</section>
<section id="teams">
<h2>The twelve teams</h2>
<p>Each team has its own mark, drawn for this league, and every player card in the paper carries it.</p>
<ul class="teams">{''.join(f'<li>{mark(t, 40, label=True)}<p>{nw(tn(t))}<br><span class="byline">{esc(on(t))}, {rec(t)}, ' + (f'{word(len(titles[t]))} {plural(len(titles[t]), "title")}' if titles[t] else 'no titles yet') + '</span></p></li>' for t in order)}</ul>
</section>
<section>
<h2>The playoff picture</h2>
<p>Six teams make the playoffs. Seeds 1 and 2 get a first-round bye. In Week 14, seed 3 plays seed 6 and seed 4 plays seed 5. The semifinals are Week 15 and the final is Week 16.</p>
<ul class="plain">{picture}</ul>
<p>{esc(finals_pic)}</p>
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
<p class="byline">{esc(rec_note)}</p>
</section>"""
    home_head = f"{LEAGUE}: {N} teams, {len(d['history'])} seasons of history"
    card("sample", "Made-up sample league · Week 12", home_head,
         '<div class="marks">' + "".join(mark(r["team"], 104) for r in a["table"]) + "</div>",
         f"{home_head}. The twelve team marks, in standings order after Week 12. A made-up sample league.")
    page("sample/index.html", f"{LEAGUE}: a League Desk sample league",
         "A made-up fantasy league printed by League Desk: standings, the playoff picture and past champions.",
         f"{esc(LEAGUE)} · Week 12", body, NOTE_SAMPLE, og="sample")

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
<section id="cards">
<h2>Week 12 by the numbers</h2>
<p>The best and worst of the week, from the twelve box scores: every starter, every bench player and each one's projection.</p>
{cards_html(aw12, say12, "Week 12")}
</section>
<section>
<h2>Every Week 12 game</h2>
<ul class="games">{stories}</ul>
</section>
<section>
<h2>More from Week 12</h2>
<ul>{''.join(f'<li>{esc(x)}</li>' for x in awards)}</ul>
</section>
<section>
<h2>Standings after Week 12</h2>
{standings_full()}
<p class="byline">PF is points for, PA points against and Strk the current streak.</p>
<p class="inline"><a href="../">How the ties were broken, on the league home</a></p>
<p class="inline"><a href="../preview/">Next: the Week 13 preview</a></p>
</section>"""
    duo = lambda x, y, bx, by: (f'<div class="duo"><div class="t">{mark(x, 200)}<p class="big">{bx}</p><p class="who">{esc(tn(x))}</p></div>'
                                f'<p class="vs">vs</p><div class="t">{mark(y, 200)}<p class="big">{by}</p><p class="who">{esc(tn(y))}</p></div></div>')
    rc_head = f"Down {cb['deficit']} going into Monday, {tn(cw)} won by {cws - cls}"
    card("recap", "Made-up sample league · Week 12 recap", rc_head, duo(cw, cl, cws, cls),
         f"{rc_head}. The two team marks with the final score, {tn(cw)} {cws}, {tn(cl)} {cls}. A made-up sample league.")
    page("sample/recap/index.html", f"Week 12 recap: {cb_head}",
         "Week 12 in a made-up sample league: the Monday comeback, every game, the week's best and worst in numbers, and the standings.",
         f"{esc(LEAGUE)} · Week 12 recap", body, NOTE_SAMPLE, og="recap")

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
    po_all = sorted((g for s_ in d["history"] for g in s_["games"]
                     if g["type"] != "regular" and ({g["a"], g["b"]} & {fa, fb})),
                    key=lambda g: (-g["season"], -g["week"]))
    assert {(g["season"], g["week"], g["a"], g["b"]) for g in po_meet} <= \
        {(g["season"], g["week"], g["a"], g["b"]) for g in po_all}
    if po_meet:
        h2h_sent += f" That includes {word(len(po_meet))} playoff {plural(len(po_meet), 'game')}."
    else:
        h2h_sent += f" All {word(len(h2h_all))} meetings were in the regular season."
    po_owned = {t: sum(1 for g in po_all if t in (g["a"], g["b"])) for t in (fa, fb)}
    po_sent = (f"{on(fa)} has played {word(po_owned[fa])} playoff {plural(po_owned[fa], 'game')} and "
               f"{on(fb)} {word(po_owned[fb])}. "
               + ("They have never met in the playoffs; every one of those games is below."
                  if not po_meet else "Every one of those games is below."))
    po_rows = "".join(
        f'<tr><td>{g["season"]}</td><td>{ROUND_NAME[g["week"]]}</td><td>{esc(on(winner_of(g)[0]))}</td>'
        f'<td>{esc(on(winner_of(g)[2]))}</td><td class="n">{winner_of(g)[1]}-{winner_of(g)[3]}</td></tr>'
        for g in po_all)
    last = meet[-1]
    lw, lws, ll, lls = winner_of(last)

    # the story: what is at stake
    fsc = {x["team"]: x for x in scen if x["race"] == "a playoff seat"}
    others_alive = [t for t in alive if t not in (fa, fb)]
    story1 = (f"{team_owner(fa)} is {rec(fa)} and holds seat {seat[fa]}. "
              f"{team_owner(fb)} is {rec(fb)} and sits {ordinal(seat[fb])}. "
              + (f"{word(len(clinched)).capitalize()} teams have already clinched, so this game is for the last seat."
                 if n_open == 1 else
                 f"{word(len(clinched)).capitalize()} teams have already clinched, and {word(len(alive))} are alive "
                 f"for the last {word(n_open)} seats: " + join_and(f"{on(t)} ({rec(t)})" for t in alive) + "."))
    simple = all(fa in fsc and fb in fsc and fsc[t]["text"] == f"With a win, {tn(t)} clinches a playoff seat. With a loss, {tn(t)} is out."
                 for t in (fa, fb))
    if simple and not others_alive:
        story2 = ("Nothing else on the Week 13 slate changes who gets the last seat. Whoever wins this game "
                  "is in the playoffs, and whoever loses is done for the season.")
    else:
        def plain_scen(t):
            x = fsc[t]["text"]
            T = re.escape(tn(t))
            m1 = re.fullmatch(rf"With a win, {T} clinches a playoff seat\. With a loss, {T} is out\.", x)
            m2 = re.fullmatch(rf"With a win, {T} clinches a playoff seat\. With a loss, {T} clinches a playoff seat "
                              rf"if (.+?)\. If not, {T} is out\.", x)
            if m1:
                return f"{on(t)} is in with a win and out with a loss."
            if m2:
                return f"{on(t)} is in with a win, or with a loss if {m2.group(1)}."
            return x
        story2 = " ".join(plain_scen(t) for t in [fa, fb] + others_alive if t in fsc)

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
                notes.append(f"{tn(t)} has clinched a first-round bye{bye_why(t)}.")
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
    vs = (f'<div class="vs"><div class="team">{mark(fa, 48, label=True)}<p class="big">{rec(fa)}</p><p>{esc(tn(fa))}</p>'
          f'<p class="byline">{esc(on(fa))}, seat {seat[fa]}</p></div><p class="big">vs</p>'
          f'<div class="team">{mark(fb, 48, label=True)}<p class="big">{rec(fb)}</p><p>{esc(tn(fb))}</p>'
          f'<p class="byline">{esc(on(fb))}, seat {seat[fb]}</p></div></div>')
    pv_head = f"{tn(fa)} and {tn(fb)} Play for {race_word}"
    avg = [sum(g["sa"] + g["sb"] for g in d["games"] if g["week"] == wk) / N for wk in range(1, PLAYED_WEEKS + 1)]
    allv = scores_of(fa) + scores_of(fb) + avg
    lo_, hi_ = int(min(allv) // 20 * 20), int(-(-max(allv) // 20) * 20)
    season_chart = line_chart(
        [(on(fa), scores_of(fa), "a"), (on(fb), scores_of(fb), "b"), ("League", [round(v, 1) for v in avg], "avg")],
        PLAYED_WEEKS, f"{tn(fa)} and {tn(fb)}, every week of the season",
        f"Weekly scores, Weeks 1 to {PLAYED_WEEKS}. {tn(fa)} ({on(fa)}) is the solid line with circles, {tn(fb)} ({on(fb)}) "
        f"the dashed line with squares, and the league average the dotted line. " + " ".join(
            f"Week {wk}: {on(fa)} {x}, {on(fb)} {y}, league {v:.1f}." for wk, (x, y, v) in
            enumerate(zip(scores_of(fa), scores_of(fb), avg), 1)), lo_, hi_, 20)
    lwp = top_scorer(last, lw)
    story3 = (f"{on(lw)} won the Week {last['week']} meeting {sc(lws, lls)}, with {lwp['pts']} from {lwp['name']} ({lwp['pos']}).")
    body = f"""<section>
<h1>{esc(pv_head)}</h1>
<p class="byline">By {esc(EDITOR)}, editor. Week 13 preview, written from the league's own data.</p>
{vs}
<p>{esc(story1)}</p>
<p>{esc(story2)} {esc(story_opp)}</p>
<p>{esc(story3)}</p>
<h3>Their seasons, week by week</h3>
<p class="legend"><span class="li"><span class="k ka" aria-hidden="true"></span>{esc(on(fa))}, {esc(tn(fa))}, solid</span> <span class="li"><span class="k kb" aria-hidden="true"></span>{esc(on(fb))}, {esc(tn(fb))}, dashed</span> <span class="li"><span class="k kv" aria-hidden="true"></span>League average, dotted</span></p>
{season_chart}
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
<h3>Their playoff games</h3>
<p>{esc(po_sent)}</p>
<table class="playoffs"><thead><tr><th>Season</th><th>Round</th><th>Winner</th><th>Loser</th><th class="n">Score</th></tr></thead><tbody>
{po_rows}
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
    pc_head = f"{tn(fa)} and {tn(fb)} play for {race_word.lower()}"
    card("preview", "Made-up sample league · Week 13 preview", pc_head, duo(fa, fb, rec(fa), rec(fb)),
         f"{pc_head}. The two team marks with their records, {tn(fa)} {rec(fa)}, {tn(fb)} {rec(fb)}. A made-up sample league.")
    page("sample/preview/index.html", f"Week 13 preview: {pv_head}",
         f"The Week 13 game for {seat_phrase} in a made-up sample league: where the winner lands, the traded receivers, tale of the tape, common opponents, head to head and clinch scenarios.",
         f"{esc(LEAGUE)} · Week 13 preview", body, NOTE_SAMPLE, og="preview")

    # ================================================================ editor
    lu = lineup
    voice = ""
    if lu:
        n_won = sum(1 for f in bench_flips(aw12) if f["team"] == lu["team"])
        voice = (f"I read the bench before I read the score. In Week 12, {on(lu['team'])} lost by "
                 f"{word(lu['margin'])} with {word(n_won)} bench {plural(n_won, 'player')} who could have won it for him. "
                 f"A league remembers a game like that longer than it remembers the final score, so I write it down.")
    finals_ed = (f"I also keep the league's long memory. {on(loser)} has played in {word(len(lf['finals']))} finals, "
                 f"more than anyone else in the {LEAGUE.replace('The ', '')}, and lost all {word(len(lf['finals']))}: "
                 f"{lost_list}. {loser_ed}, so the paragraph about a "
                 f"{ORD_WORDS[len(lf['finals']) + 1]} final is half written, just in case, and I have left the score blank.")
    fscale = max(s_["final"]["winner_score"] for s_ in lf["finals"])
    finals_chart = bar_chart(
        [it for s_ in lf["finals"] for it in (
            {"head": f"{s_['year']} final"},
            {"label": tn(s_["champion"]), "value": str(s_["final"]["winner_score"]), "frac": s_["final"]["winner_score"] / fscale,
             "tip": f"{s_['year']}: {tn(s_['champion'])} {s_['final']['winner_score']}", "alt": True},
            {"label": tn(loser), "value": str(s_["final"]["loser_score"]), "frac": s_["final"]["loser_score"] / fscale,
             "tip": f"{s_['year']}: {tn(loser)} {s_['final']['loser_score']}"})],
        f"{on(loser)}'s {word(len(lf['finals']))} lost finals",
        f"For each final {on(loser)} lost, two bars: the champion's score, then his. " + " ".join(
            f"{s_['year']}: {tn(s_['champion'])} {s_['final']['winner_score']}, {tn(loser)} {s_['final']['loser_score']}."
            for s_ in lf["finals"]))
    body = f"""<section>
<h1>{esc(EDITOR)} edits the Harbor Twelve paper</h1>
<p class="for">{esc(EDITOR)} is a made-up editor for a made-up league. Each league that signs up gets its own editor, with a name and a voice picked to fit that league.</p>
<p>I write the preview before each playoff round and the recap after it. {esc(voice)}</p>
<p>{esc(finals_ed)}</p>
<h3>{esc(on(loser))}'s lost finals</h3>
<p class="byline">In each pair the champion's score is the top bar, drawn in the accent color, and {esc(on(loser))}'s is the bottom bar.</p>
{finals_chart}
<p>If a sentence of mine can't be checked against the league's own data, it does not run.</p>
</section>
<section>
<h2>How I work</h2>
<ul>
<li>Every score, record and player total comes from the league's own data. In this sample, every page is printed from one season file, so the standings, the scores and the records agree everywhere.</li>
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
    card_finals = bar_chart(
        [{"label": f"{s_['year']} final, lost to {on(s_['champion'])}",
          "value": f"{s_['final']['loser_score']}-{s_['final']['winner_score']}",
          "frac": s_["final"]["loser_score"] / fscale, "tick": s_["final"]["winner_score"] / fscale,
          "tip": f"{s_['year']}: {tn(loser)} {s_['final']['loser_score']}, {tn(s_['champion'])} {s_['final']['winner_score']}"}
         for s_ in lf["finals"]],
        f"{on(loser)}'s {word(len(lf['finals']))} lost finals",
        f"One bar per final {on(loser)} lost: the bar is his score, the short mark across it the champion's. " + " ".join(
            f"{s_['year']}: {tn(loser)} {s_['final']['loser_score']}, {tn(s_['champion'])} {s_['final']['winner_score']}."
            for s_ in lf["finals"]))
    ed_head = f"{EDITOR}, the editor who keeps the league's long memory"
    card("editor", "Made-up sample league · The editor", ed_head,
         f'<div><p class="cap">{esc(on(loser))}\'s {word(len(lf["finals"]))} lost finals</p><div class="zoom">{card_finals}</div>'
         f'<p class="cap sub">Bar: his score. Mark: the winner\'s.</p></div>',
         f"{ed_head}. A bar chart of {on(loser)}'s {word(len(lf['finals']))} lost finals, his score against the champion's. "
         f"A made-up editor for a made-up sample league.")
    page("sample/editor/index.html", f"The editor: {EDITOR}",
         "How the made-up editor of the League Desk sample league works.",
         f"{esc(LEAGUE)} · The editor", body, NOTE_SAMPLE, og="editor")

    # ================================================================ offer
    feat = sim["feature"]
    p4, p6 = pieces(4), pieces(6)
    r1 = render_round_one(d, a, sim)
    pairs = [f"{on(w_)} over {on(l_)}" for w_, l_ in zip(r1["winners"], r1["losers"])]
    recap_desc = (f"The recap of the first playoff round, {join_and(pairs)}, with each game's all-time head to head, "
                  f"each owner's past finals and the league's record book after Week 14.")

    def series_s(sf):
        lead_, trail_, lw_, lt_ = sf
        return (f"{on(lead_)} and {on(trail_)} are {lw_}-{lt_}" if lw_ == lt_ else
                f"{on(lead_)} leads {on(trail_)} {lw_}-{lt_}")
    paper_line = ("The sample recap shows all three: the four owners' past titles and finals, the league's record "
                  f"book after Week 14, and the all-time series in each game ({'; '.join(series_s(x) for x in r1['series'])}).")
    body = f"""<section class="top">
<h1>A newspaper for your fantasy league's playoffs</h1>
<p class="for">For fantasy football commissioners on Sleeper or ESPN. League Desk writes it from your league's own data, and the pages start with your league's next playoff round after you confirm.</p>
<p class="price">$200 for the whole playoff run</p>
<p class="ask">If you'd want it for your league this year, comment, reply or message "in" on the post that sent you here.</p>
<p class="status">{STATUS}</p>
</section>
<section id="sample">
<h2>Sample pieces from a made-up league</h2>
<p class="label">The Harbor Twelve is made up, and its Week 13 and playoff games are simulated from the same rosters.</p>
<p class="lede"><a href="{R1_PATH.rsplit('index.html', 1)[0]}">A playoff recap from the sample league</a></p>
<p>{esc(recap_desc)}</p>
<p class="label" id="feature">Part of the championship feature League Desk wrote for the Harbor Twelve, from the same simulated playoff.</p>
<blockquote><p class="kicker">{esc(feat['head'])}</p>{''.join(f'<p>{esc(p)}</p>' for p in feat['paras'])}</blockquote>
<figure class="poster-fig">{poster(sim, d)}<figcaption class="byline">The poster that runs with the championship feature: the champion's mark and his road through the bracket, each bar drawn to scale.</figcaption></figure>
</section>
<section>
<h2>What makes it your league's paper</h2>
<p>Every piece League Desk writes carries your league's own history: past champions, records, and the head-to-head record between the teams playing.</p>
<p>{esc(paper_line)}</p>
</section>
<section>
<h2>What your league gets</h2>
<ul>
<li>A recap after each playoff round, by 9 a.m. Eastern the Tuesday after.</li>
<li>A preview of that round's biggest game, by 9 a.m. Eastern Thursday.</li>
<li>A championship feature, by 9 a.m. Eastern the Tuesday after the final. It takes the place of the final's recap.</li>
<li>That comes to {word(p4)} pieces for a 4-team bracket and {word(p6)} for a 6-team bracket.</li>
</ul>
</section>
<section>
<h2>How it works</h2>
<ol>
<li>Comment, reply or message "in" on the post that sent you here.</li>
<li>By December 9, we tell you whether League Desk runs this year.</li>
<li>If it runs and you confirm, you send your league ID from Sleeper or ESPN.</li>
</ol>
</section>
<section>
<h2>See the sample league</h2>
<p>{esc(LEAGUE)} is made up. Its playoff pieces are the first-round recap and the championship feature above; the league home has the standings, the playoff picture and every past final.</p>
<ul class="inline">
<li><a href="#feature">The championship feature, above</a></li>
<li><a href="sample/">League home: standings, playoff picture, past champions</a></li>
<li><a href="sample/editor/">The editor</a></li>
</ul>
<h3>How the season led here</h3>
<ul class="inline">
<li><a href="sample/recap/">Week 12 recap</a></li>
<li><a href="sample/preview/">Week 13 preview</a></li>
</ul>
</section>"""
    jsonld = {"@context": "https://schema.org", "@type": "Service", "name": "League Desk playoff run",
              "serviceType": "Fantasy football league playoff recaps and previews",
              "offers": {"@type": "Offer", "price": "200", "priceCurrency": "USD"}}
    of_head = "A newspaper for your fantasy league's playoffs, $200"
    card("offer", "Playoff edition · Made-up sample league", of_head,
         f'<div class="posterbox">{poster(sim, d, card=True)}</div>',
         f"{of_head} for the whole playoff run. The championship poster from the made-up sample league: "
         f"{tn(sim['champion'])}, {SEASON} champion.")
    page("index.html", "League Desk: a newspaper for your league's playoffs",
         "League Desk writes up your fantasy football league's playoff run from your Sleeper or ESPN league's own data. $200 for the whole playoff run.",
         "Playoff edition", body, NOTE_OFFER, jsonld=jsonld, offer_link=False, og="offer")

    # ================================================================ privacy
    body = ("<section>\n<h1>Privacy notice</h1>\n"
            + "".join(f"<p>{esc(x)}</p>\n" for x in privacy_paragraphs())
            + '<p class="inline"><a href="../">Back to the League Desk offer</a></p>\n</section>\n'
            + '<section>\n<h2>At a glance</h2>\n<figure class="priv-fig">' + privacy_graphic()
            + '<figcaption class="byline">Drawn from the notice above. The site\'s host, GitHub Pages, '
              'also keeps standard visitor logs, such as IP addresses, for security.</figcaption></figure>\n</section>')
    pv_card = "What the League Desk test keeps, and for how long"
    card("privacy", "The League Desk test · Privacy notice", pv_card,
         f'<div class="zoom">{privacy_graphic()}</div>',
         f"{pv_card}. Kept if you say you're in: your name, how you reached us, your reply and your league ID. "
         f"Never: forms, cookies, tracking, selling or sharing. Deleted within 30 days after the test ends.")
    page("privacy/index.html", "League Desk privacy notice",
         "What the League Desk test keeps and for how long.",
         "Privacy notice", body, NOTE_OFFER, offer_link=False, og="privacy")
    return {"featured": [fa, fb], "comeback": cb, "scenarios": scen, "scenarios_ok": ok,
            "history_line": hist_line, "tiebreak_lines": tb_lines, "shapes": assigned, "lines": glines,
            "lineup": lineup, "top_player": best, "awards12": aw12, "top_tied": tied, "paths": paths, "round1": r1,
            "paper_line": paper_line}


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
    add_projections(wk13 + games, rosters, seed + 31)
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
    p1 = (f"{team_owner(champ)} beat {team_owner(runner)} {sc(cs, rs)} in the Week 16 final, and {on(champ)} has "
          + ("his first title. " if not prior else f"his {ORD_WORDS.get(len(prior) + 1, ordinal(len(prior) + 1))} title. ")
          + (f"The {top['name']} defense led the way with {top['pts']}" if top["pos"] == "DEF" else
             f"{top['name']} led the way with {top['pts']} at {POS_WORD[top['pos']]}") + f"; {on(runner)}'s best was "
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


def tiebreak_from_games(games, n=N):
    """The standings order worked out again straight from the game list, without tally or
    order_group: wins first, then TIEBREAK read literally, one place at a time."""
    wins = {t: 0 for t in range(n)}
    pts = {t: 0 for t in range(n)}
    for g in games:
        pts[g["a"]] += g["sa"]; pts[g["b"]] += g["sb"]
        wins[g["a"] if g["sa"] > g["sb"] else g["b"]] += 1

    def h2h_pct(t, still):
        won = lost = 0
        for g in games:
            if {g["a"], g["b"]} <= set(still) and t in (g["a"], g["b"]) and g["a"] != g["b"]:
                if (g["sa"] > g["sb"]) == (g["a"] == t):
                    won += 1
                else:
                    lost += 1
        return won / (won + lost) if won + lost else 0.5

    def who_takes_place(still):
        pcts = {t: h2h_pct(t, still) for t in still}
        top = [t for t in still if pcts[t] == max(pcts.values())]
        if len(top) == 1:
            return top[0]
        if len(top) < len(still):
            return who_takes_place(top)
        return sorted(still, key=lambda t: (-pts[t], t))[0]

    order = []
    for level in sorted(set(wins.values()), reverse=True):
        still = [t for t in range(n) if wins[t] == level]
        while still:
            t = who_takes_place(still)
            order.append(t)
            still.remove(t)
    return order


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
    # with points for open, any of the three can be placed first; head to head then settles the other two
    assert sorted(standings_orders(w, h2h, pf, pf_known=False, n=3)) == [[0, 1, 2], [1, 2, 0], [2, 0, 1]]
    # two teams: head to head beats points for
    _, _, _, _, h2h = tally(mk([(1, 0)], 2), 2)
    assert standings_orders([1, 1], h2h, [500, 100], n=2) == [[1, 0]], "two-team h2h"
    # two teams split 1-1: points for
    _, _, _, _, h2h = tally(mk([(1, 0), (0, 1)], 2), 2)
    assert standings_orders([1, 1], h2h, [500, 100], n=2) == [[0, 1]], "split"
    # three teams, one sweeps, the other two split by their own game (restart)
    _, _, _, _, h2h = tally(mk([(0, 1), (0, 2), (2, 1)], 3), 3)
    assert standings_orders([1, 1, 1], h2h, [100, 300, 200], n=3) == [[0, 2, 1]], "restart"
    # one team placed, then the rule starts again: 3 trails 1 among all four, but leads among the three left
    _, _, _, _, h2h = tally(mk([(0, 3), (0, 3), (0, 3), (3, 1), (3, 2), (1, 2), (1, 0)], 4), 4)
    assert standings_orders([1] * 4, h2h, [1, 2, 3, 4], n=4) == [[0, 3, 1, 2]], "place one, restart"
    # head to head leaves two level at the top: the rule runs between just them (never met, so points for)
    _, _, _, _, h2h = tally(mk([(0, 2), (0, 3), (1, 2), (1, 3), (2, 3)], 4), 4)
    notes = []
    assert standings_orders([1] * 4, h2h, [100, 300, 200, 400], notes=notes, n=4) == [[1, 0, 2, 3]], "narrow"
    assert [(k, p) for k, _, _, p in notes] == [("h2h", None), ("pf", 1), ("h2h", 0), ("h2h", 2)], notes
    # four teams, never met: points for
    _, _, _, _, h2h = tally([], 4)
    assert standings_orders([0] * 4, h2h, [4, 3, 2, 1], n=4) == [[0, 1, 2, 3]]

    # the real standings: every tied group recomputed from the games alone
    assert a["order"] == tiebreak_from_games(d["games"]), "after Week 12"
    # piece counts on the offer: previews every round, recaps all but the final, one feature
    assert (pieces(4), pieces(6), pieces(8)) == (4, 6, 6)
    # name pairing: alliterative pairs are swapped apart
    paired = pair_names(["Quinn", "Ben", "Carl"], ["Quinlan", "Bain", "Cash"])
    assert not any(alliterative(*n.split()) for n in paired)
    assert sorted(n.split()[1] for n in paired) == ["Bain", "Cash", "Quinlan"]
    # record book: ties are listed once per holder
    fake = {"history": [{"year": 2000, "champion": 0, "runner_up": 1, "seeds": list(range(SEATS)),
                         "final": {"winner_score": 100, "loser_score": 60},
                         "games": [{"season": 2000, "week": 1, "a": 0, "b": 1, "sa": 120, "sb": 40, "type": "regular"},
                                   {"season": 2000, "week": 2, "a": 2, "b": 3, "sa": 40, "sb": 120, "type": "regular"},
                                   {"season": 2000, "week": 16, "a": 0, "b": 1, "sa": 100, "sb": 60, "type": "final"}]}],
            "games": []}
    fb = dict(record_book(fake))
    assert len(fb["Highest score"]) == 2 and len(fb["Lowest score"]) == 2 and len(fb["Widest final"]) == 1
    assert {e["who"] for e in fb["Lowest score"]} == {1, 2}
    # names: no player's first name and surname start with the same letter
    assert not any(alliterative(*p["name"].split()) for r in d["rosters"] for p in r if p["pos"] != "DEF")
    # names: every player name, first name and surname is unique in the league
    allp = [p["name"] for r in d["rosters"] for p in r if p["pos"] != "DEF"] + [d["spare_name"]]
    assert len({n.split()[0] for n in allp}) == len(allp)
    assert len({n.split()[1] for n in allp}) == len(allp)
    owners = {o for _, o in TEAMS} | set(EDITOR.split())
    assert not ({n.split()[0] for n in allp} | {n.split()[1] for n in allp}) & owners


def text_of(path):
    return html.unescape(re.sub(r"<[^>]+>", " ", (SITE / path).read_text(encoding="utf-8"))).replace("\u00a0", " ")


def table_cells(path):
    """Every table cell on a page, as plain text, with the table's class."""
    src = (SITE / path).read_text(encoding="utf-8")
    out = []
    for m in re.finditer(r'<table(?: class="([^"]*)")?>(.*?)</table>', src, re.S):
        for row in re.findall(r"<tr>(.*?)</tr>", m.group(2), re.S):
            cells = [html.unescape(re.sub(r"<[^>]+>", " ", c)).strip()
                     for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
            out.append((m.group(1) or "", cells))
    return out


SAMPLE_PAGES = ("sample/index.html", "sample/recap/index.html", "sample/preview/index.html", "sample/editor/index.html",
                R1_PATH)


def record_book_checks(d):
    """Every record-book line against every game and every table on the sample pages."""
    rb = dict(record_book(d))
    hf = history_facts(d)
    sides = [x[0] for x in hf["scores"]]
    hi, lo = max(sides), min(sides)
    assert [e["s"] for e in rb["Highest score"]] == [hi] * sides.count(hi)
    assert [e["s"] for e in rb["Lowest score"]] == [lo] * sides.count(lo)
    assert lo > FLOOR, "a clipped score would be the record low"
    finals = [g for g in hf["all_games"] if g["type"] == "final"]
    wide = max(abs(g["sa"] - g["sb"]) for g in finals)
    assert len(rb["Widest final"]) == sum(1 for g in finals if abs(g["sa"] - g["sb"]) == wide)
    pairs = {frozenset((g["sa"], g["sb"])) for g in hf["all_games"]}
    seen = 0
    for path in SAMPLE_PAGES:
        for cls, cells in table_cells(path):
            for c in cells:
                for x, y in re.findall(r"(\d{2,3})\u2011(\d{2,3})", c):
                    x, y = int(x), int(y)
                    if max(x, y) < 30:
                        continue  # a won-lost record, not a score
                    seen += 1
                    assert frozenset((x, y)) in pairs, (path, c)
                    assert lo <= min(x, y) and max(x, y) <= hi, (path, c)
                    if cls == "champs":
                        assert abs(x - y) <= wide, (path, c)
            if cls == "records":
                label, who, score, when = cells
                if label == "Record":
                    continue
                e = next(e for e in rb[label] if f"{e['s']}\u2011{e['o']}" == score and when == f"Week {e['week']}, {e['season']}")
                assert who == f"{on(e['who'])} vs {on(e['vs'])}"
    assert seen > 50, seen
    rows = [c for cls, c in table_cells("sample/index.html") if cls == "records" and c[0] != "Record"]
    assert len(rows) == sum(len(v) for v in rb.values())


def round_one_checks(d, a, sim, info):
    """The simulated first round against everything the other pages say."""
    r1 = info["round1"]
    f = r1["facts"]
    rem = d["remaining"]
    # Week 13: six games, the twelve teams once each, the same pairs the preview lists
    assert [tuple(sorted((g["a"], g["b"]))) for g in sim["week13"]] == [tuple(sorted(p)) for p in rem]
    w, l = f["w"], f["l"]
    assert sum(w) == sum(l) == N // 2 * REG_WEEKS == 78
    # standings and seeds: one order, the same one the championship simulation used
    assert f["order"] == sim["order"] and r1["seeds"] == sim["seeds"] == f["order"][:SEATS]
    # the Week 13 results are one of the outcomes the Week 12 enumeration covered, and the
    # final order is one of the orders it allowed for that outcome
    res = tuple(0 if winner_of(g)[0] == p[0] else 1
                for p in rem for g in sim["week13"] if {g["a"], g["b"]} == set(p))
    row = next(r for r in a["rows12"] if r[0] == res)
    assert f["order"] in row[2]
    for t in range(N):
        st = a["status12"][t]
        if st["playoff"] == "clinched":
            assert t in r1["seeds"], on(t)
        if st["playoff"] == "eliminated":
            assert t not in r1["seeds"], on(t)
        if st["bye"] == "clinched":
            assert r1["seeds"].index(t) < BYES, on(t)
        if st["bye"] == "eliminated" and t in r1["seeds"]:
            assert r1["seeds"].index(t) >= BYES, on(t)
    # the preview's "who the winner plays" table has the row that happened
    fi = a["featured_index"]
    win13 = next(winner_of(g)[0] for g in sim["week13"] if {g["a"], g["b"]} == set(rem[fi]))
    seed_w = r1["seeds"].index(win13) + 1
    opp = r1["seeds"][FIRST_ROUND[seed_w] - 1] if seed_w in FIRST_ROUND else None
    relevant, paths = winner_paths(d, a, fi)
    assert paths == info["paths"]
    key = (win13, tuple((i, res[i]) for i in relevant))
    assert (seed_w, opp) in paths[key], (seed_w, opp)
    # round one is seed 3 against 6 and seed 4 against 5, the semifinals reseed
    seeds = r1["seeds"]
    assert {frozenset((g["a"], g["b"])) for g in r1["r1"]} == {frozenset((seeds[2], seeds[5])), frozenset((seeds[3], seeds[4]))}
    assert [frozenset(p) for p in r1["semis"]] == [frozenset((g["a"], g["b"])) for g in sim["games"] if g["week"] == 15]
    # no new score breaks a record-book line, through the simulated final
    for g in sim["week13"] + sim["games"]:
        assert g["sa"] != g["sb"]
        for t, sc_ in ((g["a"], g["sa"]), (g["b"], g["sb"])):
            assert sc_ == sum(x["pts"] for x in g["box"][str(t)] if x["slot"])
    rb = record_book(d)
    assert record_book({"history": d["history"], "games": d["games"] + sim["week13"] + sim["games"]}) == rb
    # the page against its own data and the other pages
    txt = text_of(R1_PATH)
    home = text_of("sample/index.html")
    for t in seeds:
        assert f"{w[t]}‑{l[t]}" in txt
    seed_cells = [c for cls, c in table_cells(R1_PATH) if cls == "seeds" and c[0] != "No."]
    assert [int(c[0]) for c in seed_cells] == list(range(1, SEATS + 1))
    assert [c[1].split("  ")[0].replace("‑", "-").strip() for c in seed_cells] == [tn(t) for t in seeds]
    rec_cells = [c for cls, c in table_cells(R1_PATH) if cls == "records" and c[0] != "Record"]
    home_rec = [c for cls, c in table_cells("sample/index.html") if cls == "records" and c[0] != "Record"]
    assert rec_cells == home_rec
    # head to head, counted again from the raw games
    raw = [g for s_ in d["history"] for g in s_["games"]] + d["games"] + sim["week13"] + r1["r1"]
    for g in r1["r1"]:
        x, y = g["a"], g["b"]
        m = [h for h in raw if {h["a"], h["b"]} == {x, y}]
        wx = sum(1 for h in m if (h["sa"] > h["sb"]) == (h["a"] == x))
        wy = len(m) - wx
        hi_, lo_ = max(wx, wy), min(wx, wy)
        assert re.search(rf"Since {FIRST_SEASON}, (\w+ leads \w+|\w+ and \w+ are) {hi_}\u2011{lo_}\b", txt), (on(x), on(y), hi_, lo_)
    # titles and lost finals agree with the champions table on the home page
    champs = [c for cls, c in table_cells("sample/index.html") if cls == "champs" and c[0] != "Year"]
    for g in r1["r1"]:
        for t in (g["a"], g["b"]):
            won = sorted(int(c[0]) for c in champs if c[1] == on(t))
            lost = sorted(int(c[0]) for c in champs if c[4] == on(t))
            if won:
                assert f"{on(t)} has won the title" in txt and f"({', '.join(map(str, won))})" in txt, on(t)
            if lost:
                assert f"({', '.join(map(str, lost))})" in txt, on(t)
            if not won and not lost:
                assert f"{on(t)} has never reached a final" in txt
    # the championship excerpt's lost finals for the champion match
    champ = sim["champion"]
    lost_c = [s_["year"] for s_ in d["history"] if s_["runner_up"] == champ]
    if lost_c and champ in r1["winners"] + r1["losers"]:
        assert f"({', '.join(map(str, lost_c))})" in txt
    # the round-one page never gives away Week 15 or 16
    for g in sim["games"]:
        if g["week"] >= 15:
            assert f"{max(g['sa'], g['sb'])}‑{min(g['sa'], g['sb'])}" not in txt.replace(" ", "")
    assert f"Week 15, {SEASON}" not in txt and f"Week 16, {SEASON}" not in txt and "champion" not in txt.split("How the season led here")[0].lower().replace("every past champion", "")
    # every fact the offer's history paragraph names is on the round-one page
    for lead_, trail_, lw_, lt_ in r1["series"]:
        assert f"{lw_}‑{lt_}" in txt
    assert "record book" in txt and "Nothing in Week 13 or the first round changed" in txt
    # sample label on the page
    assert "simulated" in txt and NOTE_SAMPLE in txt


def tiebreak_checks(d, a, sim, info):
    """Every standing and seed on every page against TIEBREAK, recomputed from the games alone."""
    by_name = {tn(t): t for t in range(N)}
    # after Week 12: the standings table on the sample home, and the seats the preview names
    exp12 = tiebreak_from_games(d["games"])
    assert a["order"] == exp12
    rows = [c for cls, c in table_cells("sample/index.html") if cls == "standings" and c[0] != "#"]
    assert [int(c[0]) for c in rows] == list(range(1, N + 1))
    got12 = [by_name[c[1].split("  ")[0].replace("‑", "-").strip()] for c in rows]
    assert got12 == exp12, ([on(t) for t in got12], [on(t) for t in exp12])
    prev = text_of("sample/preview/index.html")
    for t in range(N):
        for m in re.finditer(re.escape(tn(t).replace("-", "‑")) + r" \(\d+‑\d+, seat (\d+)\)", prev):
            assert int(m.group(1)) == exp12.index(t) + 1, (on(t), m.group(0))
    # after Week 13: the seeds on the playoff page and in the simulation
    reg = d["games"] + sim["week13"]
    exp13 = tiebreak_from_games(reg)
    assert sim["order"] == exp13 and info["round1"]["seeds"] == exp13[:SEATS]
    seed_rows = [c for cls, c in table_cells(R1_PATH) if cls == "seeds" and c[0] != "No."]
    assert [by_name[c[1].split("  ")[0].replace("‑", "-").strip()] for c in seed_rows] == exp13[:SEATS]
    # every tie group at each level, listed in the order the printed rule gives
    for games, order in ((d["games"], exp12), (reg, exp13)):
        wins = defaultdict(list)
        for t in order:
            wins[sum(1 for g in games if winner_of(g)[0] == t)].append(t)
        for level, group in wins.items():
            if len(group) > 1:
                assert group == [t for t in tiebreak_from_games(games) if t in group], (level, [on(t) for t in group])
    # every past season's seeds
    for s_ in d["history"]:
        assert s_["seeds"] == tiebreak_from_games([g for g in s_["games"] if g["type"] == "regular"])[:SEATS], s_["year"]
    # the rule itself, printed in full on the three pages that show standings or seeds
    for path in ("sample/index.html", "sample/preview/index.html", R1_PATH):
        assert " ".join(TIEBREAK.split()) in " ".join(text_of(path).split()), path
    # nav: Recap is the playoff recap; the Week 12 recap is still linked from "How the season led here"
    for path in ("index.html", "sample/index.html", "sample/recap/index.html", "sample/preview/index.html",
                 "sample/editor/index.html", R1_PATH, "privacy/index.html"):
        src = (SITE / path).read_text(encoding="utf-8")
        nav = re.search(r"<nav[^>]*>(.*?)</nav>", src, re.S).group(1)
        href = re.search(r'<a href="([^"]*)"[^>]*>Recap</a>', nav).group(1)
        assert (SITE / path).parent.joinpath(href).resolve() == (SITE / "sample/playoffs/round-1").resolve(), (path, href)
    r1src = (SITE / R1_PATH).read_text(encoding="utf-8")
    led = r1src[r1src.index("How the season led here"):]
    assert '<a href="../../recap/">Week 12 recap</a>' in led
    # the bench note, from the box score
    b = info["round1"]["bench"]
    box = b["game"]["box"][str(b["team"])]
    assert b["bench"] in box and not b["bench"]["slot"] and b["starter"] in box and b["starter"]["slot"]
    assert b["gain"] == b["bench"]["pts"] - b["starter"]["pts"] == max(
        best_swap(g, t)[0] for g in info["round1"]["r1"] for t in (g["a"], g["b"]) if best_swap(g, t))
    assert b["line"] in text_of(R1_PATH).replace("‑", "-") or b["line"].replace("-", "‑") in text_of(R1_PATH)


def page_checks(info, d):
    # six game lines, six shapes, no shared opening
    shapes = [s for s, _ in info["lines"].values()]
    assert len(set(shapes)) == len(shapes) == 6, shapes
    opens = [" ".join(t.split()[:3]) for _, t in info["lines"].values()]
    assert len(set(opens)) == len(opens), opens
    assert info["lineup"] is not None
    # no more than two game lines end on a standings sentence
    standings = re.compile(r"playoff|bye|seat|eliminated|is out|season\b")
    endings = [re.split(r"(?<=[.])\s+(?=[A-Z])", t)[-1] for _, t in info["lines"].values()]
    assert sum(1 for e in endings if standings.search(e)) <= 2, endings
    record_book_checks(d)

    offer = text_of("index.html")
    first = re.search(r'<section class="top">(.*?)</section>', (SITE / "index.html").read_text(encoding="utf-8"), re.S).group(1)
    assert STATUS in html.unescape(first)
    assert offer.count("charged") == 1 and "Nothing is charged now." in offer
    assert not re.search(r"\b(refund\w*|pay|paid|payment\w*|card|invoice|deposit|billing|access)\b", offer, re.I), \
        re.search(r"\b(refund\w*|pay|paid|payment\w*|card|invoice|deposit|billing|access)\b", offer, re.I)
    assert "Week 15" not in offer and "Yahoo" not in offer
    for need in ("A recap after each playoff round, by 9 a.m. Eastern the Tuesday after.",
                 "A preview of that round's biggest game, by 9 a.m. Eastern Thursday.",
                 "A championship feature, by 9 a.m. Eastern the Tuesday after the final.",
                 f"{word(pieces(4))} pieces for a 4-team bracket and {word(pieces(6))} for a 6-team bracket",
                 "the pages start with your league's next playoff round after you confirm",
                 "What makes it your league's paper"):
        assert need in offer, need
    assert 'href="#feature"' in (SITE / "index.html").read_text(encoding="utf-8")
    # the history section talks only about League Desk: no other product, no free version
    paper = html.unescape(re.search(r"<h2>What makes it your league's paper</h2>(.*?)</section>",
                                    (SITE / "index.html").read_text(encoding="utf-8"), re.S).group(1))
    assert not re.search(r"\b(free|apps?|other|instead|unlike|than)\b", paper, re.I), paper
    assert not re.search(r"\b(free|apps?)\b", offer, re.I)
    for need in ("past champions", "records", "head-to-head record between the teams playing"):
        assert need in paper, need
    # the main sample comes before the championship excerpt, and the season links stay
    src = (SITE / "index.html").read_text(encoding="utf-8")
    assert src.index('href="sample/playoffs/round-1/">A playoff recap from the sample league<') < src.index('id="feature"')
    assert "How the season led here" in offer and 'href="sample/recap/"' in src and 'href="sample/preview/"' in src
    assert 'href="playoffs/round-1/"' in (SITE / "sample/index.html").read_text(encoding="utf-8")
    priv = text_of("privacy/index.html")
    # the notice on the page is word for word the packet's field 9 quote
    src_priv = (SITE / "privacy/index.html").read_text(encoding="utf-8")
    body_priv = re.search(r"<h1>Privacy notice</h1>(.*?)<p class=\"inline\">", src_priv, re.S).group(1)
    page_notice = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", body_priv)).split())
    assert page_notice == PRIVACY_NOTICE, page_notice
    if PACKET.exists():
        field9 = re.search(r"^## 9\. Privacy notice\n(.*?)^## 10\.", PACKET.read_text(encoding="utf-8"), re.S | re.M).group(1)
        quoted = re.findall(r'"([^"]+)"', field9)
        assert len(quoted) == 1, quoted
        assert page_notice == " ".join(quoted[0].split()), "privacy notice differs from packet field 9"
        print("privacy: page matches packet field 9 word for word")
    else:
        print("privacy: PACKET NOT FOUND, compared with the copy in PRIVACY_NOTICE only")
    for need in ("your name", "how you reached us", "your reply", "league ID"):
        assert need in priv, need
    assert not re.search(r"\b(payment|card|access|password)\b", priv, re.I)

    home = text_of("sample/index.html")
    lede = re.search(r'<p class="lede">(.*?)</p>', (SITE / "sample/index.html").read_text(encoding="utf-8")).group(1)
    assert "commissioner" in lede
    # bye clinch notes carry the head-to-head results behind them
    for line in re.findall(r"clinched a first-round bye;[^.]*\.", home):
        assert re.search(r"lost to \w+ \d+\u2011\d+ in Week \d+", line), line
    # the lost-finals story matches the champions table
    lf = lost_finals(d)
    runner_col = [c[4] for cls, c in table_cells("sample/index.html") if cls == "champs" and c[0] != "Year"]
    n_lost = runner_col.count(on(lf["owner"]))
    assert n_lost == len(lf["finals"]) and n_lost > max(runner_col.count(on(t)) for t in range(N) if t != lf["owner"])
    for path in ("sample/index.html", "sample/editor/index.html"):
        assert f"{on(lf['owner'])} has played in {word(n_lost)} finals" in text_of(path).replace("He has played", f"{on(lf['owner'])} has played"), path
    prev = text_of("sample/preview/index.html")
    if "never met in the playoffs" in prev:
        assert "Their playoff games" in prev

    for path in ("index.html", R1_PATH, "sample/index.html", "sample/recap/index.html", "sample/preview/index.html",
                 "sample/editor/index.html", "privacy/index.html"):
        txt = (SITE / path).read_text(encoding="utf-8")
        assert "\u2014" not in txt and "\u2013" not in txt, path
        assert 'name="robots" content="noindex' in txt, path
        assert "John" not in txt, path
        for h in re.findall(r"<h[123]>(.*?)</h[123]>", txt):
            for name in HYPHEN_TEAMS:
                assert name not in html.unescape(h), (path, h)
        plain = re.sub(r"<[^>]+>", " ", txt)
        # no player first name or surname appears for two different players on one page
        allp = [p["name"] for r in d["rosters"] for p in r if p["pos"] != "DEF"] + [d["spare_name"]]
        present = [n for n in allp if n in plain]
        firsts = [n.split()[0] for n in present]
        lasts = [n.split()[1] for n in present]
        assert len(set(firsts)) == len(firsts) and len(set(lasts)) == len(lasts), path


ALL_PAGES = ("index.html", "sample/index.html", "sample/recap/index.html", "sample/preview/index.html",
             "sample/editor/index.html", R1_PATH, "privacy/index.html")


def page_awards(path, start, end=None):
    """The cards a page prints, read back from their data attributes: {award: (who, value)}."""
    src = (SITE / path).read_text(encoding="utf-8")
    src = src[src.index(start):src.index(end) if end else None]
    out = {}
    for m in re.finditer(r'data-award="([^"]+)" data-who="([^"]*)" data-value="([^"]*)"', src):
        out[m.group(1)] = (html.unescape(m.group(2)).split("|"), m.group(3))
    perf = src[src.index("<h3>Team performance</h3>"):]
    perf = perf[:perf.index("</svg>")]
    out["performance"] = [html.unescape(x) for x in re.findall(r'<g data-team="([^"]+)"', perf)]
    return out, src


def cards_json(aw):
    team = lambda lst: [{"team": tn(r["team"]), "score": r["score"], "proj": r["proj10"] / 10, "max": r["max"],
                         "pct": float(pct_s(r["pct"]))} for r in lst]
    pl = lambda c: c and {"name": c["pick"]["x"]["name"], "team": tn(c["pick"]["team"]), "opp": tn(c["pick"]["opp"]),
                          "pts": c["pick"]["x"]["pts"], "proj": c["pick"]["x"]["proj"]}
    return {k: team(aw[k]) for k in ("best_team", "worst_team", "best_manager", "worst_manager", "high_loss",
                                     "low_win", "over", "under", "performance")} | {
        "players": {p: pl(aw["players"][p]) for p in POS_ORDER}, "bench": {p: pl(aw["bench"][p]) for p in POS_ORDER}}


def art_checks(d, sim, info):
    """Rubric P11 and P12: the box scores behind the cards, every card recomputed, the art's rules."""
    every = d["games"] + sim["week13"] + sim["games"]
    # team score is the sum of its starters, every week, and every lineup is legal
    for g in every:
        for t in (g["a"], g["b"]):
            box = g["box"][str(t)]
            st = [x for x in box if x["slot"]]
            assert team_score(g, t) == sum(x["pts"] for x in st), (g["week"], tn(t))
            assert sorted(x["slot"] for x in st) == sorted(LINEUP), (g["week"], tn(t))
            assert all(x["pos"] == x["slot"] or (x["slot"] == "FLEX" and x["pos"] in FLEX_OK) for x in st)
            assert legal_lineup(st) and len(box) == len(ROSTER_SHAPE)
            assert all(isinstance(x.get("proj"), float) and x["proj"] > 0 for x in box)
            # the max lineup is the true max under the roster rules: brute force agrees, and it is
            # never below what was started
            mx, picks = max_lineup(box)
            assert mx == brute_max(box) >= team_score(g, t), (g["week"], tn(t))
            assert legal_lineup([x for _, x in picks])
    # max_lineup on cases made to trip it: the FLEX must go to the best RB, WR or TE left over
    mk_ = lambda pos, pts: {"name": f"{pos}{pts}", "pos": pos, "pts": pts}
    case = [mk_("QB", 20), mk_("QB", 25), mk_("RB", 10), mk_("RB", 9), mk_("RB", 8), mk_("WR", 30), mk_("WR", 2),
            mk_("WR", 1), mk_("TE", 15), mk_("TE", 14), mk_("K", 5), mk_("DEF", 7)]
    assert max_lineup(case)[0] == brute_max(case) == 25 + 10 + 9 + 30 + 2 + 15 + 14 + 5 + 7
    assert dict(max_lineup(case)[1])["FLEX"]["name"] == "TE14"
    # every card on the Week 12 recap and the first-round recap, worked out again a second way
    for path, games, start in (("sample/recap/index.html", [g for g in d["games"] if g["week"] == PLAYED_WEEKS], 'id="cards"'),
                               (R1_PATH, [g for g in sim["games"] if g["week"] == 14], 'id="cards"')):
        got, src = page_awards(path, start)
        want = recheck_awards(games)
        need = ["best-team", "worst-team", "best-manager", "worst-manager", "high-loss", "low-win", "over", "under"]
        need += [f"player-{p}" for p in POS_ORDER] + [k for k in want if k.startswith("bench-")]
        for k in need:
            assert k in got, (path, k)
            who, val = got[k]
            names, v = want[k]
            assert val == v, (path, k, val, v)
            if k.startswith(("player-", "bench-")):
                assert len(who) == 1 and who[0] in names, (path, k, who, names)
            else:
                assert who == names, (path, k, who, names)
            assert val.replace("-", "\u2212") in src or val in src.replace("\u2011", "-"), (path, k, val)
        assert got["performance"] == want["performance"], (path, got["performance"])
        assert len(got["performance"]) == 2 * len(games)
        for pos in POS_ORDER:
            if not any(not x["slot"] and x["pos"] == pos for g in games for t in (g["a"], g["b"]) for x in g["box"][str(t)]):
                assert f"bench-{pos}" not in got and "No team carries a bench" in src
    # standings with points for, points against and streak, on the recap and the round-one page
    full = [c for cls, c in table_cells("sample/recap/index.html") if cls == "standings full" and c[0] != "#"]
    home = [c for cls, c in table_cells("sample/index.html") if cls == "standings" and c[0] != "#"]
    norm = lambda cells: [" ".join(x.split()) for x in cells]
    assert [norm(c) for c in full] == [norm(c[:6]) for c in home], "recap standings differ from the home page"
    seeds = [c for cls, c in table_cells(R1_PATH) if cls == "seeds" and c[0] != "No."]
    reg = d["games"] + sim["week13"]
    for c in seeds:
        t = next(t for t in range(N) if c[1].replace("\u2011", "-").startswith(tn(t)))
        assert c[3] == fmt(sum(team_score(g, t) for g in reg if t in (g["a"], g["b"])))
        assert c[4] == fmt(sum(team_score(g, opp_of(g, t)) for g in reg if t in (g["a"], g["b"])))
    # every page: a share preview whose image is there at 1200 x 630, an icon, a data graphic,
    # and no photo, gradient, glow or typed color in the art
    icon = SITE / "img/icon.svg"
    assert icon.exists()
    for path in ALL_PAGES:
        src = (SITE / path).read_text(encoding="utf-8")
        tags = dict(re.findall(r'<meta (?:property|name)="((?:og|twitter):[^"]+)" content="([^"]*)"', src))
        for k in ("og:title", "og:description", "og:type", "og:url", "og:image", "og:image:width", "og:image:height",
                  "og:image:alt", "twitter:card"):
            assert tags.get(k), (path, k)
        assert tags["og:url"] == BASE_URL + path.rsplit("index.html", 1)[0], (path, tags["og:url"])
        assert tags["og:image"].startswith(BASE_URL) and tags["twitter:card"] == "summary_large_image"
        img = SITE / tags["og:image"][len(BASE_URL):]
        assert img.exists(), (path, img)
        assert png_size(img) == (1200, 630) == (int(tags["og:image:width"]), int(tags["og:image:height"])), (path, img)
        assert img.stat().st_size < 150_000, img
        assert tags.get("twitter:image") == tags["og:image"], (path, "twitter:image")
        own = next((k for k, v in OG_PAGES.items() if v == path), "offer")
        assert tags["og:image"] == BASE_URL + og_png(own), (path, tags["og:image"])
        assert (HERE / "art" / f"og-{own}.html").exists(), (path, own)
        assert re.search(r'<meta name="robots" content="noindex', src), (path, "noindex")
        assert '<link rel="icon" href="' in src and (SITE / path).parent.joinpath(
            re.search(r'<link rel="icon" href="([^"]+)"', src).group(1)).resolve() == icon.resolve()
        assert re.search(r'<svg class="(chart|poster)"', src), path
        assert not re.search(r"<img|<image|Gradient|<filter|feGaussian|drop-shadow|box-shadow", src), path
        assert not re.search(r'(fill|stroke|color)\s*[:=]\s*"?#[0-9a-fA-F]{3,8}', src), path
        for svg in re.findall(r"<svg.*?</svg>", src, re.S):
            assert "<title" in svg or 'aria-hidden="true"' in svg or 'aria-label="' in svg, (path, svg[:80])
        weight = len(src.encode()) + (SITE / "league.css").stat().st_size + icon.stat().st_size
        assert weight < 500_000, (path, weight)
    # one card per page, each its own file, each carrying art from the paper's set
    imgs = {re.search(r'<meta property="og:image" content="([^"]+)"', (SITE / p_).read_text(encoding="utf-8")).group(1)
            for p_ in OG_PAGES.values()}
    assert len(imgs) == len(OG_PAGES) == len(CARDS), imgs
    for key, c in CARDS.items():
        srcc = (HERE / "art" / f"og-{key}.html").read_text(encoding="utf-8")
        assert re.search(r'href="#mk\d+"|<svg class="(chart|poster)"', srcc), key
        assert "\u2014" not in srcc and "\u2013" not in srcc and "<img" not in srcc, key
    css = (SITE / "league.css").read_text(encoding="utf-8")
    assert not re.search(r"gradient|box-shadow|drop-shadow|blur\(", css)
    # the marks: twelve, all different, drawn only in currentColor and the paper's tokens
    assert len(MARKS) == N and len(set(MARKS.values())) == N
    for m_ in MARKS.values():
        assert "#" not in m_ and not re.search(r"rgb|hsl", m_)
    home = (SITE / "sample/index.html").read_text(encoding="utf-8")
    assert all(f'href="#mk{t}"' in home for t in range(N))
    # the poster runs only with the championship feature, never on the round-one page
    assert 'class="poster"' in (SITE / "index.html").read_text(encoding="utf-8")
    assert 'class="poster"' not in (SITE / R1_PATH).read_text(encoding="utf-8")


def fills_slots(players):
    """The lineup rule a second way, for the bench-note check: some one running back, receiver or
    tight end takes FLEX, and the other eight fill QB, RB, RB, WR, WR, TE, K and DEF exactly."""
    fixed = sorted(x for x in LINEUP if x != "FLEX")
    for i, f in enumerate(players):
        if f["pos"] in FLEX_OK and sorted(x["pos"] for j, x in enumerate(players) if j != i) == fixed:
            return True
    return False


NAME_ = r"[A-Z][\w']+ [A-Z][\w']+"
SINGLE_RE = re.compile(rf"({NAME_}) \((\d+)\) in for ({NAME_}) \((\d+)\) (?:wins it for (\w+) by (\w+)|ties it for (\w+))\.")
GROUP_RE = re.compile(rf"(\w+) of (\w+)'s bench players outscored ({NAME_})'s (\d+), and any one of them would have "
                      rf"(won it|tied it|won or tied it): ((?:{NAME_} \(\d+\)(?:, and |, | and )?)+)\.")
BENCH_LEAD_NONE = "None of the benchwarmers above would have changed a result."


def bench_note_checks(text_of=text_of):
    """Each claim in Marlowe's bench note, read back off the page and recomputed from season.json:
    which bench players could have changed a result, which team each plays for, the starter each
    replaces, both scores, the margin after the swap, how many in each group, and whether the
    carded benchwarmers are mentioned only when no line names them. text_of can be swapped for a
    planted copy of the page, to show the check catches a wrong claim."""
    data = json.loads((HERE / "season.json").read_text(encoding="utf-8"))
    owner = {t["id"]: t["owner"] for t in data["teams"]}
    num = {v: k for k, v in WORDS.items()}
    weeks = ((("sample/recap/index.html", [g for g in data["games"] if g["week"] == PLAYED_WEEKS], "this week")),
             (R1_PATH, [g for g in data["simulated_playoffs"]["games"] if g["week"] == 14], "this round"))
    for path, games, unit in weeks:
        t_ = text_of(path).replace("‑", "-")
        part = t_[t_.index("Benchwarmers of the"):t_.index("Team performance", t_.index("Benchwarmers of the"))]
        note = " ".join(part[part.index("Marlowe:") + len("Marlowe:"):].split())
        # the recompute: every losing side, every bench player, every starter he could replace
        want, top = {}, {}
        for g in games:
            for t, o in ((g["a"], g["b"]), (g["b"], g["a"])):
                box, obox = g["box"][str(t)], g["box"][str(o)]
                score = sum(x["pts"] for x in box if x["slot"])
                opp = sum(x["pts"] for x in obox if x["slot"])
                st = [x for x in box if x["slot"]]
                for b in (x for x in box if not x["slot"]):
                    top.setdefault(b["pos"], []).append((b["pts"], b["name"]))
                    if score >= opp:
                        continue
                    best = None
                    for s in st:
                        if fills_slots([x for x in st if x is not s] + [b]):
                            new = score - s["pts"] + b["pts"]
                            if best is None or new > best[0]:
                                best = (new, s)
                    if best and best[0] >= opp:
                        want[b["name"]] = {"pts": b["pts"], "new": best[0], "opp": opp, "score": score,
                                           "owner": owner[t], "box": box}
        carded = {n for pts in top.values() for p, n in pts if p == max(q for q, _ in pts)}
        if not want:
            assert note == f"No bench player would have changed a result {unit}.", (path, note)
            continue

        def swap_ok(bn, bp, sn, sp, own):
            """bn really is own's bench player at bp, sn a starter at sp he can legally replace, and the
            swap is the best one he has. Returns the new score and the opponent's."""
            assert bn in want, (path, "no such swap", bn)
            w = want[bn]
            assert int(bp) == w["pts"], (path, bn, "bench score", bp, w["pts"])
            assert own == w["owner"], (path, bn, "team", own, w["owner"])
            sx = next((x for x in w["box"] if x["name"] == sn), None)
            assert sx and sx["slot"] and sx["pts"] == int(sp), (path, sn, "starter or his score")
            st = [x for x in w["box"] if x["slot"]]
            bx = next(x for x in w["box"] if x["name"] == bn)
            assert fills_slots([x for x in st if x is not sx] + [bx]), (path, bn, sn, "not a legal swap")
            after = w["score"] - sx["pts"] + bx["pts"]
            assert after == w["new"], (path, bn, "not the best swap")
            return after, w["opp"]

        rest, named = note, []
        for m in GROUP_RE.finditer(note):
            cnt, own, sn, sp, res, lst = m.groups()
            items = re.findall(rf"({NAME_}) \((\d+)\)", lst)
            assert num[cnt.lower()] == len(items) >= 2, (path, "group count", cnt, items)
            results = set()
            for bn, bp in items:
                after, opp = swap_ok(bn, bp, sn, sp, own)
                assert int(bp) > int(sp), (path, bn, "did not outscore", sn)
                assert after >= opp, (path, bn, "would not have changed the result")
                results.add("won" if after > opp else "tied")
                named.append(bn)
            assert res == {frozenset({"won"}): "won it", frozenset({"tied"}): "tied it"}.get(
                frozenset(results), "won or tied it"), (path, "group result", res, results)
            # the group is every bench player of that team whose best swap is for that starter
            same = [n for n, w in want.items() if w["owner"] == own
                    and next(x for x in w["box"] if x["name"] == sn)["pts"] == int(sp)
                    and w["new"] - w["score"] == w["pts"] - int(sp)]
            assert sorted(same) == sorted(bn for bn, _ in items), (path, "group members", same, items)
            rest = rest.replace(m.group(0), "", 1)
        for m in SINGLE_RE.finditer(note):
            bn, bp, sn, sp, own_w, by, own_t = m.groups()
            own = own_w or own_t
            after, opp = swap_ok(bn, bp, sn, sp, own)
            if by:
                assert after > opp and num[by] == after - opp, (path, bn, "margin", by, after - opp)
            else:
                assert after == opp, (path, bn, "not a tie")
            named.append(bn)
            rest = rest.replace(m.group(0), "", 1)
        # every bench player who would have changed a result is named, once, and nothing else is claimed
        assert sorted(named) == sorted(want), (path, "names", sorted(named), sorted(want))
        rest = " ".join(rest.split())
        if not carded or carded & set(named):
            assert rest == "", (path, "left over", rest)
        else:
            assert rest == BENCH_LEAD_NONE and note.startswith(BENCH_LEAD_NONE), (path, "lead", rest)
        assert "smaller" not in note
    return True


# ---------------------------------------------------------------- main
def main():
    render_art()
    d = build(SEED)
    a = analyse(d)
    checks(d, a)
    self_test(d, a)
    sim = simulate_playoffs(d)
    info = render(d, a, sim)
    render_cards()
    layout_checks()
    page_checks(info, d)
    round_one_checks(d, a, sim, info)
    tiebreak_checks(d, a, sim, info)
    art_checks(d, sim, info)
    hf = history_facts(d)
    data = {
        "note": "Made up. Every name, team, player and number in this file is invented for the League Desk sample.",
        "seed": SEED, "league": LEAGUE, "season": SEASON, "editor": EDITOR,
        "tiebreak": TIEBREAK,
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
        "lineup": {"starters": LINEUP, "flex": sorted(FLEX_OK),
                   "note": "Each game's box lists every rostered player with pos, slot (None on the bench), pts and proj. "
                           "A team's score is the sum of its starters. The DEF spot is drawn as the old third receiver "
                           "spot was, so no score changed when it was named."},
        "week12_cards": cards_json(info["awards12"]),
        "round1_cards": cards_json(info["round1"]["awards"]),
        "all_time_regular_season": {TEAMS[t][1]: v for t, v in hf["alltime"].items()},
        "simulated_playoffs": {
            "note": "Simulated, for the sample first-round recap (Week 13 and Week 14) and the offer page's championship feature (Weeks 15 and 16). The other sample pages stop after Week 12.",
            "week13": sim["week13"], "seeds": [TEAMS[t][1] for t in sim["seeds"]], "games": sim["games"],
            "champion": TEAMS[sim["champion"]][1], "runner_up": TEAMS[sim["runner_up"]][1],
            "feature": sim["feature"]},
    }
    (HERE / "season.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    bench_note_checks()
    print("bench note: every claim matches a recompute from season.json")
    print("seed", SEED, "featured", [TEAMS[t][0] for t in info["featured"]],
          "comeback", info["comeback"]["deficit"], "scenarios_ok", info["scenarios_ok"])
    print("top 6:", [f"{on(r['team'])} {r['w']}-{r['l']}" for r in a["table"][:6]])
    for x in info["tiebreak_lines"]:
        print("TB:", x)
    print("shapes:", info["shapes"])
    print("champion (sim):", on(sim["champion"]), "over", on(sim["runner_up"]))


if __name__ == "__main__":
    main()
