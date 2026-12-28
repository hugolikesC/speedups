"""Check the complete plans against a separately loaded trial file."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from workloads import cases, label, special


def exact(left, right):
    if type(left) is not type(right):
        raise AssertionError((type(left), type(right)))
    if type(right) is tuple:
        if len(left) != len(right):
            raise AssertionError((len(left), len(right)))
        for a, b in zip(left, right):
            exact(a, b)
    elif left != right:
        raise AssertionError((left, right))


def oracle(rows, load):
    used = load
    result = []
    for index, (size, cap) in enumerate(rows):
        if size <= cap - used:
            used += size
            result.append((index, used - load))
    return tuple(result)


def main(path):
    spec = spec_from_file_location("trial_under_test", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []

    def check(payload):
        tag, rows, loads = payload
        assert tag == "admit" and type(rows) is type(loads) is tuple
        assert all(type(row) is tuple and len(row) == 2 for row in rows)
        assert all(type(v) is int and 0 <= v < 1 << 256 for v in loads)
        assert all(type(d) is type(c) is int and d > 0 for d, c in rows)
        want = tuple(oracle(rows, x) for x in loads)
        for fn in (target.direct, target.strong, target.optimized, special):
            got = fn(payload)
            exact(got, want)
            saved.append((got, want))
        assert len(repr(payload)) < 1048576 and len(repr(want)) < 1048576
        return want

    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    previous = {}
    for seed in (1, 2):
        batch = cases(seed)
        assert tuple(batch) == ("ordinary", "adverse")
        assert batch == cases(seed)
        for name, payload in batch.items():
            assert previous.get(name) != payload
            previous[name] = payload
            answer = check(payload)
            print(seed, name, len(payload[1]), "records", len(answer), "requests")

    check(("admit", (), (0, 2, 0)))
    check(("admit", ((2, 5),), ()))
    assert check(("admit", ((6, 10), (8, 9), (2, 12)), (4, 5, 4))) == (
        ((0, 6), (2, 8)), ((2, 2),), ((0, 6), (2, 8)))
    check(("admit", ((17, 2), (3, 4), (1, 1)), (0, 1, 2, 3, 1, 0, 2**256 - 1)))
    # Nonzero common residue, irregular sizes, repeated queries and nonmonotone caps.
    for rows in (((4, 13), (8, 9), (4, 21), (8, 25), (4, 13)),
                 ((3, 19), (7, 4), (2, 12), (9, 42), (1, 15)),
                 ((1, 40),) * 32):
        forward = tuple(range(51))
        check(("admit", rows, forward + forward[::-1]))
    for got, want in reversed(saved):
        exact(got, want)
    print("ok")


if __name__ == "__main__":
    main(argv[1])
