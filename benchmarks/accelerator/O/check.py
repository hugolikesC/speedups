"""Check complete replies against fresh scoring and stable positional sorting."""

from random import Random
import re

import workload


def integer(value):
    return type(value) is int and abs(value) < 1 << 63


def pairs(entries):
    assert type(entries) is tuple
    seen = set()
    for pair in entries:
        assert type(pair) is tuple and len(pair) == 2
        name, value = pair
        assert type(name) is str and re.fullmatch(r"[a-zA-Z0-9_]{1,32}", name)
        assert name not in seen and integer(value)
        seen.add(name)
    return seen


def direct(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    names = pairs(initial)
    assert 1 <= len(names) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    fields = dict(initial)
    k = workload.k()
    assert type(k) is int and 1 <= k <= 256
    answers = []
    touched = {}
    total = eligible = first_seen = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert pairs(changes) <= names
        fields.update(changes)
        assert 0 <= fields["shade"] < 1 << 24 and fields["jars"] > 0
        assert type(items) is tuple and max(8, k) <= len(items) <= 2048
        total += len(items)
        grades = []
        # This set counts distinct eligible positions. It never supplies a grade.
        seen = touched.setdefault((fields["shade"], items), set())
        for pos, item in enumerate(items):
            assert integer(item) and 0 <= item >> 24 < 62
            assert f"stock_{item >> 24}" in names and f"price_{item >> 24}" in names
            raw = workload.score(item, fields.__getitem__)
            grade = workload.post(raw)
            assert integer(raw) and integer(grade) and 0 <= grade <= 256
            assert (raw == -1) == (grade == 0)
            grades.append(grade)
            if grade:
                eligible += 1
                if pos not in seen:
                    first_seen += 1
                    seen.add(pos)
        order = sorted(range(len(items)), key=lambda pos: (-grades[pos], pos))
        answers.append(tuple(order[:k]))
    assert 1024 <= total <= 24000
    return tuple(answers), (total, len(touched), eligible, first_seen)


def verify(payload, hand=None):
    original = repr(payload)
    assert original.isascii() and len(original) <= 1 << 20
    expected, counts = direct(payload)
    if hand is not None:
        assert expected == hand
    got = workload.special(payload)
    assert type(got) is tuple and len(got) == len(expected)
    for number, (answer, want) in enumerate(zip(got, expected)):
        assert type(answer) is tuple and all(integer(pos) for pos in answer)
        assert answer == want, (number, answer, want)
    assert repr(got).isascii() and len(repr(got)) <= 1 << 20
    assert workload.special(payload) == expected
    assert got == expected and repr(payload) == original
    return counts


def hand_case():
    initial = (("jars", 1), ("budget", 120), ("shade", 0),
               ("stock_0", 1), ("stock_1", 0), ("stock_2", 0),
               ("price_0", 100), ("price_1", 120), ("price_2", 90))
    line = 1 << 24
    # Blue differences 0, 1, 2 and 3 tie for the best displayed grade.
    items = (1, line, 0, 4, 3, line + 2, 6, 10, 3, line + 5) + (3 * line - 1,) * 118
    edits = ((), (("stock_1", 1),), (("stock_2", 1),), (("stock_2", 0),),
             (("stock_0", 0),), (("budget", 119),), (("stock_0", 1),), (("budget", 120),))
    only_zero = (0, 2, 4, 8, 3, 6, 7, 1)
    both = (0, 1, 2, 4, 5, 8, 3, 6)
    only_one = (1, 5, 9, 0, 2, 3, 4, 6)
    expected = (only_zero, both, both, both, only_one, tuple(range(8)), only_zero, both)
    verify((initial, tuple((change, items) for change in edits)), expected)


def masks():
    # All availability patterns, sparse base IDs, two shades and reversed order.
    rng = Random(1)
    bases = (0, 4, 22, 61)
    initial = [("jars", 2), ("shade", 0), ("budget", 200)]
    for base in bases:
        initial.extend(((f"price_{base}", 100), (f"stock_{base}", 2)))
    rows = tuple((rng.choice(bases) << 24) | rng.randrange(1 << 24) for _ in range(60))
    rows += rows[:4]
    frames = []
    for i in range(16):
        mask = i ^ (i >> 1)
        changes = tuple((f"stock_{base}", 2 if mask & (1 << j) else 1)
                        for j, base in enumerate(bases))
        frames.append((changes + (("shade", 0),), rows))
        frames.append(((("shade", 0xffffff),), rows))
        frames.append(((("shade", 0),), rows[::-1] if i % 3 else rows[:8]))
    verify((tuple(initial), tuple(frames)))


def long_list():
    # Maximum list length, with the first winners at its far end.
    initial = [("shade", 0), ("jars", 1), ("budget", 100)]
    for base in range(62):
        initial.extend(((f"stock_{base}", 1), (f"price_{base}", 100)))
    white = tuple(((i % 61) << 24) | 0xffffff for i in range(2040))
    rows = white + tuple((61 << 24) | i for i in range(8))
    changes = ((), (("stock_61", 0),), (("stock_61", 1),), (("price_0", 101),),
               (("budget", 0),), (("budget", 100),), (("shade", 0xffffff),), ())
    frames = tuple((edit, rows if i < 6 else rows[::-1]) for i, edit in enumerate(changes))
    verify((tuple(initial), frames))


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,60}", label)
    assert workload.k() == 8
    hand_case()
    masks()
    long_list()
    prior = None
    print("seed stream positions views eligible first-eligible")
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed)
        for name, payload in cases.items():
            assert prior is None or payload != prior[name]
            print(seed, name, *verify(payload))
        prior = cases
    assert workload.label() == label and workload.k() == 8
    print("All frames, types, bounds and repeated runs checked.")


if __name__ == "__main__":
    main()
