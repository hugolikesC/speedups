"""Exhaustive small-domain checks and deterministic word-boundary checks."""
from itertools import product
from random import Random
import sys

if __package__:
    from .bitgroups import Panel
else:
    from bitgroups import Panel


def require(ok, reason):
    if not ok:
        raise AssertionError(reason)


def reject(error, call):
    try:
        call()
    except error:
        return
    raise AssertionError(f"expected {error.__name__}")


def planes(weights):
    width = max(weights, default=0).bit_length()
    return tuple(sum(((w >> b) & 1) << i for i, w in enumerate(weights))
                 for b in range(width))


def literal(weights, columns, filters, groups):
    # No bigint intersection or bulk arithmetic. Visit individual records.
    rows = []
    for required, excluded in filters:
        row = [0] * (2 + 2 * len(groups))
        for i, weight in enumerate(weights):
            if not all((columns[j] >> i) & 1 for j in required):
                continue
            if any((columns[j] >> i) & 1 for j in excluded):
                continue
            row[0] += 1
            row[1] += weight
            for g, group in enumerate(groups, start=1):
                if (group >> i) & 1:
                    row[2*g] += 1
                    row[2*g+1] += weight
        rows.append(tuple(row))
    return rows


def check(libraries):
    count = formulas = pairs = 0

    def test(weights, columns, filters, groups=(), unit=False):
        nonlocal count, formulas, pairs
        source = None if unit else planes(weights)
        plan = Panel(len(weights), columns, filters, groups=groups, weight_planes=source)
        expected = literal(weights, columns, filters, groups)
        require(plan.python() == expected, f"Python failed on panel {count}")
        new = [(negative, positive) for positive, negative in filters[::3]]
        new.append(((), ()))
        changed = literal(weights, columns, new, groups)
        require(plan.python(new) == changed, "changed Python filters")
        for path in libraries:
            run = plan.native(path)
            require(run.run(new) == changed, "changed native filters")
            require(run.run([]) == [], "no dynamic filters")
            reject(ValueError, lambda: run.run([((len(columns),), ())]))
            require(run.run() == expected, f"native failed on panel {count}")
            require(list(run.flat()) == [x for r in expected for x in r],
                    f"flat output failed on panel {count}")
        count += 1
        formulas += len(filters) + len(new)
        pairs += (len(filters) + len(new)) * (1 + len(groups))

    # Every pair of positive/negative masks and every group on three rows,
    # crossed with every assignment of record weights from 0, 1 and 2.
    filters = [((i,), (j,)) for i in range(8) for j in range(8)]
    for weights in product(range(3), repeat=3):
        test(weights, list(range(8)), filters, list(range(8)))

    rng = Random(9421)
    for n in (0, 1, 2, 31, 32, 33, 63, 64, 65, 127, 128, 129, 257):
        cols = [rng.getrandbits(n) for _ in range(8)]
        groups = [0, (1 << n)-1, cols[0], cols[0] | cols[1], cols[2]]
        cases = [((), ()), ((0,), (0,)), ((1, 1), (2, 2))]
        for _ in range(22):
            cases.append((rng.choices(range(8), k=rng.randrange(6)),
                          rng.choices(range(8), k=rng.randrange(4))))
        lengths = [(list(range(k)), ()) for k in range(9)]
        test([1] * n, cols, lengths + cases, unit=True)
        test([37] * n, cols, lengths + cases)
        test([1] * n, cols, cases, groups, unit=True)
        test([37] * n, cols, cases, groups)
        test([rng.getrandbits(11) | 4 for _ in range(n)], cols, cases, groups)
        test([rng.getrandbits(48) for _ in range(n)], cols, cases, groups)
    # Both sides of the sparse-block branch, plus a short final word.
    n = 4097
    masks = [1, 1 << 4096, (1 << 63) | (1 << 4095), (1 << 1024)-1]
    test([(i * 31) % 257 for i in range(n)], masks,
         [((i,), ()) for i in range(4)] + [((), ())], masks)
    test([], [], [])
    test([], [], [((), ())])
    test([2**64 - 1, 0], [1, 2], [((), ()), ((0,), ()), ((1,), ())], [1, 2])
    test([0] * 63 + [2**63, 2**63 - 1], [], [((), ())], [1 << 63, 1 << 64])
    for args in ((-1, [], []), (2, [4], []), (2, [-1], []),
                 (2, [1], [((-1,), ())]), (1, [], [((), (0,))])):
        reject(ValueError, lambda: Panel(*args))
    reject(ValueError, lambda: Panel(3, [], [], groups=[8]))
    reject(ValueError, lambda: Panel(3, [], [], weight_planes=[-1]))
    high = Panel(2, [], [((), ())], weight_planes=[0]*63 + [3])
    require(high.python() == [(2, 2**64)], "arbitrary precision fallback")
    for path in libraries:
        reject(OverflowError, lambda: high.native(path))
    print(f"Passed {count} panels, {formulas} filters, {pairs} count/sum pairs "
          f"per backend. Tested Python and {len(libraries)} native builds.")


if __name__ == "__main__":
    check(sys.argv[1:])
