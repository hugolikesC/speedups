"""Run with the path to the reference trial.py as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from competitor import competitor


def verify(target, payload):
    before = repr(payload)
    expected = target.direct(payload)
    got = competitor(payload)
    assert type(got) is tuple and len(got) == len(payload[3])
    assert all(type(value) is bool for value in got)
    assert got == expected, (payload, got, expected)
    assert repr(payload) == before
    return got, expected


def examples():
    yield "schedule", (1,), (), ((0, 3),)
    yield "schedule", (), ((),), ()
    yield "schedule", (2, 3), ((), ((1, 1, 2),)), ((1, 7), (0, 3))
    # Both failures and successes depend on direction, waits and repeated jobs.
    yield ("schedule", (3, 1, 2),
           (((0, 0, 3), (2, 5, 8), (0, 2, 9)), ((1, 2, 2), (2, 1, 3))),
           ((2, 2), (0, 2), (2, 3), (0, 1), (0, 0), (1, 0), (0, 7),
            (2, 1), (2, 1), (1, 4), (0, 0)))
    for alphabet in (0, 1, 2, 3):
        words = (b"", bytes(range(alphabet)), bytes(reversed(range(alphabet))) * 3)
        columns = tuple(i + offset for i in range(alphabet) for offset in (0, 16))
        edits = [(15, 1)]
        for code in range(1 << len(columns)):
            edits.extend((k, (code >> j) & 1) for j, k in enumerate(columns))
        yield "automaton", (0,) * 32, words, tuple(edits)
    yield ("automaton", (0,) * 64, (b"\x00\x01", b"\x02\x03", b""),
           ((17, 1), (0, 1), (33, 3), (0, 2), (0, 3), (2, 1), (19, 1), (49, 1)))
    # Shared points, reversed winding, repeated vertices, a crossing at x=0
    # and both orientations of the initial sparse edge index.
    rings = ((0, 1, 2, 3, 0), (4, 2, 1, 0), (1, 2, 2, 1), (0,), (3, 4))
    for scale in (-1, 1):
        cells = tuple((scale * x, y) for x, y in ((2, 0), (2, 3), (4, -1), (-2, -2), (1, -1)))
        yield ("coverage", cells, rings,
               ((2, cells[2]), (3, (0, 1)), (4, (-scale, 0)), (0, (0, 0)),
                (1, (-3, 2)), (2, (-2, -3)), (3, cells[3]), (0, cells[0])))


def generated(seed):
    r = Random(seed)
    choose = r.randrange
    for _ in range(36):
        states = r.choice((1, 2, 2, 3, 9))
        size = 16 * states
        alphabet = choose(1, 17)
        table = tuple(choose(states) for _ in range(size))
        words = tuple(bytes(choose(alphabet) for _ in range(choose(22)))
                      for _ in range(choose(1, 7)))
        edits = tuple((16 * choose(states) + choose(alphabet), choose(states)) for _ in range(45))
        yield "automaton", table, words, edits

        n = choose(1, 14)
        times = tuple(choose(8) for _ in range(n))
        plans = tuple(tuple((choose(n), choose(8), choose(18)) for _ in range(choose(1, 8)))
                      for _ in range(choose(1, 6)))
        yield "schedule", times, plans, tuple((choose(n), choose(8)) for _ in range(45))

        def point():
            return choose(-5, 6), choose(-4, 5)

        points = tuple(point() for _ in range(n))
        rings = tuple(tuple(choose(n) for _ in range(choose(1, 12))) for _ in range(choose(1, 5)))
        yield "coverage", points, rings, tuple((choose(n), point()) for _ in range(45))


def main(path):
    spec = spec_from_file_location("evaluated_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        jobs = target.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for payload in jobs.values():
            ans, expected = verify(target, payload)
            assert ans == target.strong(payload) == target.optimized(payload)
            saved.append((ans, expected))
        for payload in generated(seed):
            verify(target, payload)
    for payload in examples():
        verify(target, payload)
    assert all(answer == expected for answer, expected in saved)
    print("All reference jobs, generated inputs, corner cases and saved answers passed.")


if __name__ == "__main__":
    main(argv[1])
