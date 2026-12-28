"""Compare ordered capacity plans with a minute-by-minute reference."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from workloads import cases, label, special


def reference(payload):
    _, (waiting, capacity), schedule = payload
    changes = []
    charge = 0
    for batches, minutes in schedule:
        for _ in range(minutes):
            old = capacity
            step = int(waiting >= 20) - int(waiting <= 8)
            capacity = min(7, max(0, capacity + step))
            if old != capacity:
                changes.append(capacity)
            waiting = max(0, waiting + batches - capacity)
            charge += capacity ** 2
    return (waiting, capacity), charge, bytes(changes)


def compare(target, payload):
    expected = reference(payload)
    for method in (special, target.direct, target.strong, target.optimized):
        answer = method(payload)
        assert type(answer) is tuple and len(answer) == 3
        state, charge, changes = answer
        assert type(state) is tuple and len(state) == 2
        assert all(type(x) is int for x in state)
        assert type(charge) is int and type(changes) is bytes
        assert answer == expected, (method.__name__, payload, answer, expected)
    return expected


def edges():
    yield "tank", (0, 0), ()
    yield "tank", (19, 0), ((1, 1), (0, 0), (0, 1))
    yield "tank", (9, 1), ((0, 1), (4, 1))
    yield "tank", (20, 7), ((7, 96), (4, 4), (6, 3))
    yield "tank", (0, 7), ((0, 10), (7, 97), (0, 127))
    yield "tank", (14, 3), ((3, 95), (3, 96), (3, 97))
    yield "tank", (0, 0), ((4, 769), (0, 360), (6, 801))
    for queued in (0, 7, 8, 9, 11, 18, 19, 20, 21, 42):
        for workers in range(8):
            for rate in range(8):
                yield "tank", (queued, workers), ((rate, 17), (7-rate, 11))


def main(path):
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    spec = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    names = label()
    assert type(names) is tuple and len(set(names)) == len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    first = cases(1)
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            if seed == 2:
                assert job != first[name]
            op, initial, schedule = job
            assert op == "tank" and type(initial) is type(schedule) is tuple
            assert len(repr(job)) < 1048576
            assert sum(n for _, n in schedule) == 1440
            assert all(type(a) is type(n) is int and 0 <= a <= 7 and n > 0
                       for a, n in schedule)
            answer = compare(target, job)
            # The forecast must not depend on the grouping of constant rates.
            split = tuple((a, part) for a, n in schedule for part in (n//2, n-n//2))
            assert compare(target, (op, initial, split)) == answer
            print(seed, name, len(schedule), "runs,", len(answer[2]), "changes")
    count = 0
    for payload in edges():
        compare(target, payload)
        count += 1
    print(count, "edge cases passed")


if __name__ == "__main__":
    main(argv[1])
