"""Validate predicate use and output by position, even for identical row objects."""
from __future__ import annotations

from itertools import permutations, product
from random import Random


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def same(actual, expected):
    return (type(actual) is list and len(actual) == len(expected)
            and all(a is b for a, b in zip(actual, expected)))


def audit(run, predicates, rows):
    """Record calls on opaque position objects. Do not use for timings."""
    n = len(rows)
    tokens = [object() for _ in rows]
    source = list(tokens)
    index = {x: i for i, x in enumerate(tokens)}
    pending = [0] * n
    failed = [False] * n
    totals = [0, 0, 0]

    def instrument(j, test):
        def wrapped(token):
            i = index[token]
            bit = 1 << j
            require(not pending[i] & bit, "predicate used twice at one position")
            pending[i] |= bit
            totals[j] += 1
            value = test(rows[i])
            require(type(value) is bool, "predicate must return a bool")
            if not value:
                failed[i] = True
            return value
        return wrapped

    wrapped = tuple(instrument(i, test) for i, test in enumerate(predicates))
    actual = run(wrapped, tokens)
    require(same(tokens, source), "input list mutated")
    require(all(bad or mask == 7 for bad, mask in zip(failed, pending)),
            "decision without three passes or an observed rejection")
    accepted = [x for x, bad in zip(source, failed) if not bad]
    require(same(actual, accepted), "incorrect identity, selection or order")
    return totals


def samples():
    tests = tuple(lambda row, j=j: row[j] for j in range(3))
    db = [list(bits) for bits in product((False, True), repeat=3)]
    rng = Random(40301)
    for obj in db:
        for n in (1, 2, 95, 96, 97, 127, 256, 513):
            yield tests, [obj] * n
    for fns in permutations(tests):
        for n in (3, 31, 64, 95, 96, 97, 255, 256, 257, 1031, 4097):
            yield fns, [rng.choice(db).copy() for _ in range(n)]
    for j in range(4):
        yield tests, [db[-1]] * (99 + j) + db * 190 + [db[0]] * 31


def screen(run):
    count = positions = 0
    for preds, rows in samples():
        original = rows.copy()
        expected = [x for x in rows if all(p(x) for p in preds)]
        require(same(run(preds, rows), expected), "screen output mismatch")
        require(same(rows, original), "screen mutation")
        audit(run, preds, rows)
        count += 1
        positions += len(rows)
    return {"batches": count, "positions": positions}
