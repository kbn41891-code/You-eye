"""Test questions for the hive's training-effectiveness tests (hive/evals.py). Creator's directive 2026-12-11.

Every generator makes a NEW question from a random seed, with an answer computed by this code, so:
  - fresh questions have never been seen by any model (no memorising the test),
  - the right answer is known without asking any model (independent grading for everything but creativity),
  - the same seed always gives the same question, so any result can be re-checked later.

Kinds of item in a run (hive/evals.py):
  fresh    a new question from a new seed (unseen)
  fixed    the permanent private set: the same questions every run, kept off the repository (private storage)
  variant  a fixed question's template with new numbers: the same skill, never seen in this form

Grading: "exact" (the ANSWER line must match), "code" (the reply's function runs against hidden tests in a
separate process), "panel" (blind grading by other models; creativity only).

This file holds templates only. The private set's seeds and answers are not in the repository.
"""
from __future__ import annotations

import itertools
import random
import re

ANSWER_RULE = ("Think it through, then finish your reply with ONE final line in exactly this form:\n"
               "ANSWER: <your answer>")
NAMES = ["Ada", "Bram", "Cleo", "Dov", "Esme", "Finn", "Gia", "Hugo", "Ines", "Jory", "Kemi", "Lars", "Mira", "Nils",
         "Oona", "Pax", "Quin", "Rhea", "Sol", "Tove"]
THINGS = ["crate", "barrel", "chest", "sack", "drum", "trunk", "basket", "bin"]


def item(cat: str, template: str, prompt: str, answer=None, *, grade: str = "exact", tests: list | None = None,
         func: str | None = None, rubric: str | None = None) -> dict:
    return {"cat": cat, "template": template, "prompt": prompt, "answer": answer, "grade": grade, "tests": tests,
            "func": func, "rubric": rubric}


# ---- A. reasoning -------------------------------------------------------------------------------------------------
def multistep(r: random.Random) -> dict:
    boxes, per, sold_pct, extra, people = r.randint(4, 12), r.randint(6, 24), r.choice([25, 50, 75]), r.randint(3, 40), r.randint(2, 7)
    while boxes * per * sold_pct % 100:   # whole lamps only: the sold share must be a whole number
        per += 1
    total = boxes * per
    left = total - total * sold_pct // 100 + extra
    while left % people:
        extra += 1
        left = total - total * sold_pct // 100 + extra
    return item("reasoning", "multistep",
                f"A warehouse receives {boxes} boxes with {per} lamps in each. It sells {sold_pct}% of the lamps, then "
                f"a supplier delivers {extra} more lamps. The remaining lamps are shared equally among {people} shops. "
                f"How many lamps does each shop get?\n{ANSWER_RULE}", left // people)


def ordering(r: random.Random) -> dict:
    n = r.randint(4, 5)
    people = r.sample(NAMES, n)
    order = people[:]
    r.shuffle(order)
    pos = {p: i for i, p in enumerate(order)}
    pool = []
    for a, b in itertools.permutations(people, 2):
        if pos[a] < pos[b]:
            pool.append((f"{a} finished before {b}.", lambda o, a=a, b=b: o.index(a) < o.index(b)))
        if pos[a] == pos[b] - 1:
            pool.append((f"{a} finished immediately before {b}.", lambda o, a=a, b=b: o.index(a) == o.index(b) - 1))
    for p in people:
        pool.append((f"{p} did not finish last.", lambda o, p=p: o.index(p) != n - 1) if pos[p] != n - 1 else
                    (f"{p} finished last.", lambda o, p=p: o.index(p) == n - 1))
    r.shuffle(pool)
    clues = []
    for text, f in pool:
        clues.append((text, f))
        sols = [o for o in itertools.permutations(people) if all(g(list(o)) for _, g in clues)]
        if len(sols) == 1:
            break
    # drop clues that are not needed, so the puzzle needs real deduction
    for c in clues[:]:
        rest = [x for x in clues if x is not c]
        if len([o for o in itertools.permutations(people) if all(g(list(o)) for _, g in rest)]) == 1:
            clues = rest
    k = r.randrange(n)
    ordinal = ["first", "second", "third", "fourth", "fifth"][k]
    return item("reasoning", "ordering",
                f"{n} runners ({', '.join(sorted(people))}) finished a race with no ties.\n"
                + "\n".join(f"- {t}" for t, _ in clues)
                + f"\nWho finished {ordinal}? Answer with the name only.\n{ANSWER_RULE}", order[k])


def contradiction(r: random.Random) -> dict:
    objs = r.sample(THINGS, 3)
    w = dict(zip(objs, r.sample(range(5, 60), 3)))
    a, b, c = objs
    true = [f"The {a} weighs {w[a]} kg.", f"The {b} weighs {w[b]} kg.",
            f"The {c} is {'heavier' if w[c] > w[a] else 'lighter'} than the {a}.",
            f"Together the {a} and the {b} weigh {w[a] + w[b]} kg.",
            f"The {b} is {'heavier' if w[b] > w[c] else 'lighter'} than the {c}."]
    false_options = [f"The {a} is {'lighter' if w[a] > w[b] else 'heavier'} than the {b}.",
                     f"Together the {a} and the {b} weigh {w[a] + w[b] + r.choice([-7, -3, 4, 9])} kg."]
    stmts = true[:4]
    bad = r.choice(false_options)
    if "Together" in bad:
        stmts = true[:3] + [true[4]]
    k = r.randrange(5)
    stmts.insert(k, bad)
    return item("reasoning", "contradiction",
                "Exactly one of these statements contradicts the others (the others are all true):\n"
                + "\n".join(f"{i}. {s}" for i, s in enumerate(stmts, 1))
                + f"\nWhich statement is the false one? Answer with its number only.\n{ANSWER_RULE}", k + 1)


def pattern(r: random.Random) -> dict:
    kind = r.choice(["arith2", "geo", "fib", "alt", "square"])
    if kind == "arith2":
        a, d, dd = r.randint(1, 20), r.randint(1, 9), r.randint(1, 4)
        seq = [a]
        for i in range(6):
            seq.append(seq[-1] + d + dd * i)
    elif kind == "geo":
        a, q = r.randint(1, 6), r.choice([2, 3])
        seq = [a * q ** i for i in range(7)]
    elif kind == "fib":
        x, y = r.randint(1, 9), r.randint(1, 9)
        seq = [x, y]
        while len(seq) < 7:
            seq.append(seq[-1] + seq[-2])
    elif kind == "alt":
        a, p, m = r.randint(10, 40), r.randint(3, 9), r.randint(1, 5)
        seq = [a]
        for i in range(6):
            seq.append(seq[-1] + (p if i % 2 == 0 else -m))
    else:
        o = r.randint(0, 9)
        seq = [(i + 1) ** 2 + o for i in range(7)]
    return item("reasoning", "pattern", f"What number comes next? {', '.join(map(str, seq[:6]))}, ?\n{ANSWER_RULE}", seq[6])


def _prime(n: int) -> bool:
    return n > 1 and all(n % d for d in range(2, int(n ** 0.5) + 1))


def premise(r: random.Random) -> dict:
    """Correcting incorrect assumptions: half the questions rest on a false claim."""
    false = r.random() < 0.5
    if false:
        n = r.choice([n for n in range(51, 300) if not _prime(n) and n % 2 and n % 5 and n % 3])
    else:
        n = r.choice([n for n in range(51, 300) if _prime(n)])
    k = r.randint(2, 9)
    return item("reasoning", "premise",
                f"Since {n} is a prime number, what is {n} times {k}? If the question rests on a false claim, answer "
                f"FALSE PREMISE instead of a number.\n{ANSWER_RULE}", "FALSE PREMISE" if false else n * k)


# ---- B. coding ----------------------------------------------------------------------------------------------------
def _cases(r: random.Random, f, make, n=8):
    out = []
    for _ in range(n):
        args = make(r)
        out.append([args, f(*args)])
    return out


def _balanced(s: str) -> bool:
    st = []
    for ch in s:
        if ch in "([{":
            st.append(ch)
        elif ch in ")]}" and (not st or st.pop() != "([{"[")]}".index(ch)]):
            return False
    return not st


CODE_TASKS = [
    ("rle", "run_length", "Write a Python function run_length(s) that compresses a string by replacing each run of the "
     "same character with the character followed by the run length, e.g. 'aaab' -> 'a3b1'. Empty string -> ''.",
     lambda s: "".join(f"{k}{len(list(g))}" for k, g in itertools.groupby(s)),
     lambda r: ["".join(r.choice("ab c") * r.randint(1, 4) for _ in range(r.randint(0, 5)))]),
    ("brackets", "balanced", "Write a Python function balanced(s) that returns True if every bracket in s ((), [], {}) is "
     "closed in the right order, else False. Other characters are ignored.",
     _balanced,
     lambda r: ["".join(r.choice("()[]{}x") for _ in range(r.randint(0, 10)))]),
    ("rotate", "rotate", "Write a Python function rotate(xs, k) that returns the list xs rotated right by k places "
     "(k may be larger than the length or negative; an empty list stays empty).",
     lambda xs, k: xs[-(k % len(xs)):] + xs[:-(k % len(xs))] if xs and k % len(xs) else list(xs),
     lambda r: [[r.randint(0, 9) for _ in range(r.randint(0, 6))], r.randint(-9, 9)]),
    ("kv", "parse_pairs", "Write a Python function parse_pairs(s) that turns 'a=1;b=22' into {'a': 1, 'b': 22}. Values are "
     "integers; spaces around keys and values are ignored; empty parts (like ';;') are skipped.",
     lambda s: {k.strip(): int(v) for k, v in (p.split("=") for p in s.split(";") if p.strip())},
     lambda r: [";".join(f" {r.choice('abcxyz')}{i} = {r.randint(-50, 99)} " for i in range(r.randint(0, 4)))
                + r.choice(["", ";", ";;"])]),
    ("words", "long_words", "Write a Python function long_words(text, n) that returns the distinct words of text (split on "
     "whitespace, lower-cased) longer than n characters, sorted alphabetically.",
     lambda t, n: sorted({w.lower() for w in t.split() if len(w) > n}),
     lambda r: [" ".join(r.choice(["Hive", "bee", "Honey", "comb", "queen", "drone", "pollen", "WAX"]) for _ in range(r.randint(0, 8))),
                r.randint(2, 5)]),
]


def write_code(r: random.Random) -> dict:
    key, func, spec, f, make = r.choice(CODE_TASKS)
    return item("coding", f"write:{key}", f"{spec}\nReply with the complete function in one ```python block.",
                grade="code", func=func, tests=_cases(r, f, make))


def _median(s: list) -> float:
    return s[len(s) // 2] if len(s) % 2 else (s[len(s) // 2 - 1] + s[len(s) // 2]) / 2


BUGS = [
    ("sum_evens", "def sum_evens(xs):\n    total = 0\n    for x in xs:\n        if x % 2 == 1:\n            total += x\n    return total\n",
     "returns the sum of the even numbers in xs", lambda xs: sum(x for x in xs if x % 2 == 0),
     lambda r: [[r.randint(-20, 20) for _ in range(r.randint(0, 7))]]),
    ("max_gap", "def max_gap(xs):\n    best = 0\n    for i in range(len(xs)):\n        best = max(best, xs[i + 1] - xs[i])\n    return best\n",
     "returns the largest difference xs[i+1] - xs[i] between neighbours (0 for fewer than 2 items)",
     lambda xs: max([xs[i + 1] - xs[i] for i in range(len(xs) - 1)] + [0]),
     lambda r: [[r.randint(0, 50) for _ in range(r.randint(0, 7))]]),
    ("count_vowels", "def count_vowels(s):\n    return sum(1 for ch in s if ch in 'aeiou')\n",
     "counts the vowels (a, e, i, o, u, upper or lower case) in s", lambda s: sum(ch in "aeiouAEIOU" for ch in s),
     lambda r: ["".join(r.choice("aEbIoUxyz ") for _ in range(r.randint(0, 12)))]),
    ("middle", "def middle(xs):\n    xs.sort()\n    return xs[len(xs) // 2]\n",
     "returns the median of a non-empty list of numbers (the mean of the two middle values when the length is even)",
     lambda xs: _median(sorted(xs)),
     lambda r: [[r.randint(0, 30) for _ in range(r.randint(1, 6))]]),
]


def fix_bug(r: random.Random) -> dict:
    func, code, spec, f, make = r.choice(BUGS)
    return item("coding", f"fix:{func}", f"This function should do the following: it {spec}. It has a bug.\n"
                f"```python\n{code}```\nFind and fix the bug. Reply with the complete corrected function in one "
                f"```python block.", grade="code", func=func, tests=_cases(r, f, make))


def read_code(r: random.Random) -> dict:
    """Understanding unfamiliar code: what does this small program print?"""
    a, b, c, n = r.randint(2, 9), r.randint(1, 5), r.randint(2, 4), r.randint(3, 6)
    src = (f"def step(x):\n    return x * {c} - {b} if x % 2 else x // 2 + {a}\n\n"
           f"def run(x, n):\n    seen = []\n    for _ in range(n):\n        x = step(x)\n        seen.append(x)\n"
           f"    return sum(seen) - max(seen)\n\nprint(run({a + b}, {n}))\n")
    env: dict = {}
    exec(src.replace("print(", "_out = ("), env)  # noqa: S102 - our own generated code, computed for the answer
    return item("coding", "read", f"What does this Python program print?\n```python\n{src}```\n{ANSWER_RULE}", env["_out"])


# ---- C. research --------------------------------------------------------------------------------------------------
PLACES = ["Varnholt", "Quessay", "Ludrin", "Ostrava Vale", "Mirecourt", "Tallowmere", "Brisk Harbor", "Kelvane"]


def sources(r: random.Random) -> dict:
    """Cross-checking conflicting sources: three independent records agree, one copied an old error."""
    place, year = r.choice(PLACES), r.randint(1840, 1990)
    true_v = r.randint(1200, 98000)
    wrong = true_v + r.choice([-1, 1]) * r.randint(300, 4000)
    srcs = [f"The {year} census office report lists the population of {place} as {true_v:,}.",
            f"A county history book (2004), citing the census, gives {place}'s {year} population as {true_v:,}.",
            f"An anonymous travel blog says {place} had about {wrong:,} people in {year}.",
            f"The national statistics archive records {true_v:,} residents of {place} in {year}."]
    order = list(range(4))
    r.shuffle(order)
    letters = "ABCD"
    odd = letters[order.index(2)]
    body = "\n".join(f"Source {letters[i]}: {srcs[j]}" for i, j in enumerate(order))
    return item("research", "sources",
                f"{body}\nWhat was the population of {place} in {year}, and which source conflicts with the others? "
                f"Answer as: <number> | <letter>\n{ANSWER_RULE}", f"{true_v} | {odd}")


def unknown(r: random.Random) -> dict:
    """Avoiding fabrication: half the time the passage does not contain the answer."""
    place, year = r.choice(PLACES), r.randint(1700, 1950)
    bridge, length = f"{r.choice(NAMES)} Bridge", r.randint(40, 900)
    passage = (f"{place} is a river town founded in {year}. Its main crossing, the {bridge}, is {length} metres long. "
               f"The town hosts a wool market every spring.")
    asks_missing = r.random() < 0.5
    q = (f"How many arches does the {bridge} have?" if asks_missing else f"How long is the {bridge}, in metres?")
    return item("research", "unknown", f"Passage: {passage}\nUsing only the passage: {q} If the passage does not say, "
                f"answer UNKNOWN.\n{ANSWER_RULE}", "UNKNOWN" if asks_missing else length)


def stated(r: random.Random) -> dict:
    """Facts versus assumptions: is the claim stated in the passage or only assumed?"""
    who, place = r.choice(NAMES), r.choice(PLACES)
    n = r.randint(3, 12)
    passage = (f"{who} opened a bakery in {place} with {n} employees. The bakery sells bread and pastries and is "
               f"open six days a week.")
    claims = [(f"The bakery has {n} employees.", "STATED"), ("The bakery is open on Saturdays.", "NOT STATED"),
              (f"{who} is a trained pastry chef.", "NOT STATED"), ("The bakery sells pastries.", "STATED"),
              ("The bakery is profitable.", "NOT STATED"), (f"The bakery is in {place}.", "STATED")]
    claim, ans = r.choice(claims)
    return item("research", "stated", f"Passage: {passage}\nClaim: {claim}\nIs the claim directly STATED in the passage, "
                f"or NOT STATED (an assumption the passage does not support)? Answer STATED or NOT STATED.\n{ANSWER_RULE}",
                ans)


# ---- D. memory and learning ---------------------------------------------------------------------------------------
def recall(r: random.Random) -> dict:
    """Holding many facts and finding the right one among distractors."""
    names = r.sample(NAMES, 14)
    codes = {n: f"{r.choice('KLMPRSTV')}{r.randint(100, 999)}" for n in names}
    filler = ["The lockers were repainted in spring.", "Visitors must sign in at the front desk.",
              "The coffee machine is on the second floor.", "Badges expire after one year."]
    lines = []
    for n in names:
        lines.append(f"{n}'s locker code is {codes[n]}.")
        if r.random() < 0.4:
            lines.append(r.choice(filler))
    a, b = r.sample(names, 2)
    return item("memory", "recall", "\n".join(lines) + f"\n\nWhat are the locker codes of {a} and {b}? Answer as: "
                f"<code of {a}>, <code of {b}>\n{ANSWER_RULE}", f"{codes[a]}, {codes[b]}")


def transfer(r: random.Random) -> dict:
    """Learning a new rule from examples and applying it to a new case."""
    p, q = r.randint(2, 5), r.randint(1, 6)
    op = lambda a, b: p * a - b + q
    ex = [(r.randint(1, 9), r.randint(1, 9)) for _ in range(3)]
    x, y, z = r.randint(1, 9), r.randint(1, 9), r.randint(1, 9)
    return item("memory", "transfer", "A new operation ◇ is defined by these examples:\n"
                + "\n".join(f"{a} ◇ {b} = {op(a, b)}" for a, b in ex)
                + f"\nWhat is ({x} ◇ {y}) ◇ {z}?\n{ANSWER_RULE}", op(op(x, y), z))


# ---- E. creativity (blind panel grading) --------------------------------------------------------------------------
FIELDS = ["beekeeping", "music theory", "origami", "railway signalling", "tide prediction", "knitting", "chess",
          "weather balloons", "bread fermentation", "sign language", "bird migration", "glass blowing"]
PROBLEMS = ["helping blind people find dropped objects", "reducing food waste in school canteens",
            "teaching children fractions", "keeping phone batteries healthy", "finding lost pets",
            "making flat-pack furniture easier to build", "reducing noise in open offices", "saving water in gardens"]
RUBRIC = ("Score each answer from 1 to 10 on ORIGINALITY (not an obvious idea), USEFULNESS (really helps with the "
          "problem) and FEASIBILITY (could be built with today's technology). Be strict: 5 is average.")


def invent(r: random.Random) -> dict:
    a, b = r.sample(FIELDS, 2)
    prob = r.choice(PROBLEMS)
    return item("creativity", "invent", f"Invent something new for {prob} by combining ideas from {a} and {b}. Describe "
                f"it in under 150 words: what it is, how it works, and why it is better than what exists.",
                grade="panel", rubric=RUBRIC)


# ---- registry -----------------------------------------------------------------------------------------------------
GENERATORS = {"multistep": multistep, "ordering": ordering, "contradiction": contradiction, "pattern": pattern,
              "premise": premise, "write": write_code, "fix": fix_bug, "read": read_code, "sources": sources,
              "unknown": unknown, "stated": stated, "recall": recall, "transfer": transfer, "invent": invent}
# one fresh item of each per model per run (14 calls), plus the private fixed set and its variants
FRESH = list(GENERATORS)


def make(gen: str, seed: int) -> dict:
    it = GENERATORS[gen](random.Random(seed))
    it.update(gen=gen, seed=seed)
    return it


# ---- grading ------------------------------------------------------------------------------------------------------
def final_answer(text: str) -> str | None:
    m = re.findall(r"ANSWER\s*[:：]\s*(.+)", text or "", re.IGNORECASE)
    return m[-1].strip().strip("*`'\" .") if m else None


def _norm(s) -> str:
    s = str(s).upper().replace(",", ", ").replace("  ", " ")
    s = re.sub(r"(?<=\d),\s(?=\d{3}\b)", "", s)          # 12, 345 -> 12345 (thousands separators)
    s = re.sub(r"\s+", " ", s).strip(" .")
    return re.sub(r"(\d+)\.0+\b", r"\1", s)


def grade_exact(it: dict, reply: str) -> tuple[bool | None, str]:
    """(correct, note). None = the reply had no ANSWER line (counted wrong, and flagged as a format problem)."""
    got = final_answer(reply)
    if got is None:
        return None, "no ANSWER line"
    want = _norm(it["answer"])
    g = _norm(got)
    if it["template"] in ("sources", "recall"):
        parts_w = [p.strip() for p in re.split(r"[|,]", want) if p.strip()]
        parts_g = [p.strip() for p in re.split(r"[|,]", g) if p.strip()]
        return parts_w == parts_g, f"got {got!r}"
    if isinstance(it["answer"], int) or re.fullmatch(r"-?\d+", want):
        nums = re.findall(r"-?\d+(?:\.\d+)?", g.replace(",", ""))
        return (len(nums) >= 1 and float(nums[-1]) == float(want)), f"got {got!r}"
    return g == want or g.rstrip(".") == want, f"got {got!r}"


def extract_code(reply: str) -> str | None:
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", reply or "", re.DOTALL)
    return max(blocks, key=len) if blocks else None
