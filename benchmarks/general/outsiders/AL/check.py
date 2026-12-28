"""Pass the path to the reviewed trial.py as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from workloads import cases, label, special


def check(target, payload):
    assert type(payload) is tuple and len(repr(payload)) < 2**20
    tag, days, plans = payload
    assert tag == "floor" and type(days) is tuple and days and days[0]
    assert all(type(day) is bytes and len(day) == len(days[0])
               and set(day) <= {35, 46} for day in days)
    assert type(plans) is tuple
    free = {(x, y) for y, day in enumerate(days)
            for x, slot in enumerate(day) if slot == 46}
    expected = []
    for plan in plans:
        assert type(plan) is tuple and plan
        assert all(type(cell) is tuple and len(cell) == 2
                   and all(type(i) is int for i in cell) for cell in plan)
        assert tuple(map(min, zip(*plan))) == (0, 0)
        # Out-of-bounds points are absent from the free-slot set.
        count = sum(all((x + dx, y + dy) in free for dx, dy in plan)
                    for y in range(len(days)) for x in range(len(days[0])))
        expected.append(count)
    expected = tuple(expected)
    assert len(repr(expected)) < 2**20
    for fn in (target.direct, target.strong, target.optimized, special):
        answer = fn(payload)
        assert type(answer) is tuple and all(type(n) is int for n in answer)
        assert answer == expected, (fn.__name__, payload, answer, expected)
    return answer, expected


def edges(target):
    single = ((0, 0),)
    pair = ((0, 0), (1, 0))
    plans = (single, pair, ((0, 1), (1, 0)), ((2, 0), (0, 0), (1, 0)),
             ((0, 0), (0, 1), (1, 1)), ((0, 0), (3, 0)), ((0, 2), (1, 0)), pair)
    for slots in product(b".#", repeat=6):
        check(target, ("floor", (bytes(slots[:3]), bytes(slots[3:])), plans))
    check(target, ("floor", (b".",), ()))
    check(target, ("floor", (b".",), plans))
    # Closing and opening slots are consecutive in storage, never in a session.
    assert check(target, ("floor", (b"##.", b".##"), (pair,)))[0] == (0,)
    assert check(target, ("floor", (b"....",), (pair, single, pair)))[0] == (3, 4, 3)
    assert check(target, ("floor", (b"#.", b".#"), (((1, 0), (0, 1)),)))[0] == (1,)


def main():
    spec = spec_from_file_location("calendar_target", sys.argv[1])
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    names = label()
    assert type(names) is tuple and len(names) == 2 and names[0] != names[1]
    assert all(type(t) is str and t.isascii() and 0 < len(t) <= 80 for t in names)
    previous = None
    saved = []
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data == cases(seed)
        for key, job in data.items():
            assert previous is None or job != previous[key]
            saved.append(check(target, job))
            print(seed, key, saved[-1][0])
        previous = data
    edges(target)
    assert all(actual == expected for actual, expected in saved)
    print("All complete counts, types and order checks passed.")


if __name__ == "__main__":
    main()
