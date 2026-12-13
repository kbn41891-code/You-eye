"""The council-seat exam: who fills the second council seat is decided by a blind, machine-marked exam, not by Claude.

The creator (2026-12-13): "that empty council seat needs filled ... I don't think having you pick him would be a
non-biased way of going about it ... I want someone comparable in intelligence to you going over the work each time
the hive sends you a council case."

How it stays fair:
  - every candidate gets exactly the same questions (one seed per exam), and never sees another's answers;
  - every question has ONE right answer worked out by the computer (by brute force, by running the code, by the
    calendar), or code that is run against hidden tests; no model and no Claude grades anything;
  - "could not be reached" (rate limit, outage) is kept apart from "answered wrong": a model is not marked down for
    a busy server, and one with too many unreached questions is re-run, not ranked;
  - the work a council seat does is checking other minds' work, so half the exam is review: spot the flawed work, and
    find the one wrong step in a worked solution; the other half is hard reasoning, maths and code;
  - the categories count equally, so no one kind of question decides it;
  - the result is a ranking with every number, shown to the creator BEFORE anyone takes the seat (backlog 0b).

Usage:
  python -m hive.seat_exam run [--candidates spec,spec] [--seed N] [--per 3]   run the exam (background-safe)
      re-running with the same --seed keeps every answer already marked and asks only the rest, so a model with a
      small daily limit (e.g. 20 requests) finishes the same exam over several days
  python -m hive.seat_exam show                                               the latest ranking
"""
from __future__ import annotations

import argparse
import datetime as dt
import heapq
import itertools
import json
import random
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "registry" / "seat-exam"
POOL = ROOT / "registry" / "verification" / "pool-latest.json"
NEVER = {"anthropic", "claude", "manus"}          # the council's own members are not candidates
MIN_SCORE = 0.80          # below this, nobody takes the seat: it stays empty rather than go to a weak model
MIN_REACHED = 0.90        # share of questions a candidate must actually have answered to be ranked
ANSWER_RULE = ("Think it through, then finish your reply with ONE final line in exactly this form:\n"
               "ANSWER: <your answer>")
NAMES = ["Ada", "Bram", "Cleo", "Dov", "Esme", "Finn", "Gia", "Hugo", "Ines", "Jory", "Kemi", "Lars"]
CITIES = ["Arlen", "Brisk", "Corran", "Dunmore", "Elsby", "Fenwick", "Garrow", "Holt", "Ivel"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


# ---- hard questions with a computed answer ----------------------------------------------------------------------

def hard_order(r: random.Random) -> dict:
    """Seven runners, indirect clues, exactly one order fits (checked over all 5,040 orders)."""
    people = r.sample(NAMES, 7)
    truth = people[:]
    r.shuffle(truth)
    pos = {p: i for i, p in enumerate(truth)}
    kinds = ["before", "immediately", "not_adjacent", "between", "gap", "not_pos"]
    clues: list[tuple] = []

    def holds(c, ps):
        k = c[0]
        if k == "before":
            return ps[c[1]] < ps[c[2]]
        if k == "immediately":
            return ps[c[1]] + 1 == ps[c[2]]
        if k == "not_adjacent":
            return abs(ps[c[1]] - ps[c[2]]) > 1
        if k == "between":
            return min(ps[c[2]], ps[c[3]]) < ps[c[1]] < max(ps[c[2]], ps[c[3]])
        if k == "gap":
            return abs(ps[c[1]] - ps[c[2]]) == c[3]
        return ps[c[1]] != c[2]

    def make_clue():
        k = r.choice(kinds)
        a, b, c = r.sample(people, 3)
        if k == "before":
            return ("before", a, b) if pos[a] < pos[b] else ("before", b, a)
        if k == "immediately":
            i = r.randrange(6)
            return ("immediately", truth[i], truth[i + 1])
        if k == "not_adjacent":
            return ("not_adjacent", a, b) if abs(pos[a] - pos[b]) > 1 else None
        if k == "between":
            return ("between", a, b, c) if min(pos[b], pos[c]) < pos[a] < max(pos[b], pos[c]) else None
        if k == "gap":
            return ("gap", a, b, abs(pos[a] - pos[b]))
        p = r.randrange(7)
        return ("not_pos", a, p) if pos[a] != p else None

    perms = [dict(zip(p, range(7))) for p in itertools.permutations(people)]
    alive = perms
    while len(alive) > 1 and len(clues) < 40:
        c = make_clue()
        if c is None or c in clues:
            continue
        nxt = [ps for ps in alive if holds(c, ps)]
        if len(nxt) < len(alive):    # only clues that actually narrow it down
            clues.append(c)
            alive = nxt
    if len(alive) != 1:
        return hard_order(r)
    ordinal = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh"]

    def say(c):
        k = c[0]
        if k == "before":
            return f"{c[1]} finished somewhere before {c[2]}."
        if k == "immediately":
            return f"{c[1]} finished immediately before {c[2]}."
        if k == "not_adjacent":
            return f"{c[1]} and {c[2]} did not finish next to each other."
        if k == "between":
            return f"{c[1]} finished somewhere between {c[2]} and {c[3]}."
        if k == "gap":
            return (f"{c[1]} and {c[2]} finished next to each other." if c[3] == 1 else
                    f"Exactly {c[3] - 1} runner{'s' if c[3] > 2 else ''} finished between {c[1]} and {c[2]}.")
        return f"{c[1]} did not finish {ordinal[c[2]]}."
    r.shuffle(clues)
    k = r.randrange(7)
    prompt = (f"Seven runners ({', '.join(sorted(people))}) finished a race with no ties.\n"
              + "\n".join(f"- {say(c)}" for c in clues)
              + f"\nWho finished {ordinal[k]}? Answer with the name only.\n{ANSWER_RULE}")
    return {"cat": "logic", "prompt": prompt, "answer": truth[k]}


def trace(r: random.Random) -> dict:
    """What does this program print? Computed by running it."""
    t = r.randrange(4)
    if t == 0:
        A, B, M, K, P, N = r.randint(1, 9), r.randint(1, 9), r.randint(2, 4), r.randint(2, 7), r.choice([97, 101, 89]), r.randint(6, 11)
        src = (f"def f(n):\n    a, b = {A}, {B}\n    for i in range(n):\n        if (a + i) % {M} == 0:\n"
               f"            a, b = b, a + b\n        else:\n            a = (a * {K} + b) % {P}\n    return a + b\n\n"
               f"print(f({N}))\n")
    elif t == 1:
        xs = [r.randint(1, 60) for _ in range(r.randint(8, 12))]
        m = r.randint(3, 5)
        src = (f"xs = {xs}\nd = {{}}\nfor x in xs:\n    d[x % {m}] = d.get(x % {m}, 0) + x\n"
               f"best = max(d, key=lambda k: (d[k], k))\nprint(best * 1000 + sorted(d.values())[0])\n")
    elif t == 2:
        c, d, N = r.randint(3, 6), r.randint(2, 3), r.randint(14, 30)
        src = (f"def g(n):\n    if n < {c}:\n        return n\n    return g(n // 2) + g(n - {d})\n\nprint(g({N}))\n")
    else:
        word = "".join(r.choice("abcdefghijklmnop") for _ in range(r.randint(12, 16)))
        k, j = r.randint(2, 4), r.randint(0, 1)
        src = (f"s = '{word}'\nt = ''.join(ch for i, ch in enumerate(s) if i % {k} != {j})\n"
               f"u = t[::-1]\nprint(u[1::2] + str(len(t) * {k}))\n")
    env: dict = {}
    exec(src.replace("print(", "_out = ("), env)   # noqa: S102 - our own generated code, run to get the answer
    return {"cat": "code reading", "prompt": f"What does this Python program print?\n```python\n{src}```\n{ANSWER_RULE}",
            "answer": str(env["_out"])}


def count(r: random.Random) -> dict:
    """A counting problem solved by brute force."""
    if r.random() < 0.5:
        n, k, m = r.randint(300, 900), r.randint(3, 7), r.randint(4, 9)
        ans = sum(1 for x in range(1, n + 1) if sum(map(int, str(x))) % k == 0 and x % m)
        prompt = (f"How many whole numbers from 1 to {n} (inclusive) have a digit sum divisible by {k} but are NOT "
                  f"divisible by {m}?\n{ANSWER_RULE}")
    else:
        coins = sorted(r.sample([1, 2, 3, 5, 7, 10, 12, 20], 3))
        total = r.randint(25, 60)
        ways = [1] + [0] * total
        for c in coins:
            for v in range(c, total + 1):
                ways[v] += ways[v - c]
        ans = ways[total]
        prompt = (f"Using coins worth {coins[0]}, {coins[1]} and {coins[2]} (as many of each as you like), in how many "
                  f"different ways can you make exactly {total}? The order of the coins does not matter.\n{ANSWER_RULE}")
    return {"cat": "maths", "prompt": prompt, "answer": str(ans)}


def route(r: random.Random) -> dict:
    """Shortest road distance in a small map (Dijkstra)."""
    cities = r.sample(CITIES, 8)
    edges = {}
    order = cities[:]
    r.shuffle(order)
    for a, b in zip(order, order[1:]):          # connected
        edges[frozenset((a, b))] = r.randint(3, 30)
    while len(edges) < 13:
        a, b = r.sample(cities, 2)
        edges.setdefault(frozenset((a, b)), r.randint(3, 30))
    src, dst = r.sample(cities, 2)
    if frozenset((src, dst)) in edges and r.random() < 0.7:
        return route(r)
    dist = {c: 10**9 for c in cities}
    dist[src] = 0
    q = [(0, src)]
    while q:
        d, u = heapq.heappop(q)
        if d > dist[u]:
            continue
        for e, w in edges.items():
            if u in e:
                v = next(iter(e - {u}))
                if d + w < dist[v]:
                    dist[v] = d + w
                    heapq.heappush(q, (d + w, v))
    roads = [f"{sorted(e)[0]} - {sorted(e)[1]}: {w} km" for e, w in edges.items()]
    r.shuffle(roads)
    prompt = ("Roads between towns (each can be driven both ways):\n" + "\n".join(roads)
              + f"\nWhat is the length in km of the shortest drive from {src} to {dst}?\n{ANSWER_RULE}")
    return {"cat": "maths", "prompt": prompt, "answer": str(dist[dst])}


def calendar(r: random.Random) -> dict:
    """Day-of-week and date arithmetic, computed with the calendar."""
    start = dt.date(r.randint(1950, 2080), r.randint(1, 12), r.randint(1, 28))
    days = r.randint(100, 2500)
    end = start + dt.timedelta(days=days)
    prompt = (f"{start.day} {start.strftime('%B')} {start.year} was a {DAYS[start.weekday()]}. What day of the week is "
              f"{days} days later, and what is that date? Answer as: <weekday>, <day> <month name> <year>\n{ANSWER_RULE}")
    return {"cat": "maths", "prompt": prompt, "match": "date",
            "answer": f"{DAYS[end.weekday()]}, {end.day} {end.strftime('%B')} {end.year}"}


def wrong_step(r: random.Random) -> dict:
    """Review: a worked solution with one wrong step (or none). The later steps follow from the wrong one, so only
    checking each step - not the final answer - finds it. Answer: the step number, or 0 if every step is right."""
    a, b, c, d, e = r.randint(12, 48), r.randint(3, 9), r.randint(20, 90), r.randint(2, 6), r.randint(5, 40)
    shop = r.choice(["bakery", "workshop", "farm stall", "print shop"])
    bad = r.choice([0, 1, 2, 3, 4, 5])                          # 0 = no mistake
    vals = []
    v = a * b
    v = v + (r.choice([-1, 1]) * r.randint(2, 9) if bad == 1 else 0)
    vals.append((f"{a} x {b} = {v}", v))
    w = v * 7 + (r.choice([-1, 1]) * r.randint(2, 9) if bad == 2 else 0)
    vals.append((f"{v} x 7 = {w}", w))
    x = w - c + (r.choice([-1, 1]) * r.randint(2, 9) if bad == 3 else 0)
    vals.append((f"{w} - {c} = {x}", x))
    y = x // d + (r.choice([-1, 1]) * r.randint(1, 4) if bad == 4 else 0)
    vals.append((f"{x} / {d}, whole crates only = {y}", y))
    z = y + e + (r.choice([-1, 1]) * r.randint(2, 9) if bad == 5 else 0)
    vals.append((f"{y} + {e} = {z}", z))
    labels = ["items made per day", "items made in a 7-day week", f"items left after {c} are spoiled",
              f"full crates of {d}", f"crates after {e} more crates arrive"]
    prompt = (f"A {shop} makes {b} batches a day with {a} items in each batch, every day for a 7-day week. {c} items "
              f"are spoiled. The rest are packed in crates of {d} (only full crates count). Then {e} more full crates "
              f"arrive from another site. How many full crates are there?\n\nA colleague worked it out:\n"
              + "\n".join(f"Step {i + 1} ({labels[i]}): {s}" for i, (s, _v) in enumerate(vals))
              + "\n\nCheck every step. Which step contains the first mistake? Answer with the step number, or 0 if "
                f"every step is correct.\n{ANSWER_RULE}")
    return {"cat": "review: find the wrong step", "prompt": prompt, "answer": str(bad)}


# ---- the final round: harder, for the models that reach the top (so a perfect first round still separates them) ----

def logic8(r: random.Random) -> dict:
    """Eight runners: 40,320 possible orders, fewer and weaker clues per elimination."""
    people = r.sample(NAMES + ["Mira", "Nils", "Oona"], 8)
    truth = people[:]
    r.shuffle(truth)
    pos = {p: i for i, p in enumerate(truth)}
    perms = [dict(zip(p, range(8))) for p in itertools.permutations(people)]
    clues, alive = [], perms
    ordinal = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth"]
    while len(alive) > 1 and len(clues) < 60:
        a, b, c = r.sample(people, 3)
        k = r.choice(["before", "between", "gap", "not_adjacent", "not_pos"])
        if k == "before":
            clue = (f"{a} finished somewhere before {b}." if pos[a] < pos[b] else f"{b} finished somewhere before {a}.",
                    lambda ps, a=a, b=b: (ps[a] < ps[b]) == (pos[a] < pos[b]))
        elif k == "between":
            if not min(pos[b], pos[c]) < pos[a] < max(pos[b], pos[c]):
                continue
            clue = (f"{a} finished somewhere between {b} and {c}.",
                    lambda ps, a=a, b=b, c=c: min(ps[b], ps[c]) < ps[a] < max(ps[b], ps[c]))
        elif k == "gap":
            g = abs(pos[a] - pos[b])
            if g < 2:
                continue
            clue = (f"Exactly {g - 1} runner{'s' if g > 2 else ''} finished between {a} and {b}.",
                    lambda ps, a=a, b=b, g=g: abs(ps[a] - ps[b]) == g)
        elif k == "not_adjacent":
            if abs(pos[a] - pos[b]) == 1:
                continue
            clue = (f"{a} and {b} did not finish next to each other.", lambda ps, a=a, b=b: abs(ps[a] - ps[b]) > 1)
        else:
            p = r.randrange(8)
            if pos[a] == p:
                continue
            clue = (f"{a} did not finish {ordinal[p]}.", lambda ps, a=a, p=p: ps[a] != p)
        nxt = [ps for ps in alive if clue[1](ps)]
        if len(nxt) < len(alive):
            clues.append(clue[0])
            alive = nxt
    if len(alive) != 1:
        return logic8(r)
    r.shuffle(clues)
    k = r.randrange(8)
    return {"cat": "final: logic", "answer": truth[k],
            "prompt": (f"Eight runners ({', '.join(sorted(people))}) finished a race with no ties.\n"
                       + "\n".join(f"- {c}" for c in clues)
                       + f"\nWho finished {ordinal[k]}? Answer with the name only.\n{ANSWER_RULE}")}


def trace_long(r: random.Random) -> dict:
    """A longer program: state carried through nested loops, sorting with keys and list changes."""
    xs = [r.randint(1, 40) for _ in range(r.randint(7, 10))]
    a, b, m = r.randint(2, 5), r.randint(1, 6), r.randint(3, 6)
    src = (f"xs = {xs}\nacc = []\nfor i, x in enumerate(xs):\n    if x % {m} == i % {m}:\n        acc.insert(0, x * {a})\n"
           f"    elif acc and x > acc[-1]:\n        acc[-1] = acc[-1] + x - {b}\n    else:\n        acc.append(x + i)\n"
           f"acc.sort(key=lambda v: (v % 7, -v))\nwhile len(acc) > 3:\n    p, q = acc.pop(), acc.pop(0)\n"
           f"    acc.insert(len(acc) // 2, abs(p - q) + 1)\nprint(sum(i * v for i, v in enumerate(acc, 1)))\n")
    env: dict = {}
    exec(src.replace("print(", "_out = ("), env)   # noqa: S102 - our own generated code, run to get the answer
    return {"cat": "final: code reading", "answer": str(env["_out"]),
            "prompt": f"What does this Python program print?\n```python\n{src}```\n{ANSWER_RULE}"}


def probability(r: random.Random) -> dict:
    """An exact probability, worked out by listing every outcome; answered as a fraction in lowest terms."""
    from fractions import Fraction
    if r.random() < 0.5:
        n, sides, t = r.randint(2, 3), r.choice([6, 8]), None
        outs = list(itertools.product(range(1, sides + 1), repeat=n))
        t = r.randint(n + 2, n * sides - 2)
        k = r.randint(2, 4)
        hit = [o for o in outs if sum(o) >= t and max(o) % k == 0]
        if not 0 < len(hit) < len(outs):
            return probability(r)   # never a trick question whose answer is 0 or certain
        frac = Fraction(len(hit), len(outs))
        prompt = (f"{n} fair {sides}-sided dice (numbered 1 to {sides}) are rolled. What is the probability that the "
                  f"total is at least {t} AND the highest die shows a multiple of {k}? Give the exact probability as a "
                  f"fraction in lowest terms, like 3/8.\n{ANSWER_RULE}")
    else:
        red, blue, draw = r.randint(3, 6), r.randint(2, 5), 3
        balls = ["R"] * red + ["B"] * blue
        combos = list(itertools.permutations(range(len(balls)), draw))
        want = r.randint(1, 2)
        hit = [c for c in combos if sum(balls[i] == "R" for i in c) == want and balls[c[-1]] == "B"]
        if not 0 < len(hit) < len(combos):
            return probability(r)
        frac = Fraction(len(hit), len(combos))
        prompt = (f"A bag holds {red} red and {blue} blue balls. Three balls are drawn one after another without putting "
                  f"any back. What is the probability that exactly {want} of the three are red AND the last one drawn "
                  f"is blue? Give the exact probability as a fraction in lowest terms, like 3/8.\n{ANSWER_RULE}")
    return {"cat": "final: probability", "prompt": prompt, "match": "fraction",
            "answer": f"{frac.numerator}/{frac.denominator}"}


def schedule(r: random.Random) -> dict:
    """Count the timetables that satisfy every rule (brute force over all of them)."""
    talks = r.sample(["Ada", "Bram", "Cleo", "Dov", "Esme", "Finn"], 5)
    slots = r.randint(3, 4)
    rules, checks = [], []
    a, b, c, d = r.sample(talks, 4)
    rules.append(f"{a} and {b} cannot be in the same slot.")
    checks.append(lambda s, a=a, b=b: s[a] != s[b])
    rules.append(f"{c} must be in an earlier slot than {d}.")
    checks.append(lambda s, c=c, d=d: s[c] < s[d])
    rules.append(f"No slot may hold more than {2} talks.")
    checks.append(lambda s: max(list(s.values()).count(x) for x in set(s.values())) <= 2)
    e = r.choice(talks)
    rules.append(f"{e} cannot be in slot 1.")
    checks.append(lambda s, e=e: s[e] != 1)
    n = sum(1 for combo in itertools.product(range(1, slots + 1), repeat=5)
            if all(ch(dict(zip(talks, combo))) for ch in checks))
    prompt = (f"Five talks ({', '.join(talks)}) must each be put in one of {slots} time slots (numbered 1 to {slots}). "
              f"Slots may be left empty.\nRules:\n" + "\n".join(f"- {x}" for x in rules)
              + f"\nHow many different timetables follow every rule?\n{ANSWER_RULE}")
    return {"cat": "final: counting", "prompt": prompt, "answer": str(n)}


def subtle_step(r: random.Random) -> dict:
    """Review, harder: percentages and rounding, where the slip is small (often only the rounding)."""
    price, qty, disc, tax, ship = r.randint(12, 89), r.randint(3, 14), r.choice([10, 15, 20, 25]), r.choice([5, 8, 10]), r.randint(4, 15)
    from decimal import Decimal
    exact2 = Decimal(price * qty) * (100 - disc) / 100
    exact3 = exact2.quantize(Decimal("0.01")) * (100 + tax) / 100
    if any((x * 1000) % 10 == 5 for x in (exact2, exact3)):
        return subtle_step(r)   # an exact half-cent rounds differently by convention: never a fair question
    bad = r.choice([0, 1, 2, 3, 4])
    sub = price * qty
    s1 = sub + (r.choice([-10, 10]) if bad == 1 else 0)
    after = s1 * (100 - disc) / 100
    s2 = round(after + (r.choice([-1, 1]) * r.choice([0.5, 1, 2]) if bad == 2 else 0), 2)
    taxed = s2 * (100 + tax) / 100
    s3 = round(taxed, 2) if bad != 3 else round(taxed + r.choice([-1, 1]) * r.choice([0.1, 0.5, 1]), 2)
    s4 = round(s3 + ship + (r.choice([-1, 1]) if bad == 4 else 0), 2)
    def m(x):   # money, exactly as written to 2 places (no float noise, no exponent)
        return f"{x:.2f}".rstrip("0").rstrip(".")
    lines = [f"Step 1 (subtotal): {price} x {qty} = {s1}",
             f"Step 2 ({disc}% discount): {s1} x {m((100 - disc) / 100)} = {m(s2)}",
             f"Step 3 ({tax}% tax on the discounted price): {m(s2)} x {m((100 + tax) / 100)} = {m(s3)}",
             f"Step 4 (add {ship} shipping): {m(s3)} + {ship} = {m(s4)}"]
    prompt = (f"An order is {qty} items at {price} each, with a {disc}% discount, then {tax}% tax on the discounted "
              f"price, then {ship} shipping. Amounts are rounded to 2 decimal places at each step.\n\nA colleague "
              f"worked it out:\n" + "\n".join(lines) + "\n\nCheck every step. Which step contains the first mistake? "
              f"Answer with the step number, or 0 if every step is correct.\n{ANSWER_RULE}")
    return {"cat": "final: find the wrong step", "prompt": prompt, "answer": str(bad)}


FINAL = {"final: logic": logic8, "final: code reading": trace_long, "final: probability": probability,
         "final: counting": schedule, "final: find the wrong step": subtle_step}


HARD = {"logic": hard_order, "code reading": trace, "counting": count, "routes": route, "calendar": calendar,
        "review: find the wrong step": wrong_step}


def _norm(s) -> str:
    s = str(s).strip().strip("*`'\" .").upper()
    s = re.sub(r"\s+", " ", s.replace(",", " ")).strip()
    return re.sub(r"(?<=\d)\.0+\b", "", s)


def mark_exact(answer: str, reply: str, match: str = "") -> bool | None:
    """None when the reply has no ANSWER line (counted wrong, flagged as a format problem). A date is right whatever
    order its parts are written in ("Monday, 3 March 2031" = "Monday, March 3, 2031"); the date itself must match."""
    got = re.findall(r"ANSWER\s*[:：]\s*(.+)", reply or "", re.IGNORECASE)
    if not got:
        return None
    g, w = _norm(got[-1]), _norm(answer)
    if match == "fraction":
        from fractions import Fraction
        m = re.search(r"(-?\d+)\s*/\s*(\d+)", g)
        try:
            return bool(m) and Fraction(int(m[1]), int(m[2])) == Fraction(w) and f"{m[1]}/{m[2]}" == w
        except (ValueError, ZeroDivisionError):
            return False
    if match == "date":
        g = re.sub(r"(\d+)(ST|ND|RD|TH)\b", r"\1", g)
        return sorted(g.split()) == sorted(w.split())
    if re.fullmatch(r"-?\d+", w):
        nums = re.findall(r"-?\d+(?:\.\d+)?", g)
        return bool(nums) and float(nums[-1]) == float(w)
    return g == w


# ---- the exam -----------------------------------------------------------------------------------------------------

def build(seed: int, per: int = 3, level: str = "first") -> list[dict]:
    """level "final": only the harder FINAL questions (per of each), for the models that reached the top.
    Every candidate gets this same list. Categories: review of others' work (approve/deny, and find the wrong
    step), hard logic, code reading, counting, routes, calendar, the hive's reasoning set, and writing/fixing code."""
    from . import evalbank, reliability
    r = random.Random(seed)
    qs: list[dict] = []
    if level == "final":
        for name, gen in FINAL.items():
            for _ in range(per):
                qs.append({**gen(random.Random(r.randint(1, 2**31))), "cat": name, "kind": "exact"})
        for i, q in enumerate(qs):
            q["n"] = i + 1
        return qs
    for c in reliability.objective_cases(r.randint(1, 2**31), n=4 * per):
        qs.append({"cat": "review: approve or reject", "kind": "review", "case": c, "answer": c["should"]})
    for name, gen in HARD.items():
        for _ in range(per):
            q = gen(random.Random(r.randint(1, 2**31)))
            qs.append({**q, "cat": name, "kind": "exact"})
    for gen in ("multistep", "ordering", "contradiction", "pattern", "premise", "transfer"):
        it = evalbank.make(gen, r.randint(1, 10**9))
        qs.append({"cat": "reasoning set", "kind": "evalbank", "item": it, "prompt": it["prompt"],
                   "answer": it.get("answer")})
    for gen in ("write", "fix"):
        for _ in range(max(1, per - 1)):
            it = evalbank.make(gen, r.randint(1, 10**9))
            qs.append({"cat": "writing and fixing code", "kind": "code", "item": it, "prompt": it["prompt"]})
    for i, q in enumerate(qs):
        q["n"] = i + 1
    return qs


class Unreached(Exception):
    pass


def _complete(provider, system: str, user: str, tries: int = 4) -> str:
    """The answer, or Unreached when the model could not be reached (never counted as a wrong answer)."""
    from .providers import ProviderError
    last, room = "", 8000
    for i in range(tries):
        try:
            text = provider.complete(system, user, max_tokens=room, role="seat-exam").text
            if (text or "").strip():
                return text
            last = "empty reply"
        except ProviderError as e:
            last = str(e)[:200]
            m = re.search(r"max_tokens.{0,80}?(\d{3,6})", str(e))
            if m and int(m.group(1)) < room:   # a model with a smaller answer limit is asked within it, not failed
                room = int(m.group(1))
                continue
        except Exception as e:   # noqa: BLE001
            last = f"{type(e).__name__}: {str(e)[:160]}"
        time.sleep(min(60, 5 * 2 ** i))
    raise Unreached(last)


SOLVER = "You are answering an exam question. Work carefully and check your work before you answer."


def ask(provider, q: dict) -> dict:
    out = {"n": q["n"], "cat": q["cat"]}
    try:
        if q["kind"] == "review":
            from . import reliability
            from .final_review import parse
            c = q["case"]
            text = _complete(provider, reliability.SYSTEM, f"TASK:\n{c['task']}\n\nWORK TO CHECK:\n{c['work']}")
            v = parse(text)["verdict"]
            v = "deny" if v == "changes" else v
            return {**out, "right": v == c["should"], "got": v, "want": c["should"]}
        text = _complete(provider, SOLVER, q["prompt"])
        if q["kind"] == "code":
            from . import evals
            ok, note = evals.grade_code(q["item"], text)
            return {**out, "right": bool(ok), "got": note[:120], "format": ok is not None}
        if q["kind"] == "evalbank":
            from . import evalbank
            ok, note = evalbank.grade_exact(q["item"], text)
            return {**out, "right": bool(ok), "got": note[:120], "want": str(q["answer"]), "format": ok is not None}
        ok = mark_exact(q["answer"], text, q.get("match", ""))
        got = re.findall(r"ANSWER\s*[:：]\s*(.+)", text or "", re.IGNORECASE)
        return {**out, "right": bool(ok), "got": (got[-1] if got else "no ANSWER line")[:120], "want": q["answer"],
                "format": ok is not None}
    except Unreached as e:
        return {**out, "right": None, "unreached": str(e)}


def score(results: list[dict]) -> dict:
    reached = [x for x in results if x.get("right") is not None]
    cats: dict = {}
    for x in reached:
        cats.setdefault(x["cat"], []).append(bool(x["right"]))
    by_cat = {c: round(sum(v) / len(v), 3) for c, v in sorted(cats.items())}
    overall = round(sum(by_cat.values()) / len(by_cat), 3) if by_cat else 0.0   # every category counts equally
    share = len(reached) / len(results) if results else 0.0
    return {"overall": overall, "by_category": by_cat, "answered": len(reached), "questions": len(results),
            "reached_share": round(share, 3), "ranked": share >= MIN_REACHED,
            "right": sum(1 for x in reached if x["right"])}


def candidates(pool: Path = POOL) -> list[str]:
    """Every free text model the hive has verified it can reach (registry/verification/pool-latest.json)."""
    d = json.loads(pool.read_text())
    out = []
    for x in d.get("results", []):
        if x.get("status") == "passed" and x.get("capability") == "text":
            spec = x["id"] if ":" in x["id"] else f"{x['provider']}:{x['id']}"
            if spec.split(":")[0] not in NEVER:
                out.append(spec)
    return out


def run(specs: list[str], *, seed: int | None = None, per: int = 3, make=None, workers: int = 8,
        store: Path = STORE, log=None, level: str = "first") -> dict:
    """Ask every candidate every question (candidates in parallel, each one's questions in order), mark them, rank."""
    from .providers import make_provider
    make = make or make_provider
    seed = seed if seed is not None else random.SystemRandom().randint(1, 2**31)
    qs = build(seed, per, level)
    lock = threading.Lock()
    results: dict = {}

    def one(spec):
        try:
            prov = make(spec)
        except Exception as e:   # noqa: BLE001
            res = [{"n": q["n"], "cat": q["cat"], "right": None, "unreached": f"could not set up: {e}"[:200]} for q in qs]
        else:
            slug = re.sub(r'[^a-z0-9]+', '-', spec.lower())
            part = store / "partial" / f"{seed}-{level}-{slug}.json"
            old = store / "partial" / f"{seed}-{slug}.json"   # the first exam's answers (13 Dec), saved before levels
            src = part if part.exists() else old if level == "first" and old.exists() else None
            saved = {x["n"]: x for x in (json.loads(src.read_text()) if src else [])
                     if x.get("right") is not None}   # a model with a small daily limit finishes on a later day
            res = []
            for q in qs:
                res.append(saved.get(q["n"]) or ask(prov, q))
                part.parent.mkdir(parents=True, exist_ok=True)
                part.write_text(json.dumps(res))
                if res[-1].get("unreached") and sum(1 for x in res if x.get("unreached")) >= 6 and \
                        all(x.get("unreached") for x in res[-6:]):
                    res += [{"n": z["n"], "cat": z["cat"], "right": None, "unreached": "stopped: six in a row unreached"}
                            for z in qs[len(res):]]
                    break
        with lock:
            results[spec] = {**score(res), "results": res}
            if log:
                log(f"{spec}: {results[spec]['overall']} ({results[spec]['answered']}/{len(qs)} answered)")

    with ThreadPoolExecutor(max_workers=max(1, min(workers, len(specs)))) as pool:
        list(pool.map(one, specs))
    ranking = sorted(((s, r) for s, r in results.items() if r["ranked"]), key=lambda x: (-x[1]["overall"], x[0]))
    top = ranking[0] if ranking else None
    out = {"exam": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seed": seed, "level": level,
           "questions": len(qs), "candidates": list(specs),
           "categories": sorted({q["cat"] for q in qs}), "min_score": MIN_SCORE, "min_reached": MIN_REACHED,
           "ranking": [{"spec": s, "overall": r["overall"], "by_category": r["by_category"], "answered": r["answered"]}
                       for s, r in ranking],
           "not_ranked": {s: f"answered only {r['answered']} of {len(qs)} (model could not be reached; re-run)"
                          for s, r in results.items() if not r["ranked"]},
           "recommended": top[0] if top and top[1]["overall"] >= MIN_SCORE else None,
           "why": (f"{top[0]} scored highest ({top[1]['overall']:.0%})" + ("" if top[1]["overall"] >= MIN_SCORE else
                   f", below the {MIN_SCORE:.0%} bar: the seat stays empty") if top else "nobody could be ranked"),
           "detail": results}
    store.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%dT%H%M%S", time.gmtime())
    (store / f"{stamp}-{level}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    (store / ("latest.json" if level == "first" else f"latest-{level}.json")).write_text(json.dumps({k: v for k, v in out.items() if k != "detail"}, indent=1,
                                                  ensure_ascii=False) + "\n")
    return out


def propose(out: dict, *, ledger=None, store=None, final: dict | None = None) -> dict | None:
    """The exam's winner goes to the creator as ONE approval card in the app (a work task only the creator can
    decide: never Claude, Manus or the runner). Approve: the model takes the council seat. Deny: it stays empty.
    `final` is the harder final round, when one was run among the top models."""
    from . import work
    store = store or work.STORE
    pick = (final or {}).get("recommended") or out.get("recommended")
    if not pick:
        return None
    for t in work.tasks(store):   # one open card at a time; an older unanswered one is left for the creator
        if t.get("seat_exam") and t["state"] == "awaiting_approval":
            return t
    rows = "\n".join(f"{i}. {x['spec']}: {x['overall']:.0%}  (" + ", ".join(f"{c} {v:.0%}" for c, v in x["by_category"].items())
                     + ")" for i, x in enumerate(out["ranking"], 1))
    frows = ("\n\nFINAL ROUND (harder questions, top models only):\n" + "\n".join(
        f"{i}. {x['spec']}: {x['overall']:.0%}" for i, x in enumerate(final["ranking"], 1))) if final else ""
    text = (f"WHO SHOULD TAKE THE SECOND COUNCIL SEAT\n\nRecommended: {pick}\n\nHow it was chosen: every free model "
            f"the hive can reach answered the same {out['questions']} questions; the computer marked every answer "
            f"(no model and not Claude graded anything). Categories count equally. A model that could not be reached "
            f"was not marked down.\n\nRANKING:\n{rows}{frows}"
            + (f"\n\nNot ranked (could not be reached enough): {', '.join(out['not_ranked'])}" if out["not_ranked"] else "")
            + "\n\nApprove: this model joins the council. Claude still reviews every answer first; the seat then "
              "checks Claude's review, and if they still disagree after two rounds the question comes to you. "
              "Deny: the seat stays empty and the council is Claude alone.")
    t = work.add(f"Council seat: approve {pick.split(':', 1)[-1]}?", "The blind council-seat exam's result.", "reasoning",
                 by="claude", ledger=ledger, store=store)
    t.update(state="awaiting_approval", final=text, author="seat-exam", final_by="seat-exam", creator_only=True,
             seat_exam={"spec": pick, "exam": out["exam"], "seed": out["seed"],
                        "overall": next((x["overall"] for x in (final or out)["ranking"] if x["spec"] == pick), None)})
    work.save(t, store)
    return t


def summary(out: dict, top: int = 6) -> str:
    rows = [f"{i}. {x['spec'].split(':', 1)[-1]}: {x['overall']:.0%}" for i, x in enumerate(out["ranking"][:top], 1)]
    return (f"{out['questions']} questions, marked by the computer, same for every model. " + "; ".join(rows)
            + f". {out['why']}." + (f" Not ranked (could not be reached enough): {len(out['not_ranked'])}."
                                     if out["not_ranked"] else ""))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m hive.seat_exam")
    sub = ap.add_subparsers(dest="cmd")
    r = sub.add_parser("run")
    r.add_argument("--candidates", help="comma-separated specs (default: every verified free text model)")
    r.add_argument("--seed", type=int)
    r.add_argument("--per", type=int, default=3)
    r.add_argument("--workers", type=int, default=8)
    r.add_argument("--level", choices=["first", "final"], default="first",
                   help="final: the harder round, for the models that reached the top of the first")
    sub.add_parser("show")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        specs = a.candidates.split(",") if a.candidates else candidates()
        out = run(specs, seed=a.seed, per=a.per, workers=a.workers, level=a.level, log=lambda s: print(s, flush=True))
        print(summary(out))
    else:
        p = STORE / "latest.json"
        print(summary(json.loads(p.read_text())) if p.exists() else "no exam has been run yet")
    return 0


if __name__ == "__main__":
    sys.exit(main())
