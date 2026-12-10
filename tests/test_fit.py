"""Fit or read in parts: a model always reads every answer in full, within its context."""
from hive import fit
from hive.providers import Reply


class Prov:
    def __init__(self, context):
        self.context_tokens, self.seen = context, []

    def complete(self, system, user, max_tokens=500):
        assert fit.tokens(system) + fit.tokens(user) + max_tokens <= self.context_tokens  # never overflows
        self.seen.append(user)
        return Reply(f"finding {len(self.seen)}", 1, 1, "p")


def test_everything_in_one_pass_when_it_fits():
    p = Prov(32000)
    out = fit.prepare(p, "sys", "Q?", {"Mind 1": "a" * 3000, "Mind 2": "b" * 3000}, 1500)
    assert out["mode"] == "full" and "a" * 3000 in out["block"] and "b" * 3000 in out["block"] and not p.seen


def test_too_long_is_read_in_full_in_parts():
    p = Prov(4000)
    long_answer = "\n".join(f"line {i} " + "x" * 60 for i in range(400))  # ~27k characters
    out = fit.prepare(p, "sys", "Q?", {"Mind 1": "short answer", "Mind 2": long_answer}, 1500)
    assert out["mode"] == "read in parts" and out["passes"] == len(p.seen) > 2
    read = "".join(u.split("---\n", 1)[1] for u in p.seen[1:])
    assert all(f"line {i} " in read for i in range(400))  # every line of the long answer was read
    assert "Mind 2 (part 1 of" in out["block"] and "short answer" in p.seen[0]


def test_split_keeps_every_character_in_order():
    text = "para one\n" + "y" * 5000 + "\npara three\n"
    parts = fit.split(text, 1000)
    assert "".join(parts).rstrip("\n") == text.rstrip("\n") and all(len(x) <= 1000 for x in parts)


def test_pack_gives_short_answers_whole_and_marks_cuts():
    out = fit.pack("Q?", {"A": "x" * 100, "B": "y" * 9000, "C": "z" * 9000}, 2000)
    assert "x" * 100 in out and out.count("not shown") == 2 and fit.tokens(out) <= 2000
