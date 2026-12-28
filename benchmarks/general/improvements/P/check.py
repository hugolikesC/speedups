"""Bounded differential checks for integer reports."""

import importlib.util
from itertools import combinations_with_replacement
from random import Random
import sys

import improved as engine
from improved import improved


def load(name, path):
    # The two comparison sources were inspected before importing them.
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def same(expected, actual, where):
    if type(expected) is not type(actual):
        raise AssertionError((where, type(expected), type(actual)))
    if type(expected) is tuple:
        if len(expected) != len(actual):
            raise AssertionError((where, len(expected), len(actual)))
        for i, (a, b) in enumerate(zip(expected, actual)):
            same(a, b, where + (i,))
    elif expected != actual:
        raise AssertionError((where, expected, actual))


def edges():
    huge = 10 ** 65
    walk = (0, 0, 4, 2, -6, -2, 3, 1, -1, -5, -4, -3, 6, 5, huge,
            17, 16, -huge, -huge + 1, -7, 0, huge, 4, -6)
    singles = {
        'wrap': (1, 0, 1),
        'next': (),
        'ship': (1, 0, 0, 1, 1),
        'audio': (-1, 2, 1000, 1, 3, 1),
    }
    for kind, row in singles.items():
        yield kind + '-empty', (kind, (), walk)
        yield kind + '-silent', (kind, (row,), ())
        yield kind + '-single', (kind, (row,), walk)

    cards = ((1, -1, 4), (2, 0, 1), (41, -22, 3), (55, 7, 2),
             (huge, -huge, 7), (huge + 2, -1, huge))
    yield 'column-inversion', ('wrap', cards, walk)
    visits = ((-6, 7), (-6, 1), (-1, 9), (0, 1), (2, 8), (2, 5), (3, 4), (9, 0))
    yield 'ties', ('next', ((), visits, ((-huge, 1), (huge, 2)), visits), walk)
    goods = ((2, 1, 1, 6, 13), (9, 999, 29, 80, 3), (1, 0, 4, 8, 1),
             (huge + 1, huge, 0, 3, 1), (1, 0, huge, 3, 7))
    yield 'stock-rounding', ('ship', goods, walk)
    slow = ((0, 0, 249, 1, 1, 5), (-3, 2, 1, 1, 3, 1),
            (6, -12, 1, 1, 1, 2), (1, 1, 7000, 1, 3, 24))
    yield 'slow-clips', ('audio', slow, walk)

    # Hit both ends of a band and cross both ends of several tracks.
    steps = (0, 511, -512, -511, 510, -2, 2, 1, -1, 512, -513, 0, 1023,
             1024, 900, 888, 1400, 1423, 888, huge, -huge, 17)
    lanes = ((0, 0, 1000 << 22, 1, 1, 1 << 32),
             (0, (1 << 31) - 512, 1000, 1, 1, 1 << 31),
             (7, 12, 12345, 1, 7, 80), (0, 0, 1000, 1, 1, 1),
             (-1000, 0, 1000, 1, 1, 171), (1000, 0, 1000, 1, 1, 2),
             (1, 768, 4194001, 1, 4194, 2048), (3, 1, 3001, 1, 3, 100))
    yield 'signed-guards', ('audio', lanes, steps)
    yield 'upper-only', ('audio', ((-600, 0, 1000, 1, 1, 603),) * 11, steps)
    yield 'lower-only', ('ship', tuple((i + 1, i, i, 1, 1) for i in range(16)), steps)
    yield 'no-guards', ('audio', ((-600, 0, 48000, 1, 1, 999999),) * 11, steps)
    yield 'fractional-bound', ('audio', tuple(
        (i, 50, 536870001, 1, 536870, 99) for i in range(17)), tuple(range(0, 20)) + walk)
    yield 'coefficient-overflow', ('audio', lanes + ((0, 0, huge, 1, 1, huge),), steps)
    yield 'large-denominator', ('audio', ((0, 0, huge + 1, 1001, huge, huge),) * 9, steps)
    yield 'floor-reduction', ('ship', tuple((4914, 0, 4999 + i, 78, 63)
                                             for i in range(13)), steps)
    yield 'huge-origin', ('ship', ((1, 1, huge, 1, 1),) * 12,
                          (huge, huge - 1, huge + 2, 0, huge + 1, huge))
    # Jump across dozens of changes, then fill in the skipped ticks out of order.
    churn = tuple(tuple((t, i) for t in range(-32, 33)) for i in range(33))
    probes = (0, 32, -32) + tuple(i for j in range(1, 32) for i in (-j, 32 - j))
    yield 'adverse-departures', ('next', churn, probes + probes[::-1])
    # Exhaust all small tied schedules and small wrapping quotients.
    ties = tuple(tuple((t, -i) for i, t in enumerate(times))
                 for length in range(5)
                 for times in combinations_with_replacement(range(-2, 3), length))
    yield 'short-schedules', ('next', ties, (0, -4, 4, -2, 2, 1, -3, -1, 3, 1))
    cards = tuple((n, -7, w) for n in range(1, 26) for w in range(1, 5))
    yield 'short-cards', ('wrap', cards, (3, 34, -10, 7, 13) + tuple(range(-10, 35)))
    yield 'adverse-windows', ('ship', ((1, 0, 0, 1, 1),) * 32,
                              tuple(10000 * i * (-1) ** i for i in range(36)))


def generated(seed):
    rng = Random(seed)
    pick = rng.randrange
    for n in (7, 8, 23):
        queries = tuple(pick(-60, 60) for _ in range(44))
        cards = tuple((pick(1, 500), pick(-50, 50), pick(1, 13)) for _ in range(n))
        goods = tuple((pick(1, 31), pick(0, 2000), pick(0, 100), pick(1, 8),
                       pick(1, 9)) for _ in range(n))
        tracks = tuple((pick(-30, 31), pick(-2, 100), pick(1, 50000), pick(1, 10),
                        pick(1, 20), pick(1, 200)) for _ in range(n))
        routes = tuple(tuple((t, pick(1, 8)) for t in sorted(
            pick(-15, 15) for _ in range(pick(21)))) for _ in range(n))
        for kind, rows in (('wrap', cards), ('ship', goods), ('audio', tracks), ('next', routes)):
            yield f'mixed-{seed}-{n}-{kind}', (kind, rows, queries)


class Count:
    """Count calls without replacing any functions in a compared module."""
    def __init__(self, fn):
        self.fn = fn
        self.calls = 0

    def __call__(self, *args):
        self.calls += 1
        return self.fn(*args)


def sparse_counts(trial, rival, job):
    kind, rows, queries = job
    if kind == 'wrap':
        locate, project, rule = engine._line_rank, engine._line, rival._wrap
    elif kind == 'next':
        locate, project, rule = engine._departure_rank, engine._departure, rival._next
    elif kind == 'ship':
        rows, slow = engine._affine(kind, rows)
        if 2 * slow <= len(rows):
            return
        locate, project, rule = engine._quotient_rank, engine._quotient, rival._ship
    else:
        return
    data, fused, interval = trial._compile(kind, job[1])
    at, span = Count(fused), Count(interval)
    locate, project, rule = Count(locate), Count(project), Count(rule)
    expected = trial.direct(job)
    same(expected, trial._sweep(data, at, span, queries), (kind, 'directory'))
    same(expected, rival._reports(job[1], queries, rule), (kind, 'heap'))
    same(expected, engine._sparse(rows, queries, locate, project), (kind, 'inversion'))
    return len(rows) * at.calls + span.calls, rule.calls, locate.calls, project.calls


def main():
    if len(sys.argv) != 3:
        raise SystemExit('Supply the trial and competitor module paths in that order')
    trial = load('trial', sys.argv[1])
    rival = load('rival', sys.argv[2])
    jobs, visible = [], []
    for seed in (1, 2):
        for name, job in trial.cases(seed).items():
            visible.append(job)
            jobs.append((f'visible-{seed}-{name}', job))
        jobs.extend(generated(seed))
    jobs.extend(edges())

    failures = []
    saved = []
    for name, job in jobs:
        expected = trial.direct(job)
        for method in (trial.strong, trial.optimized, rival.competitor, improved):
            tag = (name, method.__name__)
            try:
                result = method(job)
                same(expected, result, tag)
                saved.append((expected, result, tag))
                prefix = job[2][:len(job[2]) // 2]
                same(expected[:len(prefix)], method((job[0], job[1], prefix)), tag + ('prefix',))
            except Exception as exc:
                failures.append((tag, repr(exc)))
    for a, b, tag in saved:
        same(a, b, tag + ('saved',))
    print(len(jobs), 'jobs and their prefixes, five methods,', len(failures), 'failures')
    if failures:
        raise AssertionError(failures)
    counts = [sparse_counts(trial, rival, job) for job in visible]
    sparse = [item for item in counts if item is not None]
    print(len(sparse), 'visible sparse jobs, directory rows, heap rows, rank lookups, projections',
          tuple(map(sum, zip(*sparse))))


if __name__ == '__main__':
    main()
