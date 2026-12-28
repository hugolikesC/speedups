"""Run with python3 -B check.py /path/to/trial.py."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from competitor import competitor


def exact(got, want):
    if type(got) is not type(want):
        raise AssertionError((type(got), type(want)))
    if type(want) is tuple:
        if len(got) != len(want):
            raise AssertionError((len(got), len(want)))
        for a, b in zip(got, want):
            exact(a, b)
    elif got != want:
        raise AssertionError((got, want))


def extra(kind):
    rows = ((0, 1, 2), (0, 1, 2), (2, 2, 2), (1, 2, 0), (4, 3, 5),
            (5, 0, 3), (4, 6, 5), (3, 5, 7), (7, 6, 7), (8, 8, 9))
    if kind == "path":
        a = tuple("old-" + str(i) for i in range(10))
        b = tuple("new-" + str(i) for i in range(10))
    elif kind == "price":
        a = (1, 5000, 10000, 125, 2500, 5000, 0, 1, 9999, 1)
        b = (3, 0, 5000, 9999, 10000, 0, 5000, 10000, 5, 10000)
    else:
        a = tuple((1 << 48) - 1 - (1 << i) for i in range(10))
        b = tuple((3 << (46 - i)) | (3 << i) for i in range(10))

    def frame(mask):
        return tuple((b if mask & (1 << i) else a)[i] for i in range(10)) + (None,)

    base = frame(0)
    yield kind, (), ()
    yield kind, (), ((), ())
    yield kind, (), (a, b, a)
    yield kind, rows, ()
    yield kind, rows, (base,)
    yield kind, rows, (base, base, base[:-1] + ("unused",), frame(3), base)
    yield kind, ((0, 0, 0),) * 12, (base, frame(1), frame(1), base)
    # Every edit subset of eight fields, always returning to the same base.
    yield kind, rows, tuple(s for mask in range(256) for s in (base, frame(mask)))
    yield kind, rows, (base, frame(3), frame(1023), frame(1022), base, frame(2))


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []

    def verify(payload):
        expected = target.direct(payload)
        exact(target.strong(payload), expected)
        exact(target.optimized(payload), expected)
        actual = competitor(payload)
        exact(actual, expected)
        saved.append((actual, expected))

    for seed in (1, 2):
        items = target.cases(seed)
        assert tuple(items) == ("first", "second", "third", "adverse")
        for payload in items.values():
            verify(payload)
    for kind in ("openings", "price", "path"):
        for payload in extra(kind):
            verify(payload)
    for actual, expected in reversed(saved):
        exact(actual, expected)
    print("All ordered values, exact types and saved replies matched.")


if __name__ == "__main__":
    main(argv[1])
