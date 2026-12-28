"""Run python3 -B check.py /path/to/trial.py after reviewing that module."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from workloads import cases, label, special


def _line(values):
    assert type(values) is tuple and len(values) > 0 and len(values) % 2 == 0
    assert all(type(x) is int for x in values)
    assert all(a < b for a, b in zip(values, values[1:]))


def _oracle(payload):
    assert type(payload) is tuple and len(payload) == 3
    kind, initial, edits = payload
    assert type(kind) is str and kind == "audio"
    assert type(initial) is tuple and type(edits) is tuple
    assert len(repr(payload)) < 1024 ** 2
    for line in initial:
        _line(line)
    current = list(initial)

    def fits():
        return all(-32768 <= x <= 32767 for line in current for x in line)

    result = [fits()]
    for change in edits:
        assert type(change) is tuple and len(change) == 2
        i, line = change
        assert type(i) is int and 0 <= i < len(initial)
        _line(line)
        current[i] = line
        result.append(fits())
    return tuple(result)


def _check(target, payload):
    expected = _oracle(payload)
    for fn in (target.direct, target.strong, target.optimized, special):
        actual = fn(payload)
        assert type(actual) is tuple and all(type(x) is bool for x in actual)
        assert actual == expected, (fn.__name__, payload, actual, expected)
    return expected


def main(path):
    spec = spec_from_file_location("tested_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(s) is str and s.isascii() and 1 <= len(s) <= 80 for s in names)
    saved = []
    first = cases(1)
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, payload in jobs.items():
            if seed == 2:
                assert payload != first[name]
            expected = _check(target, payload)
            saved.append((special(payload), expected))
            print(seed, name, "lines, edits, ready replies, total replies",
                  len(payload[1]), len(payload[2]), sum(expected), len(expected))

    exact, low, high = (-32768, 32767), (-32769, 7), (8, 32768)
    both = (-40000, -2, 2, 40000)
    for rows, edits in (
        ((), ()),
        ((exact,), ()),
        ((low,), ((0, high), (0, both), (0, exact), (0, exact))),
        ((low, high), ((1, exact), (1, low), (0, exact), (1, exact))),
        ((exact, exact, exact), ((2, both), (0, low), (1, high), (0, exact),
                                (2, exact), (1, exact), (2, low))),
        ((both, high, low), ()),
    ):
        _check(target, ("audio", rows, edits))
    assert all(old == expected for old, expected in saved)
    print("ok")


if __name__ == "__main__":
    main(argv[1])
