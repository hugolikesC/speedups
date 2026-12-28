"""Pass the inspected trial.py file path as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from workloads import cases, label, special


def reference(job):
    tag, catalog, batches = job
    out = []
    for row in batches:
        values = []
        for code in row:
            record = catalog[code]
            if tag == "notices":
                value = " ".join(record)
            elif tag == "rgb":
                value = "".join(format(x, "02x") for x in record)
            else:
                value = 0
                for weight in record:
                    value += weight
            values.append(value)
        out.append(tuple(values))
    return tuple(out)


def exact(got, expected):
    assert type(got) is tuple and got == expected
    for actual, target in zip(got, expected):
        assert type(actual) is tuple
        assert all(type(x) is type(y) for x, y in zip(actual, target))


def jobs():
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    for seed in (1, 2):
        generated = cases(seed)
        assert type(generated) is dict and tuple(generated) == ("ordinary", "adverse")
        assert generated == cases(seed)
        for key, job in generated.items():
            assert type(job) is tuple
            tag, catalog, batches = job
            assert type(tag) is str and tag == "notices"
            assert type(catalog) is type(batches) is tuple and len(batches) == 128
            assert all(type(r) is tuple and all(type(s) is str and s.isascii() for s in r)
                       for r in catalog)
            banks = len(catalog) // 24
            assert 8 <= banks <= 10
            for row in batches:
                assert type(row) is tuple
                assert all(type(x) is int and 0 <= x < len(catalog) for x in row)
                tests = [x // 4 for x in row]
                if key == "ordinary":
                    assert len(row) in (4 * banks, 6 * banks)
                    assert tests == list(range(len(row)))
                else:
                    assert len({t // banks for t in tests}) == 1
                    assert 1 <= len(set(tests)) <= 5
                    assert all(b - a in (0, 1) for a, b in zip(tests, tests[1:]))
                    for test in set(tests):
                        attempts = [x % 4 for x in row if x // 4 == test]
                        assert 1 <= len(attempts) <= 3 and 0 not in attempts[:-1]
                        assert attempts[-1] == 0 or len(attempts) == 3
            yield job
    for key in ("ordinary", "adverse"):
        assert cases(1)[key] != cases(2)[key]

    rows = ((), (1,), (0,) * 5, (0, 1, 0, 0, 0), (0, 1, 0, 0, 0), (1, 0, 1), ())
    yield "notices", (("Test", "passed"), ("Test", "failed")), rows
    yield "notices", (("New", "head"), ("Retry", "now")), rows
    yield "notices", (("Ready",), ("Ready",)), rows
    yield "kits", ((2, 3, 5), (10, 8)), rows
    yield "rgb", (b"\x00\xff\x10", b"\x10\x08\x99"), rows
    yield "notices", (("Ready",),), ()


def main(path):
    spec = spec_from_file_location("subject", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for job in jobs():
        expected = reference(job)
        assert len(repr(job)) < 1 << 20 and len(repr(expected)) < 1 << 20
        for method in (target.direct, target.strong, target.optimized, special):
            got = method(job)
            exact(got, expected)
            saved.append((got, expected))
    for got, expected in saved:
        exact(got, expected)
    print(len(saved), "complete ordered results passed, including retained answers.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the inspected trial.py file path")
    main(sys.argv[1])
