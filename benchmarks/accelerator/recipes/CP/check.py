"""Check library service orders across all required accelerator modes."""

import re

import example
from speedups.accelerator import Accelerator


def plain(value):
    if type(value) is tuple:
        return all(plain(part) for part in value)
    return type(value) is int


def validate(payload):
    assert plain(payload) and len(repr(payload).encode("ascii")) < 2 * 1024**2
    (k, desks, orders), frames = payload
    assert desks and 1 <= k <= len(orders)
    assert 8 <= len(frames) <= 32
    for desk in desks:
        assert len(desk) == 5 and desk[0] > 0 and min(desk) >= 0
    for site, service, units, due in orders:
        assert 0 <= site < len(desks) and 0 <= service < 3 and units > 0 and due >= 0
    for changes in frames:
        assert len({(site, col) for site, col, _ in changes}) == len(changes)
        for site, col, value in changes:
            assert 0 <= site < len(desks) and 0 <= col < 5
            assert value > 0 if col == 0 else value >= 0


def reference(payload):
    (k, desks, orders), frames = payload
    state = [list(row) for row in desks]
    output = []
    ties = 0
    for edits in frames:
        for site, column, value in edits:
            state[site][column] = value
        rows = []
        for i, (site, service, units, due) in enumerate(orders):
            staff, returns, labels, books, kits = state[site]
            crew = -(-returns // staff)
            if service == 0:
                ready = -2 * (-labels // 12)
                work = -2 * (-units // 12)
            elif service == 1:
                ready, work = 2 * books, 2 * units
            else:
                ready, work = 5 * kits, 5 * units
            finish = max(ready, crew) + work
            rows.append((i, finish, -((due - finish) // 10)))
        rows.sort(key=lambda row: (-row[2], row[0]))
        if k < len(rows) and rows[k - 1][2] == rows[k][2]:
            ties += 1
        output.append(tuple(rows[:k]))
    return tuple(output), ties


def compare(payload, engines, hand=None):
    validate(payload)
    expected, ties = reference(payload)
    if hand is not None:
        assert expected == hand
    saved = [example.direct(payload)]
    for engine in engines:
        saved.append(example.integrated(engine, payload))
    for reply in saved:
        assert plain(reply) and reply == expected
        assert len(repr(reply).encode("ascii")) < 1024**2
    return ties, sum(a != b for a, b in zip(expected, expected[1:]))


def small(engines):
    desks = ((2, 6, 12, 1, 0), (1, 4, 0, 1, 0))
    orders = ((0, 0, 12, 5), (0, 1, 2, 5), (1, 2, 1, 10), (0, 2, 1, 10))
    frames = (
        (), ((0, 3, 2),), ((1, 4, 2),), ((0, 2, 61),),
        ((0, 0, 1), (0, 1, 19)), ((0, 2, 49),),
        ((0, 1, 1), (0, 3, 0)), (),
    )
    hand = (
        ((1, 7, 1), (0, 5, 0)),
        ((1, 8, 1), (0, 5, 0)),
        ((1, 8, 1), (2, 15, 1)),
        ((0, 14, 1), (1, 8, 1)),
        ((0, 21, 2), (1, 23, 2)),
        ((0, 21, 2), (1, 23, 2)),
        ((0, 12, 1), (2, 15, 1)),
        ((0, 12, 1), (2, 15, 1)),
    )
    compare(((2, desks, orders), frames), engines, hand)
    # Rank all orders and exercise a nonempty first edit batch.
    compare(((4, desks, orders), frames[1:] + frames[:1]), engines)


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", name)
    engines = (
        Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
        Accelerator(strategy="reuse", capacity=3, verify=True),
    )
    small(engines)
    previous = {}
    for seed in (1, 2):
        jobs = example.inputs(seed)
        assert type(jobs) is dict and tuple(jobs) == ("local", "turnover")
        assert jobs == example.inputs(seed) and jobs["local"] != jobs["turnover"]
        for kind, payload in jobs.items():
            assert previous.get(kind) != payload
            previous[kind] = payload
            ties, changes = compare(payload, engines)
            assert ties > 0 and changes > 0
            print(seed, kind, len(payload[0][2]), "orders,", len(payload[1]),
                  "frames,", ties, "ties at cutoff,", changes, "changed displays,",
                  len(repr(payload)), "input bytes")
        assert jobs == example.inputs(seed)
    print("PASS including exact nested types, hand answers and all four modes")


if __name__ == "__main__":
    main()
