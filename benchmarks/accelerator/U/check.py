"""Standalone contract, ranking and state-transition checks."""

import re
from fractions import Fraction

import workload as w


def number(value):
    assert type(value) is int and abs(value) < 2**63


def pair(value):
    assert type(value) is tuple and len(value) == 2
    return value


def size(value):
    data = repr(value)
    assert data.isascii() and len(data) <= 2**20


def updates(values, batch, initial=False):
    assert type(batch) is tuple
    seen = set()
    for entry in batch:
        name, value = pair(entry)
        assert type(name) is str and re.fullmatch(r"[gpr](?:[0-9]|[12][0-9]|3[01])", name)
        assert name not in seen and (initial or name in values)
        number(value)
        seen.add(name)
        values[name] = value


def forms(data):
    clubs = {int(name[1:]) for name in data}
    assert len(data) == 3 * len(clubs)
    result = {}
    for c in clubs:
        games, points, forecast = (data[f"{f}{c}"] for f in "gpr")
        assert 0 <= games <= 1000 and 0 <= points <= games * 3
        assert 0 <= forecast <= 10000
        total = Fraction(points * 10000, 3) + max(0, 5 - games) * forecast
        result[c] = int(total / max(5, games) + Fraction(1, 2))
    return result


def reference(payload):
    size(payload)
    initial, frames = pair(payload)
    assert type(initial) is tuple and 1 <= len(initial) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    state = {}
    updates(state, initial, True)
    forms(state)
    total = 0
    answers = []
    for frame in frames:
        changes, items = pair(frame)
        updates(state, changes)
        rates = forms(state)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert 1 <= w.k() <= min(256, len(items))
        total += len(items)
        grades = []
        for item in items:
            number(item)
            home, away = divmod(item, 32)
            assert home != away and home in rates and away in rates
            gap = abs(rates[home] - rates[away])
            raw = w.score(item, state.__getitem__)
            number(raw)
            assert raw == 10000 - gap
            grade = w.post(raw)
            number(grade)
            assert grade == 1 + sum(gap <= bound for bound in (500, 1000, 2000, 3000))
            grades.append(grade)
        order = sorted(range(len(items)), key=lambda i: (-grades[i], i))
        answers.append(tuple(order[:w.k()]))
    assert 1024 <= total <= 24000
    return tuple(answers), total


def verify(payload):
    before = repr(payload)
    expected, count = reference(payload)
    actual = w.special(payload)
    size(actual)
    assert type(actual) is tuple and len(actual) == len(expected)
    for frame, (reply, target) in enumerate(zip(actual, expected)):
        assert type(reply) is tuple and len(reply) == w.k()
        for position in reply:
            number(position)
            assert 0 <= position < len(payload[1][frame][1])
        assert reply == target, (frame, reply, target)
    assert repr(payload) == before
    return count


def examples():
    initial = tuple(
        field for c, r in enumerate((5000, 5500, 7000, 2000))
        for field in ((f"g{c}", 0), (f"p{c}", 0), (f"r{c}", r))
    )
    board = (2, 3, 1, 67, 34, 35, 32, 64, 1, 96)
    # Grades 3 2 5 1 3 1 5 3 5 2. Three equal best, then three
    # equal middle and two equal low entries. The second 1 is a new slot.
    expected = (2, 6, 8, 0, 4, 7, 1, 9)
    assert w.special((initial, (((), board),))) == (expected,)

    # Return to a saved prefix after unrelated edits, shorten it, replace
    # an earlier loser, and make an inactive board's scores go stale.
    lead = (3,) + (1,) * 8
    short = board * 12
    other = (67,) * 128
    payload = initial, (
        ((), lead + short),
        ((("r2", 6000),), lead + other),
        ((), lead),
        ((), lead[:-1] + (67,) * 121),
        ((), lead + short),
        ((("r3", 5000),), lead + short),
        ((("p0", 15), ("g0", 5)), other),
        ((), lead + short),
        ((("r0", 3500),), lead + short),
        ((("g0", 4), ("p0", 6)), lead + short),
        ((("g0", 0), ("p0", 0)), lead + short),
        ((("r0", 5000),), lead + short),
    )
    verify(payload)

    # All cutoffs and their neighbors. An unsaturated short board must
    # not authorize reusing its reply after new positions are appended.
    initial = (("g31", 0), ("p31", 0), ("r31", 0),
               ("g0", 0), ("p0", 0), ("r0", 0),
               ("g5", 0), ("p5", 0), ("r5", 0))
    frames = []
    for boundary in (500, 1000, 2000, 3000):
        for offset in (-1, 0, 1):
            block = (31, 5) * 4
            changes = (("r31", boundary + offset), ("r5", boundary))
            frames.append((changes, block))
            frames.append(((), block + (31 * 32 + 5,) * 100))
    verify((initial, tuple(frames)))


def main():
    name = w.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    number(w.k())
    assert w.k() == 8
    examples()
    previous = None
    for seed in (1, 2):
        streams = w.cases(seed)
        assert type(streams) is dict and tuple(streams) == ("ordinary", "adverse")
        assert all(type(key) is str for key in streams)
        for kind, payload in streams.items():
            if previous is not None:
                assert previous[kind][0] != payload[0] and previous[kind][1] != payload[1]
            count = verify(payload)
            print(seed, kind, len(payload[1]), "frames", count, "positions checked")
        assert streams == w.cases(seed) and w.label() == name
        verify(streams["ordinary"])
        previous = streams
    print("All checks passed")


if __name__ == "__main__":
    main()
