"""Differential checks for constraint screening and a two-table proof cache."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import combinations, product
from math import isqrt
import sys


def load(name, path):
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def passes(kind, query, record):
    if kind == 'stock':
        available, held, units = record
        return available - held >= units * query
    if kind == 'meeting':
        start, end = query
        left, right = record
        return max(start, left) >= min(end, right)
    x, y, radius = query
    a, b, size = record
    distance2 = (x - a) ** 2 + (y - b) ** 2
    if type(distance2) is int and type(radius + size) is int:
        return isqrt(distance2) >= radius + size
    # The fractional examples use small, exactly representable dyadics.
    return distance2 >= radius ** 2 + 2 * radius * size + size ** 2


def reference(payload):
    kind, rows = payload
    return tuple(all(passes(kind, query, rec) for rec in active)
                 for _, query, active in rows)


def plain(record):
    return type(record) is tuple and all(type(x) is int for x in record)


def inside(kind, query, anchor):
    if kind == 'stock':
        return query <= anchor
    if kind == 'meeting':
        return anchor[0] <= query[0] and query[1] <= anchor[1]
    x, y, radius = query
    a, b, size = anchor
    return radius <= size and (x - a) ** 2 + (y - b) ** 2 <= (size - radius) ** 2


def two_anchors(payload):
    """Use a successful query as a sufficient proof on an unchanged table."""
    kind, rows = payload
    saved = []
    answers = []
    visits = 0
    for _, query, active in rows:
        eligible = (type(active) is tuple and
                    (type(query) is int if kind == 'stock' else plain(query)))
        if eligible and any(active is table and inside(kind, query, anchor)
                            for table, anchor in saved):
            answers.append(True)
            continue
        for rec in active:
            visits += 1
            eligible = eligible and plain(rec)
            if not passes(kind, query, rec):
                answers.append(False)
                break
        else:
            answers.append(True)
            if eligible:
                saved = [(t, q) for t, q in saved if t is not active]
                saved = saved[-1:] + [(active, query)]
    return tuple(answers), visits


def small_jobs():
    parts = tuple(product(range(3), range(2), range(3)))
    periods = tuple(combinations(range(-1, 4), 2))
    pins = tuple(product(range(-1, 2), range(-1, 2), range(2)))
    grids = (
        ('stock', parts, (0, 1, 3, 2, 0, 4, 1)),
        ('meeting', periods, ((-3, -2), (-2, -1)) + periods + periods[::-1]),
        ('fixture', pins, ((5, 0, 1), (4, 0, 1)) +
         tuple(product(range(-2, 3), range(-2, 3), range(3)))),
    )
    for kind, choices, queries in grids:
        for n in range(3):
            for table in product(choices, repeat=n):
                rows = tuple((-7, q, table) for q in queries)
                yield f'{kind} table {table}', (kind, rows)


def changes():
    large = 1 << 130
    yield 'empty job', ('meeting', ())
    yield 'large stock and zero usage', ('stock', (
        (3, 0, ()), (3, large, ()), (3, 0, ((2, 3, 0),)),
        (3, 0, ((2, 2, 0),)), (3, large, ((2, 2, 0),))))
    for kind, table, queries in (
        ('stock', ((large ** 2, 0, large), (4, 4, 0)),
         (0, large, large + 1, large - 1)),
        ('meeting', ((-large, 0), (large, large + 1)),
         ((0, large), (1, large), (0, large + 1), (-1, 1))),
        ('fixture', ((large * 3, large * 4, large),),
         ((0, 0, large), (0, 0, large * 4), (0, 0, large * 4 + 1),
          (large * 3, large * 4, 0))),
        ('stock', ((5, 1, 2), (7.5, 0, 4)), (0, 1, 2, 1, 0)),
        ('meeting', ((0, 1), (2.5, 3.0)),
         ((1, 2), (1, 2), (1, 3), (1.5, 2.5))),
        ('fixture', ((10, 10, 0), (3.0, 4.0, 0.5)),
         ((0, 0, 1), (0, 0, 2), (0, 0, 4.5), (0, 0, 5))),
    ):
        yield f'{kind} boundary {table}', (kind, tuple((0, q, table) for q in queries))

    # Keep the same group and width, changing just one deciding record.
    for kind, query, passing, failing in (
        ('stock', 2, (3, 1, 1), (2, 1, 1)),
        ('meeting', (3, 5), (5, 7), (4, 7)),
        ('fixture', (0, 0, 2), (3, 4, 3), (3, 4, 4)),
    ):
        rows = []
        for n in range(1, 12):
            base = (passing,) * n
            for i in range(n):
                changed = base[:i] + (failing,) + base[i+1:]
                for table in (base, base, changed, base, changed, changed, base):
                    rows.append((1, query, table))
            rows.append((1, query, ()))
        yield f'{kind} replacement', (kind, tuple(rows))
        yield f'{kind} reversed replacement', (kind, tuple(reversed(rows)))

        # Distinct passing copies exhaust probe credits. Rediscover a
        # common end, alternate lengths, then force a shorter row.
        rows = []
        for n in (13, 13, 19, 8, 17, 2, 1, 0, 21):
            for i in range(n):
                table = (passing,) * i + (failing,) + (passing,) * (n - i - 1)
                rows.append((0, query, table))
            rows.extend((0, query, (passing,) * n) for _ in range(18))
            rows.extend((0, query, (passing,) * k + (failing,))
                        for k in (10, 12, 14, 1, 0))
        yield f'{kind} changing offsets', (kind, tuple(rows))


def batch(kind, pattern):
    # All requests fit. The two snapshots have different contents.
    def snapshot(offset):
        if kind == 'stock':
            return tuple((1000 + i + offset, i, 3) for i in range(48))
        if kind == 'meeting':
            return tuple((500 + 2*i + offset, 501 + 2*i + offset)
                         for i in range(48))
        return tuple((400 + i + offset, i, 5) for i in range(48))

    tables = snapshot(0), snapshot(1)
    rows = []
    for i in range(132):
        group = 0
        active = tables[0]
        if pattern == 'two tables':
            active = tables[i % 2]
        elif pattern == '32 groups':
            group = i % 32
        elif pattern == '33 groups':
            group = i % 33
        elif pattern == 'copied':
            active = tuple(list(active))
        t = 131 - i if pattern == 'expanding' else i
        if kind == 'stock':
            query = 150 - t
        elif kind == 'meeting':
            query = t, 300 - t
        else:
            query = t, 0, 150 - t
        rows.append((group, query, active))
    return kind, tuple(rows)


def check_equal(label, method, actual, expected):
    if type(actual) is not tuple or len(actual) != len(expected):
        raise AssertionError((label, method, 'container or length mismatch'))
    for i, (a, b) in enumerate(zip(actual, expected)):
        if type(a) is not bool or a is not b:
            raise AssertionError((label, method, 'row', i, 'received', a, 'expected', b))


def main():
    if len(sys.argv) != 3:
        raise SystemExit('Expected trial.py and improved.py as arguments')
    trial = load('trial', sys.argv[1])
    proposal = load('candidate', sys.argv[2])
    retained = []
    total = 0

    def check(label, job):
        nonlocal total
        expected = reference(job)
        direct = trial.direct(job)
        improved = proposal.improved(job)
        anchors, visits = two_anchors(job)
        for method, result in (('direct', direct), ('improved', improved),
                               ('two anchors', anchors)):
            check_equal(label, method, result, expected)
        retained.append((label, direct, improved, anchors, expected))
        total += len(expected)
        return visits, expected

    for jobs in (small_jobs(), changes()):
        for label, job in jobs:
            check(label, job)
    for kind in ('stock', 'meeting', 'fixture'):
        for pattern, scans in (('two tables', 2), ('32 groups', 1),
                               ('33 groups', 1), ('copied', 132), ('expanding', 132)):
            job = batch(kind, pattern)
            visits, expected = check(f'{kind} {pattern}', job)
            assert all(expected) and visits == scans * 48
            print(kind, pattern, 'anchor visits', visits,
                  'ordered all-pass visits', sum(len(row[2]) for row in job[1]))

    for label, direct, improved, anchors, expected in retained:
        for method, result in (('direct', direct), ('improved', improved),
                               ('two anchors', anchors)):
            check_equal(label, method, result, expected)
    print('PASS', len(retained), 'jobs', total, 'rows per method, saved replies verified')


if __name__ == '__main__':
    main()
