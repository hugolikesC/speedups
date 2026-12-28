"""Compare full traces from two reviewed modules and the sparse method."""
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from improved import improved


def load(name, path):
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(name)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def oracle(payload):
    kind, rule, initial, writes = payload
    a = list(initial)

    def answer():
        if kind == 'quote':
            need, budget = rule
            matches = (s >= need and cost <= budget for s, cost in a)
        elif kind == 'room':
            matches = (v[0] - u[1] < rule for u, v in zip(a, a[1:]))
        else:
            matches = (sum(t) > rule for t in zip(a, a[1:], a[2:]))
        return next((i for i, flag in enumerate(matches) if flag), -1)

    result = [answer()]
    for i, x in writes:
        a[i] = x
        result.append(answer())
    return tuple(result)


def bits(kind, bits, edits):
    if kind == 'quote':
        rule = (2, 3)

        def cell(i, bit):
            return (2, 3) if bit else (1, 2)
    elif kind == 'room':
        rule = 2

        def cell(i, bit):
            return (10*i + bit, 10*i + 8 + bit)
    else:
        rule = 1

        def cell(i, bit):
            return bit

    return (kind, rule, tuple(cell(i, b) for i, b in enumerate(bits)),
            tuple((i, cell(i, b)) for i, b in edits))


def small():
    for kind in ('quote', 'room', 'quota'):
        for n in range(5):
            ops = tuple(product(range(n), (0, 1)))
            for initial in product((0, 1), repeat=n):
                yield bits(kind, initial, ())
                for x, y in product(ops, repeat=2):
                    yield bits(kind, initial, (x, y, x))


def targeted():
    huge = 1 << 140
    win, lose = (huge, 4), (huge, 5)
    yield 'quote', (huge, 4), (lose,) * 60, (
        (58, win), (46, win), (11, win), (1, win), (36, win), (11, lose),
        (36, lose), (11, win), (1, lose), (11, lose), (46, lose), (58, lose))
    yield 'quote', (2, 0), ((0, 1),) * 401, (
        (300, (2, 0)), (5, (3, 0)), (48, (9, 0)), (5, (0, 1)), (48, (2, 8)))
    # Hidden assignments to an initially unexamined suffix, including undo.
    yield 'quote', (2, 0), ((2, 0),) + ((0, 1),) * 400, (
        (22, (3, 0)), (23, (3, 0)), (22, (2, 1)), (0, (1, 0)))
    dates = tuple((10*i, 10*i+8) for i in range(65))
    moves = ((32, (320, 329)), (9, (90, 101)), (0, (0, 11)),
             (17, (170, 184)), (32, dates[32]), (17, dates[17]),
             (0, dates[0]), (9, dates[9]))
    yield 'room', 2, dates, moves * 3
    # Move both ends of one appointment. The left pair can yield to the right.
    yield 'room', 2, dates, (
        (40, (399, 410)), (3, (29, 41)), (40, (400, 410)), (3, (30, 41)),
        (3, dates[3]), (40, dates[40]), (64, (639, 651)), (64, dates[64]))
    yield 'room', 0, ((0, 1), (0, 2), (2, 2)), (
        (1, (1, 3)), (1, (1, 2)), (0, (0, 0)), (2, (1, 4)))
    yield 'quota', 3 * huge, (huge,) * 36, (
        (35, huge+1), (31, huge+1), (0, huge+1), (3, huge+1),
        (35, huge), (31, huge), (0, huge), (3, huge))
    yield 'quota', 12, (4,) * 129, (
        (38, 9), (8, 7), (60, 5), (59, 6), (61, 8), (60, 4), (8, 4),
        (38, 4), (59, 4), (61, 4), (128, 5), (128, 4))
    # A short frequently edited prefix with a dense set of later matches.
    for kind in ('quote', 'room', 'quota'):
        history = tuple((i, bit) for bit in (1, 0, 1, 0)
                        for i in (0, 1, 5, 4, 2, 0, 12, 11, 1, 6, 7, 8))
        yield bits(kind, (0,) * 13, history)
    # Exercise both sides of all overlapping and separated hidden updates.
    # Repeated writes to a pending position must coalesce without losing it.
    for i, j in product(range(12), repeat=2):
        edits = ((8, 7), (2, 7), (i, 6), (j, 6), (i, 1), (j, 4),
                 (2, 1), (j, 1), (8, 1), (0, 6), (0, 1))
        yield 'quota', 7, (1,) * 12, edits
        changes = tuple((p, (p*10 - b, p*10 + 8 + b)) for p, b in
                        ((8, 1), (2, 1), (i, 1), (j, 1), (i, 0),
                         (2, 0), (j, 0), (8, 0)))
        yield 'room', 2, dates[:12], changes


def adversaries():
    # Nested promotions overwrite a single remembered resume point.
    lose, win = (1, 8), (1, 7)
    price_changes = ((30, win), (6, win), (6, lose), (30, lose)) * 12
    dates = tuple((10*i, 10*i+8) for i in range(128))
    moves = ((30, (300, 309)), (6, (60, 69)), (6, dates[6]), (30, dates[30])) * 12
    nested = (-1,) + (30, 6, 30, -1) * 12
    yield ('quote', (1, 7), (lose,) * 128, price_changes), nested
    yield ('room', 2, dates, moves), nested
    # Hide a harmless increase behind an earlier winner, then withdraw both.
    loads = ((30, 5), (85, 2), (30, 1), (85, 1)) * 12
    yield ('quota', 6, (1,) * 128, loads), (-1,) + (28, 28, -1, -1) * 12


def run(trial, rival):
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)

    def compare(payload, expected=None):
        reference = oracle(payload)
        if expected is not None and reference != expected:
            raise AssertionError(('oracle', reference, expected))
        for fn in methods:
            got = fn(payload)
            if (type(got) is not tuple or any(type(j) is not int for j in got)
                    or got != reference):
                raise AssertionError((fn.__name__, payload, reference, got))
        return len(reference)

    count = answers = 0
    for seed in (1, 2):
        for name, payload in trial.cases(seed).items():
            answers += compare(payload)
            count += 1
            print('pass', seed, name, len(payload[3])+1, 'answers')
    for payload in small():
        answers += compare(payload)
        count += 1
    for payload in targeted():
        answers += compare(payload)
        count += 1
    for payload, expected in adversaries():
        answers += compare(payload, expected)
        count += 1
    print('PASS', count, 'jobs', answers, 'answers per method', len(methods), 'methods')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('expected trial.py and competitor.py as arguments')
    run(load('original_program', sys.argv[1]), load('independent_method', sys.argv[2]))
