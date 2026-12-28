"""Run python3 -B check.py path/to/trial.py on the reviewed module."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from workloads import cases, label, special


def reference(rows):
    clear = []
    for _, (left, right), runs in rows:
        ink = set()
        for start, end in runs:
            ink.update(range(start, end))
        clear.append(ink.isdisjoint(range(left, right)))
    return tuple(clear)


def compare(module, payload):
    kind, rows = payload
    assert kind == "meeting" and type(rows) is tuple
    for row in rows:
        assert type(row) is tuple and len(row) == 3
        group, span, runs = row
        assert type(group) is int and type(runs) is tuple
        for interval in (span,) + runs:
            assert type(interval) is tuple and len(interval) == 2
            assert all(type(x) is int for x in interval)
            assert 0 <= interval[0] < interval[1] <= 1024
        assert all(a[1] < b[0] for a, b in zip(runs, runs[1:]))
    expected = reference(rows)
    saved = []
    for method in (module.direct, module.strong, module.optimized, special):
        actual = method(payload)
        assert type(actual) is tuple and all(type(x) is bool for x in actual)
        assert actual == expected, method.__name__
        saved.append((actual, expected))
    return saved


def tiny_rows():
    # Every binary mask and every nonempty horizontal span of five pixels.
    for mask in range(32):
        runs = []
        for x in range(5):
            if mask & (1 << x):
                if runs and runs[-1][1] == x:
                    runs[-1] = (runs[-1][0], x + 1)
                else:
                    runs.append((x, x + 1))
        for left in range(5):
            for right in range(left + 1, 6):
                yield (mask, (left, right), tuple(runs))


def main(path):
    spec = spec_from_file_location("interval_trial", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    labels = label()
    assert type(labels) is tuple and len(labels) == 2 and len(set(labels)) == 2
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    saved = []
    previous = None
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data == cases(seed)
        assert tuple(row[:2] for row in data["ordinary"][1]) == tuple(
            row[:2] for row in data["adverse"][1])
        for name, payload in data.items():
            assert type(payload) is tuple and len(payload) == 2
            if previous is not None:
                assert previous[name] != payload
            size = len(repr(payload))
            assert size < 2**20
            rows = payload[1]
            assert len(rows) == 144
            results = compare(module, payload)
            saved.extend(results)
            clear = sum(results[0][0])
            assert 0 < clear < len(rows)
            print(seed, name, "runs", sum(len(row[2]) for row in rows),
                  "clear", clear, "of", len(rows), "repr", size)
        assert data == cases(seed)
        previous = data

    small = tuple(tiny_rows())
    boundary = ((0, (0, 1), ()), (8, (2, 5), ((0, 2), (5, 6))),
                (0, (1, 4), ((0, 1024),)), (8, (1023, 1024), ((1023, 1024),)))
    for rows in ((), boundary, small, small[::-1]):
        saved.extend(compare(module, ("meeting", rows)))
    assert all(got == expected for got, expected in saved)
    print("All comparisons passed, including", len(small), "tiny rows in both orders")


if __name__ == "__main__":
    main(argv[1])
