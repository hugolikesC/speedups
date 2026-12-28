"""Compare complete typed histories for two supplied reference modules."""

import importlib.util
import sys
from copy import deepcopy
from itertools import product
from random import Random

from improved import improved, _compile_discounts


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def exact(history, expected):
    return (type(history) is tuple and history == expected and
            all(type(row) is tuple and all(type(v) is int for v in row)
                for row in history))


def dense():
    items = ((1, 0), (71, 0), (329, 0), (112, 0))
    views = tuple(((1, a), (2, b), (3, c))
                  for a, b, c in product(range(1, 7), range(1, 5), range(1, 5)))
    edits = tuple((0, (1, p)) for p in range(1, 21))
    return 'basket', items, views, edits


def edges():
    yield 'empty basket list', ('basket', (), (), ())
    yield 'empty sequences', ('keypad', (0,) * 4, (b'', b''), ((1, 0),))
    yield 'empty grid views', ('height', (2,), (), ((0, 3), (0, 3)))
    yield 'one empty order', ('basket', ((1, 0),), ((),), ((0, (1, 100)),))
    yield 'rule as product', (
        'basket', ((1, 0), (2, 0), (31, 1)),
        (((0, 2), (1, 1), (2, 3), (1, 1)), (), ((2, 3),)),
        ((0, (3, 1)), (1, (5, 1)), (0, (1, 0)), (1, (5, 0)), (2, (17, 2))))
    yield 'switch promotion', (
        'basket', ((2, 15), (1, 5), (1, 25), (101, 0), (35, 2)),
        (((3, 2),) * 7 + ((4, 4),), ((3, 1),), ((3, 1),), ()),
        ((3, (9, 1)), (1, (2, 83)), (1, (2, 0)), (1, (2, 99)),
         (3, (17, 2)), (1, (1, 5)), (2, (2, 30)), (3, (37, 0)),
         (2, (4, 91)), (2, (4, 92)), (2, (4, 93))))
    yield 'balanced dense', dense()
    _, table, views, _ = dense()
    edits = ((0, (1, 33)), (0, (1, 37)), (0, (1, 0)), (0, (1, 37)),
             (1, (71, 0)), (0, (2, 99)), (0, (2, 43)), (0, (1, 0)),
             (0, (1, 45)), (1, (13, 0)), (0, (1, 45)), (0, (1, 0)),
             (0, (1, 37)), (0, (1, 33)), (0, (1, 37)))
    yield 'run invalidation', ('basket', table, views[:10] + ((),), edits)
    for i, gross in enumerate((0, (1 << 30) // 100, (1 << 30) // 100 + 1,
                               -1, 1 << 70)):
        yield f'gross boundary {i}', (
            'basket', ((1, 100), (gross, 0), (19, 0)),
            (((1, 1), (2, 1)), ((1, 1),), ((2, 1), (2, 1)), ()),
            tuple((0, (1, p)) for p in (99, 98, 97, 100, 21, 0, 101, -7, 23)))
    for value in (1 << 65, -200):
        yield f'base boundary {value}', (
            'basket', ((1, 0), (1, 0), (99, 0), (value, 1)),
            (((2, 1), (3, 1)), ((2, 1),)),
            tuple((0, (1, p)) for p in (1, 2, 3, 0, 2)))
    yield 'unbalanced rows', (
        'basket', ((1, 30), (33, 0)),
        (((1, 2),) * 40,) + ((),) * 39,
        tuple((0, (1, p)) for p in range(10)))
    yield 'new reads with unchanged terminal', (
        'keypad', (0, 0, 0, 0, 1, 0, 0, 0),
        (b'', bytes([0, 1]), b'', bytes([0, 1]), bytes([0, 1, 0, 1]), b''),
        ((0, 1), (5, 1), (0, 0), (5, 0), (1, 1), (1, 1)))
    yield 'long common suffix', (
        'keypad', (0,) * 8, (bytes([0, 1]) + bytes([2]) * 126,),
        ((0, 1), (0, 0)))
    yield 'early rejoin then same edit again', (
        'keypad', (0,) * 8, (bytes([0, 1]) * 32 + bytes([0]), bytes([0]) * 33),
        ((0, 1), (0, 0), (0, 1), (4, 1), (0, 0)))
    # Every changed first transition redirects the entire tail.
    yield 'adversarial divergent paths', (
        'keypad', (1, 0, 0, 0) + (1,) * 4 + (2,) * 4,
        tuple(bytes([0, k]) + bytes([1, 2, 3]) * 20 for k in range(4)) * 4,
        tuple((0, 2 - (i & 1)) for i in range(20)))
    wide = [0] * 280
    wide[0] = 64
    wide[256] = 64
    # Force the tag for 256 to collide with that for 0.
    writes = ((0, 64),) + tuple((i, 0) for i in range(1, 255))
    yield 'wide tag collisions', (
        'keypad', tuple(wide), (bytes(5), bytes(1), b'', bytes(2), bytes(20)),
        writes + ((256, 0), (0, 0), (256, 64), (0, 64), (256, 1)))
    yield 'negative ties and accumulated small edits', (
        'height', (2, -1, 0, 0, 0),
        tuple(product(range(4), repeat=2)) + ((2, 0), (2, 0)),
        tuple((4, n) for n in range(-9, 11)) + ((1, 7), (1, 7)))
    yield 'changing width', (
        'height', (5,) + tuple(range(-18, 18)),
        tuple(product(range(0, 16, 3), repeat=2)),
        ((0, 6), (18, -53), (0, 5), (18, 30), (0, 5), (0, 6), (1, 0)))
    yield 'sparse cell edits', (
        'height', (9,) + tuple(range(81)),
        tuple(product(range(1, 32, 4), repeat=2)),
        ((1, 1), (1, 2), (1, 3)))
    yield 'grid untouched corners', (
        'height', (2, 1, 2, 3, 4), ((0, 0), (0, 0), (2, 0), (0, 2)),
        ((4, 1 << 80), (2, -17), (3, 4), (1, 9)))
    for bits in product((0, 1), repeat=4):
        table = bits[:2] + (0, 0) + bits[2:] + (0, 0)
        words = tuple(bytes(w) for n in range(5) for w in product((0, 1), repeat=n))
        yield f'tiny automaton {bits}', (
            'keypad', table, words, tuple(product((0, 1, 4, 5), (1, 0, 1))))


def mixed(seed):
    rng = Random(seed)
    pick = rng.randrange
    for k in range(10):
        def record(i):
            return (pick(1, 6), pick(101)) if i < 4 else (pick(5000), pick(4))

        yield f'pricing {seed} {k}', (
            'basket', tuple(map(record, range(20))),
            tuple(tuple((pick(4, 20), pick(1, 6)) for _ in range(pick(8)))
                  for _ in range(12)),
            tuple((i, record(i)) for i in rng.choices(range(20), k=28)))
        states = (2, 6, 64, 65, 90)[k % 5]
        yield f'walks {seed} {k}', (
            'keypad', tuple(pick(states) for _ in range(4 * states)),
            tuple(bytes(pick(4) for _ in range(pick(24))) for _ in range(15)),
            tuple((pick(4 * states), pick(states)) for _ in range(36)))
        yield f'sampling {seed} {k}', (
            'height', (7,) + tuple(pick(-40, 40) for _ in range(56)),
            tuple((pick(24), pick(24)) for _ in range(17)),
            tuple((i, pick(-40, 40) if i else pick(7, 9))
                  for i in rng.choices(range(57), k=30)))


def pack_check():
    # Test the packed arithmetic directly, including all fractional residues.
    gross = tuple(range(100)) + tuple(range(10737318, 10737419))
    table = [(1, 0)] + [(g, 0) for g in gross]
    groups = {i: [(i - 1, 1)] for i in range(1, len(table))}
    packed = _compile_discounts(groups, table, gross, (1, 0))
    assert packed is not None
    for percent in range(101):
        assert packed(percent) == tuple(g - g * percent // 100 for g in gross)
    _, initial, views, _ = dense()
    groups = {i: [] for i in range(1, len(initial))}
    for j, lines in enumerate(views):
        for i, qty in lines:
            groups[i].append((j, qty))
    start = tuple(sum(initial[i][0] * q for i, q in lines) for lines in views)
    packed = _compile_discounts(groups, initial, start, initial[0])
    assert packed is not None
    for percent in range(101):
        expected = tuple(sum(g - g * percent // 100
                             for g in (initial[i][0] * q for i, q in lines))
                         for lines in views)
        assert packed(percent) == expected


def main():
    if len(sys.argv) != 3:
        raise SystemExit('Expected the trial and competitor modules as arguments')
    trial = load('trial', sys.argv[1])
    rival = load('rival', sys.argv[2])
    methods = (trial.strong, trial.optimized, rival.competitor, improved)
    jobs = [(f'visible {seed} {key}', payload) for seed in (1, 2)
            for key, payload in trial.cases(seed).items()]
    jobs.extend(edges())
    for seed in (1, 2):
        jobs.extend(mixed(seed))
    retained = []
    snapshots = 0
    for label, job in jobs:
        original = deepcopy(job)
        expected = trial.direct(job)
        assert job == original and exact(expected, expected), label
        assert len(expected) == len(job[3]) + 1, label
        snapshots += len(expected)
        for method in methods:
            result = method(job)
            assert exact(result, expected), (label, method.__name__)
            assert job == original, (label, method.__name__, 'input changed')
            retained.append((result, expected, label, method.__name__))
            if method is improved and label == 'sparse cell edits':
                assert result[0] is result[1] and result[2] is result[3]
                assert result[1] != result[2]
            if method is improved and label == 'run invalidation':
                assert result[0] is result[3] and result[2] is result[4]
    for result, expected, label, name in retained:
        assert exact(result, expected), (label, name, 'saved replies changed')
    pack_check()
    print(f'Passed {len(jobs)} histories, {snapshots} snapshots per method, '
          'including 8 visible histories and 202 packed vector checks.')


if __name__ == '__main__':
    main()
