"""Reproducible size, end-to-end CPU/wall time and selective-read comparisons."""
import argparse
from collections import defaultdict
import json
import platform
import random
import statistics
import sys
import time
import zlib

if __package__:
    from . import baselines, columnpack, compact, grouped, indexed, periodic, phase, samples
    from .jsonio import dumps
else:
    import baselines, columnpack, compact, grouped, indexed, periodic, phase, samples
    from jsonio import dumps


def mixed(rows):
    """A balance of high-cardinality, irregular, repeated and sequential data."""
    rng = random.Random(721309)
    colors = ('teal', 'navy', 'lime', 'red', 'gold')
    return [{
        'record_number': 970031+7*i,
        'item': f'unit-{i:08d}',
        'batch_color': rng.choice(colors),
        'price_cents': rng.randrange(120, 40001),
        'units': rng.randrange(1, 8),
        'adjustment': 0 if rng.random() > .037 else rng.randrange(-10, 11),
        'note': f'{rng.getrandbits(96):024x}',
        'location': f'w{rng.randrange(1,31)}',
        'returned': rng.random() < .055,
        'closed': i < rows*3//4,
    } for i in range(rows)]


def _verified(value, decoded):
    if dumps(value) != dumps(decoded):
        raise AssertionError('encoding changed a value, type or key order')


def sizes(value):
    """Actual byte lengths, including all frame and internal dictionary bytes."""
    plain = dumps(value)
    out = {}
    for name, text in baselines.variants(value).items():
        _verified(value, baselines.recover(name, text))
        out[name] = len(text.encode('utf-8'))
    zipped = zlib.compress(plain, 6)
    _verified(value, json.loads(zlib.decompress(zipped)))
    out['zlib6'] = len(zipped)
    choices = compact.variants(value)
    for name, frame in choices.items():
        _verified(value, compact.unpack(frame))
        out[name] = len(frame)
    for name in ('auto', 'archive', 'indexed', 'flat'):
        if name in ('indexed', 'flat') and not columnpack.applicable(value):
            continue
        data = compact.pack(value, name)
        _verified(value, compact.unpack(data))
        out[name] = len(data)
        if name == 'auto':
            if len(data) != min(map(len, choices.values())):
                raise AssertionError('wrong minimum')
            out['selected'] = compact.format_of(data)
    return out


def measure(f, trials, timer):
    """Median microseconds per operation. A warm-up picks the inner count."""
    start = timer()
    f()
    elapsed = max(1, timer()-start)
    loops = max(1, min(4096, 1000000//elapsed))
    samples_ns = []
    for _ in range(trials):
        start = timer()
        for _ in range(loops):
            f()
        samples_ns.append((timer()-start)/loops)
    return statistics.median(samples_ns)/1000


def methods(value):
    """The JSON and zlib controls use stdlib C paths and skip extra validation."""
    yield 'json', lambda: dumps(value), json.loads
    yield 'zlib6', lambda: zlib.compress(dumps(value), 6), lambda b: json.loads(zlib.decompress(b))
    for name in ('headers', 'typed_csv', 'sparse', 'dictionary'):
        if baselines.encode(name, value) is not None:
            yield (name, lambda name=name: baselines.encode(name, value).encode('utf-8'),
                   lambda b, name=name: baselines.recover(name, b.decode('utf-8')))
    modes = ['tree', 'auto', 'archive']
    if type(value) is list and all(type(r) is dict for r in value):
        modes.insert(0, 'rows')
    if columnpack.applicable(value):
        modes.extend(('flat', 'columns', 'indexed'))
    for name in modes:
        yield name, lambda name=name: compact.pack(value, name), compact.unpack


def timings(name, value, trials, timer):
    print(f'\nFull round trip for {name}. Timings are per operation.')
    print(f'{"method":<13}{"bytes":>10}{"encode_us":>15}{"decode_us":>15}')
    for label, enc, dec in methods(value):
        data = enc()
        _verified(value, dec(data))
        te = measure(enc, trials, timer)
        td = measure(lambda: dec(data), trials, timer)
        print(f'{label:<13}{len(data):>10}{te:>15.2f}{td:>15.2f}')


def queries(rows, trials, timer):
    raw = dumps(rows)
    zipped = zlib.compress(raw, 6)
    data = compact.pack(rows, 'indexed')
    split = {k: dumps([row[k] for row in rows]) for k in rows[0]}
    warm = indexed.IndexedTable(data)
    print(f'\nSelective queries on {len(rows)} mixed records, in-memory bytes')
    print(f'JSON {len(raw)} B, zlib6 {len(zipped)} B, indexed {len(data)} B, '
          f'separate JSON arrays {sum(map(len,split.values()))} B plus field directory')
    print('All timings are median microseconds. Read_B includes the index header.')
    print(f'{"task":<16}{"read_B":>10}{"JSON":>11}{"zlib6":>11}{"split":>11}'
          f'{"index":>11}{"parsed":>11}{"cached":>11}{"JSON/index":>12}')

    def bench(label, byte_json, split_json, access):
        expected = byte_json(rows)
        table = indexed.IndexedTable(data)
        _verified(expected, access(table))
        functions = [
            lambda: byte_json(json.loads(raw)),
            lambda: byte_json(json.loads(zlib.decompress(zipped))),
            lambda: split_json(split),
            lambda: access(indexed.IndexedTable(data)),
            lambda: byte_json(rows),
            lambda: access(warm),
        ]
        for f in functions:
            _verified(expected, f())
        times = [measure(f, trials, timer) for f in functions]
        print(f'{label:<16}{table.bytes_read:>10}' +
              ''.join(f'{t:>11.3f}' for t in times) + f'{times[0]/times[3]:>11.2f}x')

    for key in ('record_number', 'price_cents'):
        bench('sum '+key.split('_')[0],
              lambda rs: sum(r[key] for r in rs),
              lambda fs: sum(json.loads(fs[key])),
              lambda t: t[key].sum_int())
    bench('count teal',
          lambda rs: sum(r['batch_color'] == 'teal' for r in rs),
          lambda fs: json.loads(fs['batch_color']).count('teal'),
          lambda t: t['batch_color'].count('teal'))
    bench('count returned',
          lambda rs: sum(r['returned'] is True for r in rs),
          lambda fs: json.loads(fs['returned']).count(True),
          lambda t: t['returned'].count(True))
    pos = len(rows)//2
    fields = ('item', 'adjustment')
    bench('two cells',
          lambda rs: {k: rs[pos][k] for k in fields},
          lambda fs: {k: json.loads(fs[k])[pos] for k in fields},
          lambda t: t.row(pos, fields))
    bench('note lookup',
          lambda rs: rs[pos]['note'],
          lambda fs: json.loads(fs['note'])[pos],
          lambda t: t['note'][pos])


def periodic_benchmark(trials, timer):
    """Compare arithmetic, two optimized pattern controls and a real row scan."""
    labels = ('east', 'west', 'east', 'south')
    values = (13, -5, 4)

    def scan(rows):
        out = defaultdict(int)
        for record in rows:
            out[record['station']] += record['reading']
        return dict(out)

    print('\nPeriodic grouped sums. Times are median microseconds per call.')
    print('Labels', labels, 'amounts', values)
    print('All descriptor algorithms receive widths and pattern slots directly.')
    print('Fresh indexed queries open a prebuilt frame and parse both fields.')
    for n, a, b, actual in ((8192, 17, 43, True), (350012531, 10007, 13627, False),
                             (6000000125331, 1000003, 1414213, False)):
        args = n, a, labels, b, values
        print('\n' + ('materialized' if actual else 'virtual'), 'rows', n,
              'label width', a, 'measure width', b)
        wire = [n, {'station': ['p', a, *labels], 'reading': ['p', b, *values]}]
        data = indexed.frame(wire)
        expected = phase.phase(*args)
        arithmetic = lambda: periodic.sum_periodic(*args)
        query = lambda: grouped.sum_by(indexed.IndexedTable(data), 'station', 'reading')
        for f in (arithmetic, query):
            _verified(expected, f())
        print('Result', expected)
        print('Indexed bytes', len(data))
        if actual:
            rows = [{'station': labels[i//a % len(labels)],
                     'reading': values[i//b % len(values)]} for i in range(n)]
            raw = dumps(rows)
            build = lambda: compact.pack(rows, 'indexed')
            if build() != data:
                raise AssertionError('physical data did not reproduce the descriptors')
            _verified(expected, scan(rows))
            _verified(rows, compact.unpack(data))
            print('Raw JSON bytes', len(raw), 'zlib6 bytes', len(zlib.compress(raw, 6)))
            print('Build index from dicts %.3f' % measure(build, trials, timer))
            print('Build index and query once %.3f' % measure(
                lambda: grouped.sum_by(indexed.IndexedTable(build()), 'station', 'reading'),
                trials, timer))
            print('Scan existing dicts %.3f' % measure(lambda: scan(rows), trials, timer))
            print('Parse raw and scan %.3f' % measure(lambda: scan(json.loads(raw)), trials, timer))
        else:
            print('Descriptor framing only %.3f' % measure(lambda: indexed.frame(wire), trials, timer))
        if n <= 10**9:
            _verified(expected, periodic.sweep(*args))
            print('Folded prefix sweep %.3f' % measure(lambda: periodic.sweep(*args), trials, timer))
        else:
            print('Folded prefix sweep omitted for this large virtual case')
        phase_time = measure(lambda: phase.phase(*args), trials, timer)
        arith_time = measure(arithmetic, trials, timer)
        print('Near-aligned stride control %.3f' % phase_time)
        print('Arithmetic dispatcher %.3f' % arith_time)
        print('Fresh indexed query %.3f' % measure(query, trials, timer))
        print('Stride control / arithmetic %.2fx' % (phase_time/arith_time))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--trials', type=int, default=5)
    ap.add_argument('--scale', type=int, default=1)
    ap.add_argument('--rows', type=int, default=768)
    ap.add_argument('--clock', choices=('wall', 'cpu'), default='wall')
    subset = ap.add_mutually_exclusive_group()
    subset.add_argument('--sizes-only', action='store_true')
    subset.add_argument('--periodic-only', action='store_true')
    args = ap.parse_args(argv)
    if min(args.trials, args.scale, args.rows) < 1:
        ap.error('trials, scale and rows must be positive')
    timer = time.perf_counter_ns if args.clock == 'wall' else time.process_time_ns
    print('Python', '.'.join(map(str,sys.version_info[:3])), platform.system(),
          platform.machine(), 'zlib', zlib.ZLIB_RUNTIME_VERSION)
    print('scale', args.scale, 'mixed rows', args.rows, 'trials', args.trials, 'clock', args.clock)
    if args.periodic_only:
        periodic_benchmark(args.trials, timer)
        return
    values = samples.cases(args.scale)
    values['mixed'] = mixed(args.rows)
    labels = ('json', 'headers', 'typed_csv', 'sparse', 'dictionary', 'zlib6',
              'flat', 'rows', 'columns', 'tree', 'auto', 'archive', 'indexed', 'selected')
    print('\nEncoded bytes. A dash means that format is inapplicable.')
    print(f'{"fixture":<19}' + ''.join(f'{x:>11}' for x in labels))
    for name, value in values.items():
        lengths = sizes(value)
        print(f'{name:<19}' + ''.join(f'{lengths.get(k,"-"):>11}' for k in labels))
    if not args.sizes_only:
        for name in ('telemetry', 'nested_orders', 'mixed'):
            timings(name, values[name], args.trials, timer)
        queries(values['mixed'], args.trials, timer)
        periodic_benchmark(args.trials, timer)


if __name__ == '__main__':
    main()
