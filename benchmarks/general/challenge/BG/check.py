"""Run with python3 -B check.py /path/to/trial.py after reviewing the target."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from competitor import competitor


def exact(got, expected):
    if type(got) is not type(expected) or got != expected:
        raise AssertionError((got, expected))
    if type(expected) is tuple:
        for a, b in zip(got, expected):
            exact(a, b)


def verify(target, job):
    snapshot = repr(job)
    expected = target.direct(job)
    got = competitor(job)
    exact(got, expected)
    exact(target.strong(job), expected)
    exact(target.optimized(job), expected)
    if repr(job) != snapshot:
        raise AssertionError("input changed")
    return got, expected


def extra(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def item(tag):
        if tag == "fields":
            return 'a,,"\\ b'[pick(7)]
        if tag == "stock":
            return pick(19) - 10
        return (pick(256), pick(256), pick(256), (0, 1, 127, 128, 254, 255)[pick(6)])

    for tag, initial in (("fields", (True, True, 3, 7)),
                         ("stock", (11, 7)), ("pixel", (1, 240, 129))):
        yield tag, initial, (), ()
        requests = [(0, 0, (), True)]
        n = 0
        for i in range(160):
            at = (0, n, pick(n+1), n//2)[pick(4)]
            drop = pick(min(n-at, 7)+1)
            put = tuple(item(tag) for _ in range(pick(8)))
            requests.append((at, drop, put, pick(3) != 0))
            n += len(put) - drop
            if i % 10 == 0:
                requests.append((n, 0, (), True))
        requests.extend(((0, n, (), True), (0, 0, (item(tag),), False)))
        yield tag, initial, (), tuple(requests)

        # Alternate suffix entries, extend the same suffix by different
        # amounts between hits, then cut through the cached part.
        base = tuple(item(tag) for _ in range(57))
        changes = []
        n = len(base)
        pool = tuple(item(tag) for _ in range(4))
        for i in range(30):
            changes.append((2, 1, (pool[i % 4],), False))
            put = tuple(item(tag) for _ in range(i % 4))
            changes.append((n, 0, put, True))
            n += len(put)
        changes.extend(((15, 36, (), False), (3, 0, pool, True)))
        yield tag, initial, base, tuple(changes)

    # Distinct entering balances overflow the bounded memo. A hidden negative
    # edit then invalidates the shortcut for previously filled orders.
    yield ("stock", (0, 0), (0,) * 16 + (-37, 9, -4) * 8,
           tuple((0, 1, (x,), True) for x in range(32)))
    yield ("stock", (0, 0), (100, -97, 2),
           ((0, 0, (), True), (1, 0, (7,), False), (0, 0, (4,), True),
            (1, 1, (-20,), False), (3, 1, (), True), (0, 2, (), False)))
    yield ("fields", (False, False, 1, 0), tuple('a\\,b"c,"'),
           tuple((0, 0, tuple(x), True) for x in ('a', ',a', '"', 'b', '\\', '"')))


def main(path):
    spec = spec_from_file_location("review_target", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        cases = target.cases(seed)
        assert tuple(cases) == ("first", "second", "third", "adverse")
        for job in cases.values():
            saved.append(verify(target, job))
        for job in extra(seed):
            saved.append(verify(target, job))
    for got, expected in saved:
        exact(got, expected)
    print(len(saved), "jobs passed, including exact output types and saved replies.")


if __name__ == "__main__":
    main(argv[1])
