"""Compare strict local JSON validators on synthetic rows. No network or disk I/O is timed."""
from __future__ import annotations

import argparse
import csv
from functools import lru_cache
from itertools import chain
import statistics
import sys
import time

if __package__:
    from .benchmarks import cases, scaling_cases, sensors, windows, prepare_baseline, prepare_reusing_decoder
    from .engine import Validator
else:
    from benchmarks import cases, scaling_cases, sensors, windows, prepare_baseline, prepare_reusing_decoder
    from engine import Validator

METHODS = ('loads', 'decoder', 'memo', 'full', 'lru', 'auto')
COUNTERS = ('hits', 'hot_hits', 'layout_hits', 'compact_hits', 'window_hits', 'fields_rechecked', 'full', 'evictions')


def _fresh(rows):
    # Avoid timed dictionary probes benefiting from an already computed hash
    # or object identity. Each validator sees a new batch of bytes each pass.
    return [memoryview(row).tobytes() for row in rows]


def _factory(method, spec, capacity):
    if method == 'loads':
        return prepare_baseline(spec), None
    if method == 'decoder':
        return prepare_reusing_decoder(spec), None
    if method in ('memo', 'equal'):
        return lru_cache(maxsize=capacity)(prepare_reusing_decoder(spec)), None
    if method == 'full':
        v = Validator(spec, cache_bytes=0)
    elif method == 'lru':
        v = Validator(spec, use_layout=False)
    else:
        v = Validator(spec)
    return v.validate, v


def _verify(name, answers, expected):
    if any(type(x) is not bool for x in answers) or answers != expected:
        raise RuntimeError(f'{name} gave an unexpected verdict')


def _measure(case, rounds, timer, forward=False):
    name, spec, payloads, expected = case
    # A separate, disjoint forward replay gives ordinary memoization
    # the extra 512 KiB the adaptive implementation can use for layouts.
    largest = max(1, max(map(len,payloads)))
    capacity = min(1024, (1 << 20)//largest)
    extra = min(1024, (3 << 19)//largest)
    if forward:
        if len(set(payloads)) != len(payloads):
            raise ValueError('forward stream contains duplicates')
        phases = [(payloads[:8], expected[:8]), (payloads[8:], expected[8:])]
        methods = ('loads','decoder','memo','equal','lru','auto')
    else:
        phases = [(payloads, expected)]*2
        methods = METHODS
    samples = {m: [[], []] for m in methods}
    counters = [None, None]
    for r in range(rounds):
        # Rotate the starting validator to reduce order effects.
        first = r % len(methods)
        for method in methods[first:]+methods[:first]:
            previous = {}
            for phase, (inputs, wanted) in enumerate(phases):
                batch = _fresh(inputs)
                begin = timer()
                if not phase:
                    execute, instance = _factory(method, spec, extra if method == 'equal' else capacity)
                answers = [execute(x) for x in batch]
                elapsed = timer()-begin
                samples[method][phase].append(elapsed/1e6)
                _verify(name+' '+method, answers, wanted)
                if method == 'auto':
                    current = instance.info()
                    stats = {k: current[k]-previous.get(k, 0) for k in COUNTERS}
                    if counters[phase] is not None and stats != counters[phase]:
                        raise RuntimeError('nondeterministic counters')
                    previous = current
                    counters[phase] = stats
            del execute, instance
    for phase, (inputs, wanted) in enumerate(phases):
        times = {m: statistics.median(samples[m][phase]) for m in methods}
        base = min(times['loads'], times['decoder'])
        label = 'cold' if phase==0 else ('forward' if forward else 'warm')
        metrics = {} if not forward else dict(memo_entries=capacity, equal_entries=extra,
                                             vs_equal=f"{times['equal']/times['auto']:.2f}")
        yield dict(case=name, phase=label, rows=len(inputs),
                   distinct=len(set(inputs)), input_bytes=sum(map(len, inputs)), valid=sum(wanted),
                   **{m+'_ms': f'{v:.4f}' for m, v in times.items()},
                   speedup=f"{base/times['auto']:.2f}",
                   vs_memo=f"{times['memo']/times['auto']:.2f}", **metrics, **counters[phase])


def _stream(case, rounds, timer, chunk, horizon):
    """Measure processing time and bytes taken when an invalid row can be dropped."""
    name, spec, payloads, expected = case
    for policy, early, stop in (('buffer', False, None), ('guard', True, None),
                                ('head', True, horizon)):
        samples = []
        previous = None
        for _ in range(rounds):
            # Account for one fresh local read per chunk, including the copy.
            rows = _fresh(payloads)
            start = timer()
            validator = Validator(spec)
            answers = []
            read = rejected = 0
            for data in rows:
                stream = validator.stream(early=early, horizon=stop)
                for pos in range(0, len(data), chunk):
                    part = data[pos:pos+chunk]
                    read += len(part)
                    if not stream.feed(part):
                        rejected += 1
                        break
                answers.append(stream.finish())
            samples.append((timer()-start)/1e6)
            _verify(name+' '+policy, answers, expected)
            if previous is not None and previous != (read, rejected):
                raise RuntimeError('nondeterministic streams')
            previous = read, rejected
        total = sum(map(len, payloads))
        yield dict(case=name, policy=policy, rows=len(rows), chunk=chunk,
                   horizon='all' if stop is None and early else (stop or 0),
                   ms=f'{statistics.median(samples):.4f}', bytes_offered=total, bytes_taken=read,
                   taken_pct=f'{100*read/total:.2f}', rejected_before_finish=rejected)


def _setup(case, rounds, timer):
    """Separate schema setup, first row, second row with training, and reuse."""
    name, spec, payloads, expected = case
    samples = []
    for _ in range(rounds):
        batch = _fresh(payloads)
        start = timer()
        validator = Validator(spec)
        built = timer()
        first = validator.validate(batch[0])
        seeded = timer()
        second = validator.validate(batch[1])
        trained = timer()
        later = [validator.validate(x) for x in batch[2:]]
        end = timer()
        _verify(name, [first, second]+later, expected)
        samples.append((built-start, seeded-built, trained-seeded, (end-trained)/(len(batch)-2)))
        info = validator.info()
        del validator
    times = [statistics.median(column)/1000 for column in zip(*samples)]
    yield dict(case=name, rows=len(batch), schema_us=f'{times[0]:.2f}', first_us=f'{times[1]:.2f}',
               second_us=f'{times[2]:.2f}', later_per_row_us=f'{times[3]:.2f}',
               exact=info['hits'], layout=info['layout_hits'], layout_bytes=info['layout_bytes'])


def _all():
    return chain(cases(), scaling_cases(), sensors(), windows())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rounds', type=int, default=3)
    p.add_argument('--suite', choices=('rows','scale','stream','sensors','windows','setup','all','forward'), default='rows')
    p.add_argument('--timer', choices=('cpu','wall'), default='cpu')
    p.add_argument('--cases', nargs='+', help='run only specific case names')
    p.add_argument('--chunk', type=int, default=128, help='stream chunk size')
    p.add_argument('--horizon', type=int, default=64, help='bytes checked by the head policy')
    p.add_argument('--csv', action='store_true')
    a = p.parse_args()
    if min(a.rounds, a.chunk) < 1 or a.horizon < 0:
        p.error('rounds and chunk must be positive and horizon nonnegative')
    timer = time.process_time_ns if a.timer == 'cpu' else time.perf_counter_ns
    selected = set(a.cases or [])
    if a.suite == 'stream' and not selected:
        selected = {'inventory-fixed-edit', 'inventory-wrong-first', 'inventory-wrong-last'}
    if a.suite == 'forward':
        inputs = scaling_cases(sizes=(1024,), count=24)
    elif a.suite == 'setup':
        inputs = scaling_cases(sizes=(32, 256, 1024), styles=('fixed','moving'))
    else:
        inputs = {'scale':scaling_cases, 'sensors':sensors, 'windows':windows,
                  'all':_all}.get(a.suite, cases)()
    rows = []
    seen = set()
    for case in inputs:
        if selected and case[0] not in selected:
            continue
        seen.add(case[0])
        if a.suite == 'stream':
            rows.extend(_stream(case, a.rounds, timer, a.chunk, a.horizon))
        elif a.suite == 'setup':
            rows.extend(_setup(case, a.rounds, timer))
        else:
            rows.extend(_measure(case, a.rounds, timer, a.suite == 'forward'))
    if selected-seen:
        p.error('unknown cases '+', '.join(sorted(selected-seen)))
    if a.csv:
        writer = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    else:
        units = 'microseconds per stage or row' if a.suite == 'setup' else 'milliseconds per batch'
        print('Timer', a.timer, 'median of', a.rounds, 'rounds,', units)
        keys = list(rows[0])
        widths = {k:max(len(k), max(len(str(row[k])) for row in rows)) for k in keys}
        print('  '.join(k.ljust(widths[k]) for k in keys))
        for row in rows:
            print('  '.join(str(row[k]).ljust(widths[k]) for k in keys))


if __name__ == '__main__':
    main()
