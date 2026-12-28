"""Pass the path of the rolling-window trial as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from workloads import cases, label, special


def reference(payload):
    _, orders, cuts, widths = payload
    rows = []
    for w in widths:
        answers = []
        for i in range(len(cuts) - w):
            largest = 0
            for p in range(cuts[i], cuts[i + w]):
                if orders[p] > largest:
                    largest = orders[p]
            answers.append(largest)
        rows.append(tuple(answers))
    return tuple(rows)


def check(payload, methods):
    assert type(payload) is tuple
    kind, orders, cuts, widths = payload
    assert type(kind) is str and kind == "peak"
    for seq in (orders, cuts, widths):
        assert type(seq) is tuple and all(type(v) is int and v >= 0 for v in seq)
    assert cuts[0] == 0 and cuts[-1] == len(orders)
    assert all(a <= b for a, b in zip(cuts, cuts[1:]))
    assert widths and all(1 <= w < len(cuts) for w in widths)
    expected = reference(payload)
    assert len(repr(payload)) < 1048576 and len(repr(expected)) < 1048576
    for fn in methods:
        answer = fn(payload)
        assert type(answer) is tuple and len(answer) == len(widths)
        for row in answer:
            assert type(row) is tuple and all(type(v) is int for v in row)
        assert answer == expected, (fn.__name__, payload, expected, answer)


def edges(methods):
    check(("peak", (), (0, 0, 0, 0), (2, 3, 2)), methods)
    check(("peak", (0, 9, 3, 9, 0), (0, 0, 0, 2, 5, 5, 5), (4, 6, 5)), methods)
    check(("peak", tuple(range(24, 0, -1)), tuple(range(25)), (6, 1, 5, 6)), methods)
    check(("peak", (7, 3, 8, 5), (0, 1, 1, 1, 4), (4,)), methods)
    for n in range(1, 5):
        for bins in product(((), (0,), (8,), (2, 8)), repeat=n):
            orders = []
            cuts = [0]
            for batch in bins:
                orders.extend(batch)
                cuts.append(len(orders))
            data = tuple(orders)
            offsets = tuple(cuts)
            check(("peak", data, offsets, tuple(range(n, 0, -1))), methods)
            check(("peak", data, offsets, (n // 2 + 1, n, n // 2 + 1)), methods)


def main(path):
    spec = spec_from_file_location("rolling_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    methods = (special, trial.direct, trial.strong, trial.optimized)
    names = label()
    assert type(names) is tuple and len(set(names)) == len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, payload in jobs.items():
            check(payload, methods)
            if previous is not None:
                assert payload[1] != previous[name][1] and payload[2] != previous[name][2]
            _, orders, cuts, widths = payload
            assert all(cuts[i] == cuts[i + 1] for i in range(6, len(cuts) - 1, 7))
            print(seed, name, len(orders), sum(len(cuts) - w for w in widths), len(repr(payload)))
        previous = jobs
    edges(methods)
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1])
