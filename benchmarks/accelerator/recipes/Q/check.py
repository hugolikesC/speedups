"""Independent full enumeration, hand examples and public mode checks."""

from itertools import product

import example
from speedups.accelerator import Accelerator


def oracle(payload):
    (k, initial, bins, calendars, tickets), frames = payload
    aisles = dict(enumerate(initial))
    counts = {i: n for i, (_, n) in enumerate(bins)}
    tools = dict(enumerate(calendars))
    result = []
    for access, stock, slots in frames:
        aisles.update(access)
        counts.update(stock)
        tools.update(slots)
        feasible = []
        for i, (material, need, tool, length, priority) in enumerate(tickets):
            choices = [b for b in (material * 2, material * 2 + 1)
                       if aisles[bins[b][0]] and counts[b] >= need]
            if not choices:
                continue
            source = min(choices, key=lambda b: (-counts[b], b))
            day = tools[tool]
            for start in range(len(day) - length + 1):
                if all(day[j] == ord("0") for j in range(start, start + length)):
                    feasible.append((-priority, i, bins[source][0], source, tool, start))
                    break
        result.append(tuple(row[1:] for row in sorted(feasible)[:k]))
    return tuple(result)


def immutable(x):
    if type(x) is tuple:
        for child in x:
            immutable(child)
    else:
        assert type(x) in (int, str, bytes, bool, type(None))


def same(actual, expected):
    assert type(actual) is tuple and actual == expected
    assert len(repr(actual).encode()) < 2**20
    for picks in actual:
        assert type(picks) is tuple
        for row in picks:
            assert type(row) is tuple and len(row) == 5
            assert all(type(x) is int for x in row)


def compare(payload, expected):
    before = repr(payload)
    same(example.direct(payload), expected)
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        same(example.integrated(engine, payload), expected)
    assert before == repr(payload)


def hand():
    setup = (2, (1, 1, 1), ((0, 5), (1, 5), (1, 2), (2, 4)),
             (b"10010111", b"00011111"),
             ((0, 5, 0, 2, 2), (1, 4, 1, 3, 2), (0, 4, 1, 1, 2),
              (1, 2, 0, 1, 0), (0, 6, 1, 1, 1)))
    frames = (
        ((), (), ()),
        (((0, 0),), (), ((0, b"11110011"),)),
        ((), ((3, 1),), ((0, b"01010101"),)),
        ((), (), ((0, b"11111111"), (1, b"11111111"))),
        ((), ((1, 6),), ((1, b"11111001"),)),
        ((), (), ((0, b"11111110"), (1, b"11111111"))),
        (((0, 1),), ((0, 7), (3, 5)), ((0, b"00111111"), (1, b"10001111"))),
    )
    # Three tickets tie for two places. The second frame keeps the same
    # winners but changes both the pick location and the tool start.
    expected = (
        ((0, 0, 0, 0, 1), (1, 2, 3, 1, 0)),
        ((0, 1, 1, 0, 4), (1, 2, 3, 1, 0)),
        ((2, 1, 1, 1, 0), (3, 1, 2, 0, 0)),
        (),
        ((2, 1, 1, 1, 5), (4, 1, 1, 1, 5)),
        ((3, 1, 2, 0, 7),),
        ((0, 0, 0, 0, 0), (1, 2, 3, 1, 1)),
    )
    assert oracle((setup, frames)) == expected
    compare((setup, frames), expected)
    compare((setup, frames[1:]), expected[1:])
    all_tickets = ((len(setup[-1]),) + setup[1:], frames)
    compare(all_tickets, oracle(all_tickets))


def tiny():
    # Enumerate every state of a small two-bin board at every legal limit.
    tickets = ((0, 2, 0, 2, 1), (0, 1, 0, 1, 1), (0, 3, 0, 3, 2))
    levels = (0, 2, 3)
    calendars = (b"00011111", b"01010101", b"11111111")
    states = product((0, 1), (0, 1), levels, levels, calendars)
    frames = tuple((((0, a), (1, b)), ((0, n), (1, m)), ((0, day),))
                   for a, b, n, m, day in states)
    for k in (1, 2, 3):
        setup = (k, (1, 1), ((0, 0), (1, 0)), (b"11111111",), tickets)
        for first in range(0, len(frames), 18):
            payload = (setup, frames[first:first + 18])
            compare(payload, oracle(payload))


def main():
    label = example.label()
    assert type(label) is str and label.isascii() and 1 <= len(label) <= 70
    assert all(c.isalnum() or c in " -" for c in label)
    hand()
    tiny()
    seen = set()
    for seed in (1, 2):
        cases = example.inputs(seed)
        assert type(cases) is dict and tuple(cases) == ("local", "turnover")
        assert cases == example.inputs(seed)
        for payload in cases.values():
            immutable(payload)
            assert payload not in seen
            seen.add(payload)
            assert 8 <= len(payload[1]) <= 32
            assert len(repr(payload).encode()) < 2**21
            compare(payload, oracle(payload))


if __name__ == "__main__":
    main()
