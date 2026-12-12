"""Exact checks and a local comparison against Python's stable built-in sort.

Run this file without options for correctness tests, or pass --benchmark
to compare ordering, fused prefix lengths and fixed-depth grouping. Data
generation, output validation and formatting stay outside the timed regions.
"""
from __future__ import annotations

from array import array
from itertools import permutations, product
from random import Random
from statistics import median
from time import perf_counter_ns
import argparse
import json

if __package__:
    from .order import ordered_lcp, prefix_groups, prefix_order, prefix_plan
else:
    from order import ordered_lcp, prefix_groups, prefix_order, prefix_plan


def _require(ok, detail):
    if not ok:
        raise AssertionError(detail)


def _reference(rows):
    # The first row attaining a prefix is an orderable integer label for
    # its sibling branch. A tuple of labels gives the complete tie-break.
    seen = {}
    paths = []
    total = 0
    for i, row in enumerate(rows):
        prefix = ()
        path = []
        for item in row:
            prefix += (item,)
            path.append(seen.setdefault(prefix, i))
            total += 1
        paths.append(tuple(path))
    return sorted(range(len(rows)), key=paths.__getitem__), total - len(seen)


def _pair(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x is not y and not (x == y):
            return i
    return min(len(a), len(b))


def _adjacent(rows, order):
    return ([0] if order else []) + [_pair(rows[i], rows[j]) for i, j in zip(order, order[1:])]


def _test(rows, *, brute=False):
    expected, optimal = _reference(rows)
    lengths = _adjacent(rows, expected)
    _require(sum(lengths) == optimal, 'prefix count')
    for method in ('auto', 'radix'):
        perm = prefix_order(rows, method=method)
        _require(perm == expected, (method, 'permutation', perm, expected))
        _require(prefix_plan(rows, method=method) == (perm, lengths), (method, 'fused'))
    _require(ordered_lcp(rows, iter(expected)) == lengths, 'prefix values')
    for depth in (0, 1, 2, 5, 100):
        groups = {}
        for i, row in enumerate(rows):
            groups.setdefault(tuple(row)[:depth], []).append(i)
        _require(prefix_groups(rows, depth) == list(groups.values()), ('groups', depth))
    if brute:
        best = max(sum(_adjacent(rows, order)) for order in permutations(range(len(rows))))
        _require(best == optimal, 'permutation maximum')


class _Collision:
    """Equal objects may be distinct. Unequal objects have identical hashes."""
    def __init__(self, value):
        self.value = value

    def __hash__(self):
        return 5

    def __eq__(self, other):
        return isinstance(other, _Collision) and self.value == other.value

    def __lt__(self, other):
        raise AssertionError('record comparison')


class _Indexable:
    """A sequence that has no slicing operation."""
    def __init__(self, row):
        self.row = tuple(row)

    def __len__(self):
        return len(self.row)

    def __getitem__(self, i):
        if isinstance(i, slice):
            raise AssertionError('unexpected slicing')
        return self.row[i]


class _DistinctHead:
    """A virtual long row. Requesting anything past the first item is a bug."""
    def __init__(self, head):
        self.head = head

    def __len__(self):
        return 10**6

    def __getitem__(self, i):
        if i != 0:
            raise AssertionError('a unique tail was inspected')
        return self.head


def _fixtures(size: int):
    rng = Random(872031)
    seq = list(range(size))
    rng.shuffle(seq)
    paths = [f'collection/volume-{i % 9}/part-{i % 47}/sheet-{i:08d}.txt' for i in seq]
    head = tuple(range(128))*4
    tuples = [head + (i % 32, i % 3, i) for i in seq]
    header = json.dumps({'columns': [f'field_{n}' for n in range(384)]},
                        separators=(',', ':')).encode()
    records = [b'[' + header + b',' + str(i).encode() + b']' for i in seq]
    segments = [(memoryview(header).tobytes(), str(i % 16).encode(), str(i).encode())
                for i in seq]
    short_ints = [(i % 8, i % 3, i) for i in seq]
    short_bytes = [f'event:{i % 8}:{i:06d}'.encode() for i in seq]
    return {'document_paths': paths, 'short_integer_tuples': short_ints,
            'short_bytes': short_bytes, 'integer_tuples': tuples,
            'serialized_bytes': records, 'structured_tuples': segments}


def run():
    """Run deterministic checks, returning compact counts for a parent suite."""
    special = [
        [], [()], [b''], ['ab', 'a'], ['a', 'ab'], [b'', b'x', b'', b'xy'],
        [('a', 1), ('a',), ('b', 0), ('a', 1), (), ('b',), ()],
        [(None, 1), (False,), (None,), (None, True), (0,), (frozenset(),)],
        [b'ab', [97, 98], (97, 99), 'ab', ('a', 'b'), [97], ''],
        [_Indexable([3, 1]), (3, 1), [3], _Indexable([3, 2]), []],
        [[_Collision(i % 5), _Collision(i % 2)] for i in range(24)],
        ['βγ', 'β', 'βγδ', 'βγ', '🌲', '🌲Δ', 'a\x00b', 'a'],
    ]
    nan = float('nan')
    special.append([(nan, 1), (nan, 2), (float('nan'),), (nan,)])
    # Arrays and views box each NaN on access. Lists and tuples preserve
    # the token itself. Exercise the pair shortcut and larger radix buckets.
    for row in (array('d', [nan]), memoryview(array('f', [7, nan])),
                [7, nan], (7, nan)):
        for n in (2, 3):
            special.append([row] * n)
    for rows in special:
        _test(rows, brute=len(rows) <= 6)

    small = [(), (0,), (1,), (0, 0), (1, 0)]
    exhaustive = 0
    for rows in product(small, repeat=4):
        _test(rows, brute=True)
        exhaustive += 1

    rng = Random(9413)
    for case in range(180):
        stem = tuple(rng.randrange(9) for _ in range(rng.randrange(12)))
        rows = []
        for i in range(rng.randrange(32)):
            if rows and rng.randrange(5) == 0:
                rows.append(rows[rng.randrange(i)])
                continue
            row = stem + tuple(rng.randrange(4) for _ in range(rng.randrange(13)))
            rows.append(rng.choice((list, tuple, bytes, _Indexable))(row))
        _test(rows, brute=case < 20 and len(rows) <= 6)

    # Test exact mismatches at and around slice boundaries as well as a
    # shared span far beyond Python's default recursion limit.
    for length in (7, 8, 9, 31, 32, 33, 128, 4097, 16383, 16384, 16385, 50003):
        for unit in (b'x', 'é', (17,)):
            stem = unit*length
            end = {bytes: b'y', str: 'λ', tuple: (8,)}[type(unit)]
            rows = [stem+unit, stem, stem+end, stem+unit, stem+end+unit]
            order = [1, 0, 3, 2, 4]
            lengths = [0, length, length+1, length, length+1]
            _require(prefix_plan(rows) == (order, lengths), ('long stem', length))
            _require(ordered_lcp(rows, order) == lengths, ('long values', length))
            _require(prefix_groups(rows, length+1) == [[0, 3], [1], [2, 4]], 'long groups')
    deep = [b'x'*2200 + tail for tail in (b'a', b'b', b'b')]
    _require(prefix_plan(deep, method='radix') == ([0, 1, 2], [0, 2200, 2201]),
             'iterative radix traversal')
    _require(ordered_lcp(['x', 'xyz'], [1, 1, 0]) == [0, 3, 1], 'repeated indices')
    for call, error in ((lambda: prefix_groups([], -1), ValueError),
                        (lambda: prefix_groups([], 2.5), TypeError),
                        (lambda: prefix_order([], method='unknown'), ValueError)):
        try:
            call()
        except error:
            continue
        raise AssertionError('input validation')

    virtual = [_DistinctHead(i) for i in range(512)]
    _require(prefix_plan(virtual) == (list(range(512)), [0]*512), 'unread unique tails')
    _require(prefix_groups(virtual, 10**6) == [[i] for i in range(512)], 'sparse groups')
    chain = ['a'*i for i in range(260)]
    chain.reverse()
    perm, lengths = prefix_plan(chain)
    _require(perm == list(reversed(range(260))) and lengths == [0]+list(range(259)),
             'strict prefix chain')
    _require(prefix_groups(chain, 112) == [list(range(148))]+[[i] for i in range(148, 260)],
             'cutoff inside a prefix chain')
    mixed = [[1, 2, 3], [1, 2], [], [1], [3, 1], [1, 2]]
    snapshot = [list(row) for row in mixed]
    _test(mixed, brute=True)
    _require(mixed == snapshot, 'input mutation')

    sizes = {}
    for name, rows in _fixtures(91).items():
        baseline = sorted(range(len(rows)), key=rows.__getitem__)
        order, lengths = prefix_plan(rows)
        _require(sum(lengths) == sum(_adjacent(rows, baseline)), (name, 'sorted optimum'))
        _require(lengths == _adjacent(rows, order), (name, 'exact plan'))
        for depth in (0, 1, 8, 64, 65, len(rows[0]), 10**30):
            _require(prefix_groups(rows, depth) == _sliced_groups(rows, depth),
                     (name, 'fixed-depth comparison', depth))
        sizes[name] = len(rows)
    return {'edge_cases': len(special), 'exhaustive_inputs': exhaustive,
            'random_cases': 180, 'long_stems': 36, 'virtual_rows': len(virtual),
            'strict_prefix_chain': len(chain), 'sorted_comparisons': sizes}


def _sliced_groups(rows, depth):
    groups = {}
    for i, row in enumerate(rows):
        groups.setdefault(row[:depth], []).append(i)
    return list(groups.values())


def benchmark(size: int = 768, repeat: int = 7):
    """Median local times in nanoseconds. Ratios above one favor the candidate.

    The sort key is the stored row itself. Both methods use these same rows
    after one warmup. The sorted plan uses the same fast adjacent comparison
    routine available to anyone ordering the records separately. Grouping
    compares with a direct dictionary over sliced native keys at half the
    length of the first row. The short controls expose per-call overheads.
    """
    if size < 1 or repeat < 1:
        raise ValueError('size and repeat must be positive')
    results = {}
    for name, rows in _fixtures(size).items():
        def native_sort():
            return sorted(range(len(rows)), key=rows.__getitem__)

        def native_plan():
            indices = native_sort()
            return indices, ordered_lcp(rows, indices)

        depth = (len(rows[0])+1)//2
        calls = {'sorted': native_sort, 'prefix_order': lambda: prefix_order(rows),
                 'sorted_plan': native_plan, 'prefix_plan': lambda: prefix_plan(rows),
                 'sliced_groups': lambda: _sliced_groups(rows, depth),
                 'prefix_groups': lambda: prefix_groups(rows, depth)}
        warm = {key: call() for key, call in calls.items()}
        perm, lengths = warm['prefix_plan']
        _require(warm['prefix_order'] == perm and sorted(perm) == list(range(size)), 'order')
        _require(lengths == _adjacent(rows, perm), 'candidate lengths')
        _require(sum(lengths) == sum(warm['sorted_plan'][1]), 'sorted objective')
        _require(warm['prefix_groups'] == warm['sliced_groups'], 'grouping objective')
        times = {key: [] for key in calls}
        for trial in range(repeat):
            # Alternate the measurement order to reduce drift.
            for key in (reversed(calls) if trial % 2 else calls):
                call = calls[key]
                begin = perf_counter_ns()
                actual = call()
                elapsed = perf_counter_ns() - begin
                _require(actual == warm[key], (key, 'repeatability'))
                times[key].append(elapsed)
                del actual
        med = {k: int(median(v)) for k, v in times.items()}
        results[name] = {'rows': size, 'adjacent_sum': sum(lengths), 'median_ns': med,
                         'order_speedup': round(med['sorted']/max(1, med['prefix_order']), 3),
                         'plan_speedup': round(med['sorted_plan']/max(1, med['prefix_plan']), 3),
                         'group_depth': depth,
                         'group_speedup': round(med['sliced_groups']/max(1, med['prefix_groups']), 3)}
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--benchmark', action='store_true')
    parser.add_argument('--size', type=int, default=768)
    parser.add_argument('--repeat', type=int, default=7)
    args = parser.parse_args()
    print(json.dumps(benchmark(args.size, args.repeat) if args.benchmark else run(),
                     indent=2, sort_keys=True))
