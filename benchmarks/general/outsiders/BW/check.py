"""Pass the reviewed trial.py path as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from workloads import cases, label, special


def verify(target, payload):
    kind, rooms, events = payload
    assert type(payload) is tuple and kind == "stations"
    assert type(rooms) is type(events) is tuple
    assert all(type(r) is int and 0 <= r < 1 << 256 for r in rooms)
    assert all(type(e) is tuple and len(e) == 2 and type(e[0]) is type(e[1]) is int
               and 0 <= e[1] < 1 << 256 for e in events)
    assert len(repr(payload)) < 1048576
    expected = tuple(any((room | need) == room for room in rooms)
                     for _, need in events)
    for method in (target.direct, target.strong, target.optimized, special):
        result = method(payload)
        assert type(result) is tuple and all(type(v) is bool for v in result)
        assert result == expected, method.__name__
    return expected


def edges():
    yield (), ()
    yield (), ((0, 0), (1, 3))
    yield (0,), ((1, 0), (1, 1), (1, 0))
    # Both days available somewhere, but the workshop needs a single room.
    a, b = 15 << 3, 15 << 67
    yield (a, b), ((4, a), (4, a | b), (4, b), (4, 0))
    # Bits next to a room boundary cannot be borrowed by the other room.
    high = 1 << 255
    yield (high, 1), ((0, high | 1), (0, high), (1, 3 << 254), (1, 1))
    full = (1 << 256) - 1
    yield (full ^ high, full ^ 1), ((2, full), (2, full >> 1), (2, full ^ 1))
    yield (full,), ((3, full), (3, high))
    # Distinct sources, then repeated searches with changing outcomes.
    yield (5, 10), tuple((i if i < 60 else 7, i % 16) for i in range(90))


def main(path):
    spec = spec_from_file_location("room_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    names = label()
    assert type(names) is tuple and len(set(names)) == len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and list(jobs) == ["ordinary", "adverse"]
        assert jobs == cases(seed)
        assert jobs["ordinary"][1] == jobs["adverse"][1]
        for name, payload in jobs.items():
            _, rooms, events = payload
            assert len(rooms) == 32 and len(events) == 288
            if previous:
                assert previous[name][1] != rooms and previous[name][2] != events
            for _, need in events:
                assert 0 < need < 1 << 160
                days = [(need >> (32 * d)) & 0xffffffff for d in range(5)]
                occupied = [x for x in days if x]
                assert len(occupied) == (1 if name == "ordinary" else 2)
                assert all(bin(x)[2:].count("01") == 0 for x in occupied)
            expected = verify(target, payload)
            print(seed, name, sum(expected), "accepted of", len(expected))
        previous = jobs
    for rooms, events in edges():
        verify(target, ("stations", rooms, events))
    print("Complete Boolean replies agree.")


if __name__ == "__main__":
    main(argv[1])
