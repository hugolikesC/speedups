"""Check the full online replies, application inputs and race clock arithmetic."""

from itertools import product
from random import Random
from re import fullmatch

import workload as app


def integer(value):
    assert type(value) is int and abs(value) < 2**63


def pairs(values):
    assert type(values) is tuple
    fields = set()
    for pair in values:
        assert type(pair) is tuple and len(pair) == 2
        field, value = pair
        assert type(field) is str and fullmatch(r"[A-Za-z0-9_]{1,32}", field)
        assert field not in fields
        fields.add(field)
        integer(value)
        if field[0] == "p":
            assert value > 0
        else:
            assert field[0] == "t"
            assert value >= (-1 if int(field[1:]) % 11 else 0)
    return fields


def check(payload):
    assert type(payload) is tuple and len(payload) == 2
    before = repr(payload)
    assert len(before.encode("ascii")) <= 1 << 20
    initial, frames = payload
    assert 1 <= len(initial) <= 128
    keys = pairs(initial)
    groups, extra = divmod(len(initial), 12)
    assert groups and not extra
    assert keys == ({f"p{g}" for g in range(groups)} |
                    {f"t{i}" for i in range(11 * groups)})
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    current = dict(initial)
    expected = []
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        edits, items = frame
        assert pairs(edits) <= keys
        current.update(edits)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total += len(items)
        row = []
        for item in items:
            integer(item)
            assert 0 <= item < 11 * groups
            seconds = app.score(item, current.__getitem__)
            integer(seconds)
            minutes = app.post(seconds)
            integer(minutes)
            row.append(minutes)
        expected.append(tuple(row))
    assert 1024 <= total <= 24000
    result = app.special(payload)
    assert repr(payload) == before
    assert type(result) is tuple and len(result) == len(frames)
    assert len(repr(result).encode("ascii")) <= 1 << 20
    for got, want in zip(result, expected):
        assert type(got) is tuple and got == want
        for value in got:
            integer(value)
    return result


def example():
    # Fix a split by twelve seconds. Its own display stays at four minutes,
    # but the estimate two checkpoints later crosses a rounding boundary.
    initial = (("p0", 125), ("t0", 0)) + tuple(
        (f"t{i}", 1000 if i == 4 else -1) for i in range(1, 11))
    page = (3, 1, 2, 4, 5, 1, 0, 3)
    edits = ((("t1", 240),), (("t1", 252),), (("t1", -1),),
             (("t2", 510), ("p0", 120)), (("p0", 105), ("t2", -1)),
             (), (("t0", 20),), (("t4", -1),))
    frames = tuple((batch, (page if i < 5 else page[::-1]) * 16)
                   for i, batch in enumerate(edits))
    want = ((12, 4, 8, 17, 21, 4, 0, 12), (13, 4, 8, 17, 21, 4, 0, 13),
            (13, 4, 8, 17, 21, 4, 0, 13), (13, 4, 9, 17, 21, 4, 0, 13),
            (11, 4, 7, 17, 20, 4, 0, 11), (11, 0, 4, 20, 17, 7, 4, 11),
            (11, 0, 4, 20, 17, 7, 4, 11), (11, 0, 4, 18, 14, 7, 4, 11))
    assert check((initial, frames)) == tuple(row * 16 for row in want)
    assert app.score(4, {"t4": 1000}.__getitem__) == 1000
    assert app.score(3, {"t3": -1, "t2": -1, "t1": 240, "p0": 125}.__getitem__) == 740


def varied(seed):
    # Ten groups, reordered fields, partial withdrawals and simultaneous edits.
    rng = Random(seed)
    names = [f"p{i}" for i in range(10)] + [f"t{i}" for i in range(110)]

    def value(field):
        if field[0] == "p":
            return rng.randrange(150, 600)
        g, j = divmod(int(field[1:]), 11)
        if not j:
            return 40 * g
        return -1 if rng.randrange(2) else 40 * g + 500 * j + rng.randrange(30)

    rng.shuffle(names)
    initial = tuple((s, value(s)) for s in names)
    frames = []
    for i in range(16):
        changes = tuple((s, value(s)) for s in rng.sample(names, (120, 2, 15, 0)[i % 4]))
        items = tuple(rng.randrange(110) for _ in range(2048 if i == 0 else 75))
        frames.append((changes, items))
    check((initial, tuple(frames)))


def anchors():
    # An observation can arrive at exactly the predicted time. It must still
    # block an earlier edit until withdrawn, even when its withdrawal is silent.
    initial = (("p0", 150), ("t0", 0)) + tuple((f"t{i}", -1) for i in range(1, 11))
    edits = ((), (("t2", 600),), (("t5", 1620), ("t1", 375)),
             (("t1", 300), ("t5", -1)), (("t2", -1),), (("t1", 375),),
             (("t1", 375), ("t5", 1575)), (("t1", -1),))
    page = tuple(range(1, 9)) * 16
    result = check((initial, tuple((batch, page) for batch in edits)))
    assert result[0] == result[1] == result[3] == result[4]
    assert result[2][:6] == (6, 10, 15, 20, 27, 32)
    assert result[5] == result[6] and result[5][1] == 11
    assert result[7][:6] == (5, 10, 15, 20, 26, 31)


def transitions():
    # Every ordered transition among 18 states. Some readings exactly match
    # predictions and others differ by less than a displayed minute.
    fixed = (("t0", 0),) + tuple((f"t{i}", -1) for i in range(1, 11) if i not in (1, 3))
    fields = ("p0", "t1", "t3")
    states = tuple(product((150, 165), (-1, 300, 312), (-1, 900, 928)))
    items = tuple(range(11)) * 3
    for source in states:
        initial = fixed + tuple(zip(fields, source))
        frames = []
        for target in states:
            for old, new in ((source, target), (target, source)):
                edits = tuple((k, b) for k, a, b in zip(fields, old, new) if a != b)
                frames.append((edits, items))
        check((initial, tuple(frames)))


def main():
    name = app.label()
    assert type(name) is str and fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    example()
    anchors()
    transitions()
    previous = None
    saved = []
    for seed in (1, 2):
        cases = app.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == app.cases(seed) and app.label() == name
        for kind, payload in cases.items():
            if previous is not None:
                paired = tuple(zip(payload[1], previous[kind][1]))
                assert any(a[0] != b[0] for a, b in paired)
                assert any(a[1] != b[1] for a, b in paired)
            result = check(payload)
            saved.append((result, repr(result)))
            print(seed, kind, len(result), "frames,", sum(map(len, result)), "requests")
        previous = cases
        varied(seed)
    assert all(repr(result) == text for result, text in saved)
    print("Passed both streams, full ordered replies, bounds, edits and the example.")


if __name__ == "__main__":
    main()
