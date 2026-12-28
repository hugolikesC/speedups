"""Full-reply differential checks for the bulk edit implementations."""

import importlib.util
import sys
from random import Random

from improved import improved, _prepare, _packed, _replay


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify(label, result, want):
    if type(result) is not tuple or len(result) != len(want):
        raise AssertionError((label, "wrong output type or length"))
    for i, (x, y) in enumerate(zip(result, want)):
        if type(x) is not type(y) or x != y:
            raise AssertionError((label, i, type(x), x, type(y), y))


def describe(label, job, want):
    # A separate replay for accounting. No instrumentation in improved().
    kind, initial, steps = job
    covered = set()
    dependent = direct = 0
    for lo, hi, old, _, _ in reversed(steps):
        direct += hi - lo
        if old:
            dependent += sum(i not in covered for i in range(lo, hi))
        else:
            covered.update(range(lo, hi))
    out, jobs = _prepare(*job)
    packed = visits = lanes = fields = scalar = 0
    for positions, offset, rows, dense in reversed(jobs):
        count = sum(b - a for a, b, _, _, _ in rows)
        if dense and kind != 'format' and _packed(kind, out, positions, offset, rows):
            packed += len(rows)
            visits += count
            lanes += len(positions)
            fields += len(rows) * len(positions)
        else:
            scalar += count
            _replay(kind, out, [(positions, offset, rows, False)])
    verify((label, "accounting"), tuple(out), want)
    print(label, "direct", direct, "bases", len(covered), "paired", dependent - visits - scalar,
          "packed rows", packed, "covered updates", visits, "gathered", lanes,
          "packed fields", fields, "other deferred updates", scalar)


def edge_cases():
    for kind, value, args in (('quotes', -9, (False, 750, -6)),
                              ('paint', 173, (0, 400, 0)),
                              ('format', 'é', (False, '(', ')'))):
        yield kind, (), ((0, 0, *args),)
        yield kind, (value,), ()
        yield kind, (value,), ((0, 0, *args), (0, 1, *args), (1, 1, *args))

    yield 'format', ('', 'x', 'π', '📎', '\x00', 'a'), (
        (0, 6, False, '<', '>'), (1, 5, True, '[', ']'),
        (0, 1, False, '', ''), (5, 6, False, 'a', 'b'))
    yield 'format', ('x',) * 40, tuple(
        (0, 40, True, str(i) + '<', '>' + str(i)) for i in range(40)
    ) + ((10, 13, False, '', ''), (16, 17, False, '_', ''))
    yield 'quotes', (-999, -250, 0, 500, 1000, 10**70), (
        (0, 6, False, -10**8, -2000), (1, 5, True, 0, 17),
        (0, 1, False, 500, -400), (5, 6, False, -500, 199))

    # Every residue modulo 1000 and prices just below the packed bound.
    prices = tuple(range(1000)) + tuple(range(2**19 - 32, 2**19))
    n = len(prices)
    rows = tuple((j, n - j, True, u, 0)
                 for j, u in enumerate((999, 997, 500, 1, 875, 333, 750, 1000)))
    yield 'quotes', prices, rows
    # The last operation violates a packed bound after earlier work.
    yield 'quotes', prices, rows + ((0, n, True, 1201, 10**25),)
    yield 'quotes', prices, rows + ((1, n, True, 899, -1),)
    yield 'quotes', (2**19,) * 100, ((0, 100, True, 1010, 1),) * 9
    yield 'quotes', tuple(range(120)), (
        (0, 120, True, 900, 0), (2, 5, False, 0, 5),
        (0, 1, True, 990, 0), (119, 120, True, 999, 0),
        (0, 1, True, 777, 7), (7, 100, False, 900, 33))

    # Descending and increasing ramps with holes and absolute coordinates.
    pixels = tuple(range(256))
    layers = tuple((i, 256 - i, (i * 19) % 256 + 1,
                    65535 if i % 2 else 0, -257 if i % 2 else 257)
                   for i in range(14))
    yield 'paint', pixels, layers + tuple((j, j + 1, 0, 700, 0) for j in range(9, 250, 19))
    yield 'paint', pixels, layers + ((0, 256, 256, 65535, 0),)
    yield 'paint', pixels, layers + ((0, 256, 100, -1024, 512),)
    yield 'paint', (255,) * 65600, tuple(
        (65536, 65599, 255, -65536 * 512 + i, 512) for i in range(8))

    # Prefix retirement, then a short prefix slide.
    for start in (0, 1):
        yield 'quotes', tuple(range(512)), tuple(
            (i, i + 1, False, 1200, 1) for i in reversed(range(start, 512)))
    # A hostile order forces repeated shifts near the middle of the list.
    remaining = list(range(512))
    order = [remaining.pop(len(remaining) // 2) for _ in range(512)]
    yield 'quotes', tuple(range(512)), tuple(
        (i, i + 1, False, 1100, i) for i in reversed(order))


def random_cases(seed):
    rng = Random(seed)
    for kind in ('paint', 'quotes', 'format'):
        for case in range(30):
            n = rng.randrange(1, 100)
            if kind == 'format':
                initial = tuple(str(i) for i in range(n))
            elif kind == 'paint':
                initial = tuple(rng.randrange(256) for _ in range(n))
            else:
                initial = tuple(rng.randrange(40000) for _ in range(n))
            steps = []
            for i in range(34):
                if case % 3 == 0:
                    lo, hi = rng.randrange(n // 4 + 1), n - rng.randrange(n // 4 + 1)
                else:
                    lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
                if steps and i % 5 == 1:
                    lo, hi = steps[-1][:2]
                old = rng.randrange(12 if case % 3 == 0 else 3) != 0
                if kind == 'paint':
                    old = rng.randrange(1, 257) if old else 0
                    start, end = rng.randrange(65536), rng.randrange(65536)
                    v = (end - start) // max(hi - lo, 1)
                    u = start - v * lo
                elif kind == 'quotes':
                    u, v = rng.randrange(700, 1301), rng.randrange(150)
                else:
                    u, v = rng.choice(('[', 'α', '', '<')), rng.choice((']', '', 'β'))
                steps.append((lo, hi, old, u, v))
            yield kind, initial, tuple(steps)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("expected the original module and competitor module as arguments")
    original = load("original", sys.argv[1])
    rival = load("rival", sys.argv[2])
    total = 0

    def check(label, job, account=False):
        nonlocal total
        want = original.direct(job)
        for fn in (original.strong, original.optimized, rival.competitor, improved):
            verify((label, fn.__name__), fn(job), want)
        if account:
            describe(label, job, want)
        total += 1

    for seed in (1, 2):
        for name, job in original.cases(seed).items():
            check((seed, name), job, True)
        for j, job in enumerate(random_cases(seed)):
            check((seed, "random", j, job[0]), job)
    for j, job in enumerate(edge_cases()):
        check(("edge", j, job[0]), job)
    print("all methods matched on", total, "jobs")


if __name__ == "__main__":
    main()
