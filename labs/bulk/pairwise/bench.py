"""Small all-pairs CPU benchmark from packed input to exact joint tables."""
from __future__ import annotations

import argparse
import gc
from itertools import combinations
import platform
from random import Random
from statistics import median
from time import process_time_ns

if __package__:
    from .pairwise import Column, Joint, PairIndex
else:
    from pairwise import Column, Joint, PairIndex


def fixture(regime, size, width, groups, seed=24601):
    rng = Random(seed)
    full = (1 << size)-1
    masks = [full]+[rng.getrandbits(size) for _ in range(groups-1)]
    shared = rng.getrandbits(size) | rng.getrandbits(size)
    second = rng.getrandbits(size) | rng.getrandbits(size)
    known = full
    columns = []
    for _ in range(width):
        sample = rng.getrandbits(size) | rng.getrandbits(size)
        values = rng.getrandbits(size)
        if regime == 'complete':
            known = full
        elif regime == 'shared':
            known = shared
        elif regime == 'two_groups':
            known = second if len(columns) % 2 else shared
        elif regime == 'nested':
            known &= sample | rng.getrandbits(size)
        elif regime == 'independent':
            known = sample
        else:
            raise ValueError('unknown regime')
        columns.append(Column(size, known, known & values))
    return tuple(columns), tuple(masks)


def direct(columns, masks):
    """Three disjoint masks per column. Nine intersections once per pair."""
    full = (1 << columns[0].size)-1
    planes = [(x.true, x.known ^ x.true, full ^ x.known) for x in columns]
    result = []
    for i, j in combinations(range(len(planes)), 2):
        a, b, u = planes[i]
        x, y, v = planes[j]
        tt, tf, tu = a & x, a & y, a & v
        ft, ff, fu = b & x, b & y, b & v
        ut, uf, uu = u & x, u & y, u & v
        rows = tuple(Joint((tt & c).bit_count(), (tf & c).bit_count(), (tu & c).bit_count(),
                           (ft & c).bit_count(), (ff & c).bit_count(), (fu & c).bit_count(),
                           (ut & c).bit_count(), (uf & c).bit_count(), (uu & c).bit_count())
                     for c in masks)
        result.append((i, j, rows))
    return tuple(result)


def fixed_four(columns, masks):
    """Use true and false margins, with four population counts per output."""
    planes = [(x.true, x.known ^ x.true) for x in columns]
    sizes = tuple(c.bit_count() for c in masks)
    margins = [(tuple((t & c).bit_count() for c in masks),
                tuple((f & c).bit_count() for c in masks)) for t, f in planes]
    result = []
    for i, j in combinations(range(len(planes)), 2):
        a, b = planes[i]
        x, y = planes[j]
        p, q, r, s = a & x, a & y, b & x, b & y
        rows = []
        append = rows.append
        for c, n, lt, lf, rt, rf in zip(masks, sizes, *margins[i], *margins[j]):
            tt = (p & c).bit_count()
            tf = (q & c).bit_count()
            ft = (r & c).bit_count()
            ff = (s & c).bit_count()
            tu, fu = lt-tt-tf, lf-ft-ff
            append(Joint(tt, tf, tu, ft, ff, fu, rt-tt-ft, rf-tf-ff, n-rt-rf-tu-fu))
        result.append((i, j, tuple(rows)))
    return tuple(result)


def adaptive(columns, masks):
    return tuple(PairIndex(columns, masks).all_pairs())


def grouped(columns, masks):
    # Include restoring the exact reference order in the measured time.
    return tuple(sorted(PairIndex(columns, masks).grouped_pairs()))


def timings(data, repeats):
    functions = (direct, fixed_four, adaptive, grouped)
    expected = direct(*data)
    for run in functions[1:]:
        if run(*data) != expected:
            raise ValueError('joint count mismatch')
    elapsed = {run: [] for run in functions}
    setup = []
    was_enabled = gc.isenabled()
    gc.disable()
    try:
        for trial in range(repeats):
            start = process_time_ns()
            index = PairIndex(*data)
            setup.append(process_time_ns()-start)
            del index
            k = trial % len(functions)
            for run in functions[k:]+functions[:k]:
                start = process_time_ns()
                output = run(*data)
                elapsed[run].append(process_time_ns()-start)
                if output != expected:
                    raise ValueError('result changed between repetitions')
                del output
    finally:
        if was_enabled:
            gc.enable()
    return [median(t)/1e6 for t in [setup]+list(elapsed.values())]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rows', type=int, default=16384)
    ap.add_argument('--columns', type=int, default=12)
    ap.add_argument('--cohorts', type=int, default=16)
    ap.add_argument('--repeats', type=int, default=3)
    args = ap.parse_args()
    if min(args.rows, args.columns-1, args.cohorts, args.repeats) < 1:
        ap.error('use positive sizes and at least two columns')
    print('#', platform.python_implementation(), platform.python_version(), platform.machine(),
          'rows', args.rows, 'columns', args.columns, 'cohorts', args.cohorts,
          'repeats', args.repeats, 'seed', 24601)
    print('coverage', 'setup_ms', 'direct_ms', 'four_ms', 'adaptive_ms',
          'grouped_ms', 'direct_over_adaptive', 'four_over_adaptive', 'four_over_grouped',
          sep='\t')
    for regime in ('complete', 'shared', 'two_groups', 'nested', 'independent'):
        data = fixture(regime, args.rows, args.columns, args.cohorts)
        setup, base, four, fast, block = timings(data, args.repeats)
        print(regime, *(f'{t:.4f}' for t in (setup, base, four, fast, block)),
              f'{base/fast:.3f}', f'{four/fast:.3f}', f'{four/block:.3f}', sep='\t')


if __name__ == '__main__':
    main()
