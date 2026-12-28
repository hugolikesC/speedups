"""Verify complete score sheet projections against fresh frame calculations."""

import re

import workload


def integer(x):
    assert type(x) is int and abs(x) < 2**63


def size_bound(data):
    text = repr(data)
    assert text.isascii() and len(text) <= 1 << 20


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and 1 <= len(initial) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    size_bound(payload)

    def fields(pairs):
        assert type(pairs) is tuple
        seen = set()
        for pair in pairs:
            assert type(pair) is tuple and len(pair) == 2
            name, value = pair
            assert type(name) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", name)
            assert name not in seen
            seen.add(name)
            integer(value)
            assert (1 if name[0] == "T" else 0) <= value <= 4
        return seen

    names = fields(initial)
    turns = sum(key[0] == "T" for key in names)
    assert 1 <= turns <= 16
    seats = len(names) // turns - 1
    assert 2 <= seats <= 7
    assert names == {column + str(t) for column in "T" + "ABCDEFG"[:seats]
                     for t in range(turns)}
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        edits, items = frame
        assert fields(edits) <= names
        assert type(items) is tuple and 8 <= len(items) <= 2048
        for item in items:
            integer(item)
            assert 0 <= item // 16 < seats and item % 16 < turns
        total += len(items)
    assert 1024 <= total <= 24000
    return total


def token_count(item, values):
    column = "ABCDEFG"[item // 16]
    tiles = [values[column + str(t)] for t in range(item % 16 + 1)]
    played = sum(v != 0 for v in tiles)
    bonus = sum(v == values["T" + str(t)] for t, v in enumerate(tiles))
    repeats = sum(a == b and a != 0 for a, b in zip(tiles, tiles[1:]))
    return played + bonus + repeats


def direct(payload):
    initial, frames = payload
    values = dict(initial)
    answers = []
    for edits, items in frames:
        values.update(edits)
        row = []
        for item in items:
            tokens = workload.score(item, values.__getitem__)
            integer(tokens)
            assert tokens == token_count(item, values)
            points = workload.post(tokens)
            integer(points)
            assert points == tokens // 3
            row.append(points)
        answers.append(tuple(row))
    return tuple(answers)


def verify(payload):
    count = validate(payload)
    expected = direct(payload)
    result = workload.special(payload)
    assert type(result) is tuple and len(result) == len(expected)
    for actual, correct in zip(result, expected):
        assert type(actual) is tuple and len(actual) == len(correct)
        for value in actual:
            integer(value)
        assert actual == correct
    assert sum(map(len, result)) == count
    size_bound(result)
    # Field order cannot affect the outcome of an atomic group of replacements.
    initial, frames = payload
    reordered = (initial[::-1], tuple((changes[::-1], items) for changes, items in frames))
    assert workload.special(reordered) == expected
    assert result == expected
    return result


def hand():
    sheet = (("A0", 1), ("A1", 1), ("A2", 0), ("B0", 2), ("B1", 2), ("B2", 1),
             ("T0", 1), ("T1", 2), ("T2", 1))
    view = (2, 18, 0, 16, 1, 17, 2, 18)
    changes = ((), (("A2", 1),), (("T1", 1),), (("A1", 0), ("T1", 2)),
               (("B2", 1),), (),
               (("T1", 1), ("A1", 1), ("A2", 0), ("B1", 0), ("B2", 0)),
               (("A2", 1), ("B1", 2), ("B2", 1), ("T1", 2)))
    a = (1, 2, 0, 0, 1, 1, 1, 2)
    b = (2, 2, 0, 0, 1, 1, 2, 2)
    c = (2, 1, 0, 0, 1, 1, 2, 1)
    d = (1, 2, 0, 0, 0, 1, 1, 2)
    e = (1, 0, 0, 0, 1, 0, 1, 0)
    expected = (a, b, c, d, d, d[::-1], e, b)
    frames = tuple((edit, (view[::-1] if j == 5 else view) * 16)
                   for j, edit in enumerate(changes))
    assert verify((sheet, frames)) == tuple(row * 16 for row in expected)


def hidden_state():
    # Different tiles can earn the same token now but change a later repeat.
    initial = tuple((letter + str(t), 4 if letter == "T" else 1)
                    for letter in "ABCDEFGT" for t in range(16))
    items = tuple(range(111, -1, -1)) + tuple(range(16))
    edits = ((), (("A0", 2),), (("A0", 0),), (("A0", 1),),
             (("T0", 1), ("A0", 4), ("G15", 0)), (("A0", 1), ("T0", 4), ("G15", 1)),
             tuple((name, 2) for name, _ in initial), (("G15", 4),))
    frames = tuple((change, items) for change in edits)
    answers = verify((initial, frames))
    assert answers[0][-16:-14] == (0, 1)
    assert answers[1][-16:-14] == (0, 0)
    assert answers[0] == answers[3] == answers[5]
    assert answers[6][0] == 15 and answers[7][0] == 15


def leaders(line):
    high = max(line)
    return tuple(i for i, points in enumerate(line) if points == high)


def main():
    name = workload.label()
    assert type(name) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,60}", name)
    hand()
    hidden_state()
    previous = None
    for seed in (1, 2):
        jobs = workload.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == workload.cases(seed)
        for kind, payload in jobs.items():
            if previous is not None:
                assert all(a != b for a, b in zip(previous[kind], payload))
            result = verify(payload)
            tied = sum(len(leaders(row[i:i + 6])) > 1
                       for row in result for i in range(0, len(row), 6))
            visits = sum(item % 16 + 1 for _, items in payload[1] for item in items)
            print(seed, kind, "frames", len(result), "edits", sum(len(c) for c, _ in payload[1]),
                  "items", sum(map(len, result)), "rows with tied leads", tied,
                  "fresh tile visits", visits)
            if kind == "ordinary":
                assert visits == 46224
                changed = 0
                for j in range(0, len(result), 3):
                    before, preview, restored = result[j:j + 3]
                    assert restored == before
                    changed += leaders(before[:6]) != leaders(preview[:6])
                print("single-edit previews with different final winners", changed)
        previous = jobs


if __name__ == "__main__":
    main()
