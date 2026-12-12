"""Compare tape engines on deterministic synthetic workloads.

Try python3 bench.py --steps 1000000 --trials 4 --batch 2
Use --case NAME to time a single workload and --binary PATH to reuse a build.
"""
import argparse
from dataclasses import replace
from pathlib import Path
from statistics import median
from subprocess import CalledProcessError
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from tape import ENGINES, MAX_STEPS, build, run_many
from workloads import cases, expected

FIELDS = ('steps', 'state', 'head', 'low', 'high', 'ones', 'tape')
COUNTERS = ('steps', 'literal', 'cached', 'repeated', 'cycles', 'affine', 'work', 'visits')


def check(engine, queries, rows, oracle):
    if len(rows) != len(queries) or len(oracle) != len(queries):
        raise RuntimeError(f'{engine} returned an incorrect number of results')
    for q, row, ref in zip(queries, rows, oracle):
        if row.name != q.name:
            raise RuntimeError(f'{engine} query order differs at {q.name}')
        for field in FIELDS:
            if getattr(row, field) != getattr(ref, field):
                raise RuntimeError(f'{engine} disagrees on {q.name} at {q.steps} steps, field {field}')


def horizon(binary, steps, width):
    fields = FIELDS + COUNTERS[1:]
    print(f'# Fresh auto process per case. Width {width}, work cap 250000. Formula checks use summaries.')
    print('case', 'horizon', 'status', 'endpoint', *fields, sep='\t')
    for q in cases(steps):
        try:
            rows = run_many(binary, [q], engine='auto', width=width, output='summary', work=250_000)
        except RuntimeError as exc:
            if str(exc) != 'row 1: work limit exceeded':
                raise
            print(q.name, steps, 'CAP', 'unverified', *(['-'] * len(fields)), sep='\t')
            continue
        check('auto', [q], rows, [expected(q, summary=True)])
        print(q.name, steps, 'OK', 'verified', *(getattr(rows[0], k) for k in fields), sep='\t')


def benchmark(binary, workload, width, trials, batch):
    short = [replace(q, steps=min(q.steps, 4096)) for q in workload]
    truth = [expected(q) for q in short]
    for engine in ENGINES:
        rows = run_many(binary, short, engine=engine, width=width, output='full')
        check(engine, short, rows, truth)

    queries = workload * batch
    truth = [expected(q, summary=True) for q in workload] * batch
    times = {e: [] for e in ENGINES}
    first = {}
    for i in range(trials):
        # Rotate the launch order. Every engine goes first once per four rounds.
        j = i % len(ENGINES)
        for engine in ENGINES[j:] + ENGINES[:j]:
            start = perf_counter_ns()
            rows = run_many(binary, queries, engine=engine, width=width, output='summary')
            times[engine].append((perf_counter_ns()-start)/1e6)
            first.setdefault(engine, rows)
            check(engine, queries, rows, truth)

    print('# Untimed full tapes checked through min(request, 4096) against workload oracles.')
    print('# Timed summaries checked against independent formulas. Each batch starts a fresh process.')
    print(f'# Width {width}, {trials} trials, {batch} copies of each case per batch.')
    print('# Counters below sum all copies of each case in the first timed batch.')
    print('case', 'engine', *COUNTERS, sep='\t')
    for i, case in enumerate(workload):
        for engine in ENGINES:
            group = first[engine][i::len(workload)]
            totals = [sum(getattr(row, key) for row in group) for key in COUNTERS]
            print(case.name, engine, *totals, sep='\t')

    print('# Wall time includes process launch, input and output. Increase --batch for short runs.')
    print('engine', 'queries', 'actual_steps', 'median_ms', 'min_ms', 'max_ms',
          'Msteps_per_s', 'speedup_vs_literal', sep='\t')
    count = sum(r.steps for r in first['literal'])
    baseline = median(times['literal'])
    for engine, values in times.items():
        ms = median(values)
        print(engine, len(queries), count, f'{ms:.3f}', f'{min(values):.3f}', f'{max(values):.3f}',
              f'{count/(1000*ms):.3f}', f'{baseline/ms:.3f}', sep='\t')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', type=Path)
    parser.add_argument('--steps', type=int, default=1_000_000)
    parser.add_argument('--horizon', type=int, help='check all cases with auto at this horizon, without timing')
    parser.add_argument('--width', type=int, default=12, choices=range(1, 17))
    parser.add_argument('--trials', type=int, default=4)
    parser.add_argument('--batch', type=int, default=2)
    parser.add_argument('--case', choices=[q.name for q in cases(0)])
    args = parser.parse_args()
    if args.steps < 0 or min(args.batch, args.trials) < 1:
        parser.error('steps must be nonnegative and batch and trials must be positive')
    if args.horizon is not None:
        if not 0 <= args.horizon <= MAX_STEPS:
            parser.error(f'horizon must be between 0 and {MAX_STEPS}')
        if args.case:
            parser.error('--horizon checks all cases and cannot be combined with --case')
    try:
        with TemporaryDirectory() as directory:
            binary = args.binary.resolve() if args.binary else build(Path(directory))
            if args.horizon is not None:
                horizon(binary, args.horizon, args.width)
            else:
                jobs = [q for q in cases(args.steps) if not args.case or args.case == q.name]
                benchmark(binary, jobs, args.width, args.trials, args.batch)
    except (OSError, ValueError, RuntimeError, CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
