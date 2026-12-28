"""Independent semantic checks for the three queries and the online driver."""

from fractions import Fraction
from itertools import product

import trial


def validate(x, depth=0):
    assert depth <= 12
    if type(x) is tuple:
        for item in x:
            validate(item, depth + 1)
    elif type(x) is int:
        assert x.bit_length() <= 256
    elif type(x) is str:
        assert x.isascii()
    else:
        assert type(x) in (bool, bytes) or x is None


def evaluate(kind, data, row):
    if kind == "automaton":
        table = [data[i:i + 16] for i in range(0, len(data), 16)]
        node = 0
        for letter in row:
            node = table[node][letter]
        return node % 2 == 1
    if kind == "schedule":
        clock = 0
        for job, earliest, last in row:
            clock = max(clock, earliest) + data[job]
            if clock > last:
                return False
        return True
    assert kind == "coverage"
    crossings = 0
    for a, b in zip(row, row[1:] + row[:1]):
        x, y = data[a]
        u, v = data[b]
        if (y > 0) != (v > 0):
            crossings += x - Fraction(y * (u - x), v - y) > 0
    return crossings % 2 == 1


def verify(payload):
    validate(payload)
    kind, initial, rows, edits = payload
    data = list(initial)
    answers = []
    for key, value in edits:
        data[key] = value
        answers.append(any(evaluate(kind, data, row) for row in rows))
    expected = tuple(answers)
    for function in (trial.direct, trial.strong, trial.optimized):
        result = function(payload)
        assert type(result) is tuple and result == expected
        assert all(type(value) is bool for value in result)
        assert function((kind, initial, rows, ())) == ()
        assert result == expected
    return expected


def main():
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    first = trial.cases(1)
    second = trial.cases(2)
    for seed, jobs in ((1, first), (2, second)):
        assert list(jobs) == ["first", "second", "third", "adverse"]
        assert jobs == trial.cases(seed)
        for name, payload in jobs.items():
            assert first[name] != second[name]
            assert len(repr(payload)) < 2 ** 20
            answer = verify(payload)
            assert answer and len(repr(answer)) < 2 ** 20

    # Every two-state binary transition table, mutating each reachable key.
    for values in product(range(2), repeat=4):
        data = [0] * 32
        positions = (0, 1, 16, 17)
        for key, value in zip(positions, values):
            data[key] = value
        words = (b"", b"\0\1", b"\1\0\1", b"\0\1")
        edits = tuple((k, bit) for bit in (1, 0, 1) for k in positions)
        verify(("automaton", tuple(data), words, edits * 3))
        verify(("automaton", tuple(data), (), edits))

    # Deadline equality, early failures and changing winners after invalidation.
    plans = (((0, 0, 2), (1, 3, 6)), ((2, 0, 4), (0, 4, 8)))
    changes = ((2, 6), (2, 7), (2, 5), (1, 4), (2, 4), (0, 5), (0, 2))
    verify(("schedule", (2, 3, 4), plans, changes * 5))
    verify(("schedule", (0,), ((),), ((0, 1),) * 5))

    # Vertices on the ray, both winding orders and degenerate edges.
    points = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for ring in ((0, 1, 2, 3), (3, 2, 1, 0), (2,), (0, 1, 1, 2)):
        verify(("coverage", points, (ring,),
                tuple((i, (x, y)) for i in range(4)
                      for x, y in product((-2, 0, 2), repeat=2))))
    print("All trial checks passed.")


if __name__ == "__main__":
    main()
