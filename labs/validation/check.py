"""Run the local correctness suite. Python 3.10+, standard library."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path

if __package__:
    from . import adversarial, benchmarks, differential, test_prefix, test_stack, rows
    from .engine import Validator
else:
    import adversarial
    import benchmarks
    import differential
    import test_prefix
    import test_stack
    import rows
    from engine import Validator


def need(test, why):
    if not test:
        raise AssertionError(why)


def bounded_cache():
    schema = {'type': 'integer', 'minimum': 0}
    v = Validator(schema, max_entries=2, cache_bytes=5)
    tests = [(b'1', True), (b'-3', False), (b'1', True), (b'234', True),
             (b'1', True), (b'-3', False), (b'-3', False), (b'134589', True)]
    for data, expected in tests:
        need(v.validate(data) is expected, 'incorrect cache value')
        info = v.info()
        need(info['entries'] <= 2 and info['payload_bytes'] <= 5, 'capacity exceeded')
    need(info['hits'] == 3 and info['evictions'] == 2, 'incorrect LRU order')
    v.clear()
    need(not any(v.info().values()), 'clear left retained state')
    schema['minimum'] = 10000
    need(v.validate(b'7') and not Validator(schema).validate(b'7'), 'caller mutation leaked')
    disabled = Validator({'type':'null'}, cache_bytes=0)
    need(disabled.validate(b'null') and disabled.validate(b'null'), 'null rejected')
    need(disabled.info()['entries'] == 0 and disabled.info()['full'] == 2, 'disabled cache reused')
    return len(tests)


def rows_and_streams():
    root = Path(__file__).resolve().parent
    spec = json.loads((root/'stock.schema.json').read_text(encoding='utf-8'))
    source = (root/'stock.ndjson').read_bytes()
    v = Validator(spec)
    dst = BytesIO()
    need(rows.process(v, BytesIO(source), dst) == (5, 3), 'stock totals')
    need(dst.getvalue() == b'true\ntrue\nfalse\ntrue\nfalse\n', 'stock rows')
    dst = BytesIO()
    rows.process(v, BytesIO(source), dst, 'keep')
    need(dst.getvalue().splitlines() == [source.splitlines()[i] for i in (0,1,3)], 'keep')
    edge = b'1\n0\r\n\n'+b'1'*150000+b'\n12\n34\n0'
    need(list(rows.lines(BytesIO(edge), 2)) == [b'1',b'0\r',b'',None,b'12',b'34',b'0'],
         'length limit or LF synchronization')
    need(list(rows.lines(BytesIO(b'\nx\n\n'), 0)) == [b'',None,b''], 'zero limit')
    dst = BytesIO()
    rows.process(Validator({'type':'integer'}, max_bytes=2), BytesIO(edge), dst, 'summary')
    need(json.loads(dst.getvalue())['valid'] == 5, 'summary mismatch')
    decisions = 0
    for data in [*source.splitlines(), b'', b'[]', b'{"sku":"\xf0\x9f\x93\xa6","count":1e-1}',
                 b'{"sku":"\xf0\x9f\x93\xa6","count":2e2}', b'{"sku":"a","count":true}']:
        expected = differential.oracle(spec, data)
        for horizon in (0, 1, 8, 9, 10, 11, 12, 16, 31, None):
            for width in (1, 5, 128):
                stream = v.stream(horizon=horizon)
                for chunk in differential.chunks(data, [width]):
                    result = stream.feed(chunk)
                    need(result or not expected, 'premature rejection at guard boundary')
                need(stream.finish() is expected, 'stream verdict')
                decisions += 1
    return decisions


def concurrent():
    schema = {'type':'object', 'properties':{'item':{'type':'integer','minimum':0}},
              'required':['item']}
    v = Validator(deepcopy(schema), max_entries=4, cache_bytes=4096)
    payloads = [b'{"padding":"'+b'a'*900+b'","item":'+str(i).encode()+b'}' for i in range(-4,12)]
    wanted = [differential.oracle(schema,x) for x in payloads]
    schema['properties']['item']['minimum'] = 1000

    def worker(index):
        for _ in range(2):
            for j in range(len(payloads)):
                k = (j+index)%len(payloads)
                stream = v.stream(horizon=17)
                stream.feed(payloads[k][:30])
                need(v.validate(payloads[k]) is wanted[k], 'concurrent verdict')
                stream.feed(payloads[k][30:])
                need(stream.finish() is wanted[k], 'concurrent stream')
        return 4*len(payloads)

    with ThreadPoolExecutor(max_workers=3) as pool:
        return sum(pool.map(worker, range(3)))


def workload_checks():
    count = 0
    for name, spec, data, expected in benchmarks.cases():
        for factory in (benchmarks.prepare_baseline, benchmarks.prepare_reusing_decoder):
            test = factory(spec)
            need([test(row) for row in data] == expected, f'baseline mismatch in {name}')
        v = Validator(spec)
        for _ in (0, 1):
            need([v.validate(row) for row in data] == expected, f'verdict mismatch in {name}')
            info = v.info()
            need(info['payload_bytes'] <= 1 << 20 and info['layout_bytes'] <= 1 << 19,
                 'retained payload bound')
            if name in ('inventory-fixed-edit', 'inventory-moving-edit'):
                need(info['layout_hits'] >= len(data)-2, 'no field reuse')
        count += len(data)
    return count


def moving_rows():
    count = 0
    for generate in (benchmarks.sensors, benchmarks.windows):
        for name, schema, data, expected in generate():
            v = Validator(schema)
            values = [v.validate(row) for row in data]
            need(values == expected == [differential.oracle(schema,x) for x in data],
                 'array workload mismatch')
            if '-shift' in name and name.startswith('window-'):
                amount = int(name.rsplit('-shift',1)[1])
                m = len(data)-2
                info = v.info()
                need(info['window_hits'] == m and info['fields_rechecked'] == m*amount,
                     'unexpected sliding window coverage')
            count += len(data)
    return count


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--sweep', action='store_true', help='additional token and layout mutations')
    args = ap.parse_args()
    for label, test in [('LRU sequence',bounded_cache), ('stream verdicts',rows_and_streams),
                        ('concurrent verdicts',concurrent), ('prefix streams',test_prefix.run),
                        ('stack fallback checks',test_stack.run),
                        ('differential verdicts',differential.run), ('adversarial checks',adversarial.run),
                        ('benchmark rows',workload_checks)]:
        print(label, test())
    if args.sweep:
        print('Array rows', moving_rows())
        print('Local I/O', differential.local_io())
        print('Mutation sweep', adversarial.sweep())
    print('All checks passed')


if __name__ == '__main__':
    main()
