"""Run all deterministic codec, frame, query and CLI checks."""
import io
import json
import math
import random
import zlib

if __package__:
    from . import (baselines, column_tests, columnpack, compact, grouped_tests, indexed,
                   jsonio, periodic, phase, rowpack_tests, samples, treepack_tests)
else:
    import baselines
    import column_tests
    import columnpack
    import compact
    import grouped_tests
    import indexed
    import jsonio
    import periodic
    import phase
    import rowpack_tests
    import samples
    import treepack_tests


def _serialize(v):
    # Ordered JSON text distinguishes signed zero, 1 vs 1.0 and false vs 0.
    return json.dumps(v, ensure_ascii=False, allow_nan=False,
                      separators=(',', ':')).encode('utf-8')


def _reject(f, *args):
    try:
        f(*args)
    except (TypeError, ValueError, IndexError, KeyError):
        return
    raise AssertionError(f'expected refusal from {f.__name__}')


def _check(v):
    expected = _serialize(v)
    forms = compact.variants(v)
    assert forms['json'] == expected
    for name, data in forms.items():
        assert _serialize(compact.unpack(data)) == expected
        assert compact.format_of(data) == name
        assert compact.pack(v, name) == data
    if columnpack.applicable(v):
        assert _serialize(compact.unpack(compact.pack(v, 'flat'))) == expected
        frame = compact.pack(v, 'indexed')
        assert _serialize(compact.unpack(frame)) == expected
        for src in (frame, io.BytesIO(frame)):
            t = indexed.IndexedTable(src)
            t.check()
            assert t.bytes_read == len(frame)
            assert _serialize(list(t.records())) == expected
    best = compact.pack(v)
    archive = compact.pack(v, 'archive')
    assert len(best) == min(map(len, forms.values()))
    assert len(archive) == min(len(best), *[5+len(zlib.compress(x, 6)) for x in forms.values()])
    for data in (best, archive):
        assert _serialize(compact.unpack(data)) == expected
    assert _serialize(v) == expected


def _values():
    yield from samples.cases().values()
    atoms = [None, 0, False, True, 1, -1, -0.0, 0.0, 1.0, 5e-324,
             1.7976931348623157e308, 10**90, -10**108, '', '"', '\n',
             'SJ1C\n', '𝄞', '中', 'e\u0301', 'é', '🔄', '~', '|', '@']
    yield from atoms
    yield from [[], {}, [{}], [{}, {}, {}], {'~': ['@', 3, None]},
                ['rp1', 'd', [], [], [], []], {'0': '0', '': [False, 0]}]
    rng = random.Random(730121)
    names = ['', '🔄', 'k', 'one', '~', 'b\n', '第', 'a', '0']

    def draw(depth):
        if depth == 0 or rng.random() < .55:
            return rng.choice(atoms)
        if rng.random() < .5:
            return [draw(depth-1) for _ in range(rng.randrange(5))]
        keys = rng.sample(names, rng.randrange(5))
        return {k: draw(depth-1) for k in keys}

    for _ in range(90):
        yield draw(4)
    for _ in range(72):
        keys = rng.sample(names, rng.randrange(1, 7))
        rows = []
        for _ in range(rng.randrange(1, 17)):
            fields = keys if rng.random() < .8 else rng.sample(keys, rng.randrange(len(keys)+1))
            rows.append({name: draw(2) for name in fields})
        yield rows


def malformed():
    cyclic = []
    cyclic.append(cyclic)
    for x in (cyclic, math.nan, math.inf, -math.inf, {'a': (1,)}, {0: 'x'},
              '\ud800', b'no', {1, 2}):
        _reject(compact.pack, x)
    for bad in (b'', b'SJ1X\n[]', b'SJ1Z\n', b'SJ1Z\nnot zlib', b'SJ1R\n{}',
                b'SJ1C\n[1,{"x":["d",[],"9"]}]', b'SJ1I\n[1,{}]\n0',
                b'{"x":1,"x":2}', b'NaN', b'-Infinity', b'1e400', b'\xff',
                b'"\\udfff"', b'[{"x":1,"\\u0078":2}]', b'SJ1T\n{"~":["!"]}'):
        _reject(compact.unpack, bad)
    ok = compact.MAGIC['zlib'] + zlib.compress(b'null')
    assert compact.unpack(ok) is None
    for bad in (ok[:-1], ok + b'0', compact.MAGIC['zlib']+zlib.compress(ok)):
        _reject(compact.unpack, bad)
    _reject(compact.pack, [], 'unknown')
    _reject(compact.pack, [{'a': 1}, {'b': 2}], 'columns')
    _reject(compact.pack, ['A'], 'rows')
    for x in ([{'a': float('nan')}], [{1: 3}], [{'x': (1,)}], [{'a': 1}, {'b': 2}]):
        _reject(compact.pack, x, 'flat')


def large_virtual_table():
    # Arithmetic checks on a small descriptor. These do not allocate n rows.
    n = 10**12+1
    wire = [n, {'seq': ['+', 15, -2], 'zone': ['p', 3, 'A', 'B'],
                'constant': ['=', 17], 'spike': ['m', 0, 69, 12, n-1, -3]}]
    for t in (columnpack.Table(wire), indexed.IndexedTable(indexed.frame(wire))):
        assert t.n == n
        assert t['seq'].sum_int() == n*(15-(n-1))
        assert t['seq'].count(-1) == 1 and t['seq'].count(-1.0) == 0
        assert t['zone'].count('A') == 3*(n//6) + min(3, n % 6)
        assert t['constant'].sum_int() == 17*n
        assert t['spike'].sum_int() == 9
        assert t.row(n-1, ['spike', 'seq']) == {'spike': -3, 'seq': 15-2*(n-1)}
    _reject(lambda: columnpack.Table(wire, max_cells=500))
    _reject(lambda: indexed.IndexedTable(indexed.frame(wire), max_cells=500))


def periodic_controls():
    """Recheck the ramp identity and the independent optimized control."""
    rng = random.Random(733177)
    for _ in range(640):
        n, a = rng.randrange(22), rng.randrange(24)
        m, c = rng.randrange(1, 31), rng.randrange(51)
        direct = sum(sum(range(a*i+c-m, 0, -m)) for i in range(n))
        assert periodic.ramps(n, a, m, c) == direct
        width, span = rng.randrange(1, 25), rng.randrange(1, 24)
        labels = [rng.choice(('n', 's', 'e', 'w')) for _ in range(rng.randrange(1, 8))]
        amounts = [rng.randrange(-20, 21) for _ in range(rng.randrange(1, 9))]
        length = rng.randrange(802)
        expected = {}
        for i in range(length):
            label = labels[i//width % len(labels)]
            expected[label] = expected.get(label, 0) + amounts[i//span % len(amounts)]
        for method in (phase.phase, periodic._sweep, periodic._boundaries, periodic.sum_periodic):
            got = method(length, width, labels, span, amounts)
            assert list(got.items()) == list(expected.items())


def commands():
    def run(data, *args):
        return compact._run(compact._parser().parse_args(args), io.BytesIO(data))

    value = [{'number': 10-i, 'name': '階' if i%3 else 'a'} for i in range(20)]
    raw = _serialize(value)
    for mode in compact.MODES:
        assert run(run(raw, 'pack', '--mode', mode), 'unpack') == raw
    frame = run(raw, 'pack', '--mode', 'indexed')
    assert run(frame, 'row', '2', 'name') == _serialize({'name': '階'})
    assert run(frame, 'sum-int', 'number') == b'10'
    assert run(frame, 'count', 'name', '"a"') == b'7'
    assert run(frame, 'sum-by', 'name', 'number') == _serialize({'a': 7, '階': 3})
    assert run(frame, 'project', 'name') == _serialize([{'name': r['name']} for r in value])
    assert _serialize(jsonio.loads('{"a":-0.0}')) == b'{"a":-0.0}'


def main():
    if not __debug__:
        raise RuntimeError('run without -O')
    count = baselines.self_test()
    print('verified baseline round trips', count)
    rowpack_tests.run_tests()
    print('rowpack checks passed')
    treepack_tests.run_tests()
    print('treepack checks passed')
    column_tests.run_tests()
    print('column and indexed checks passed')
    grouped_tests.run_tests()
    periodic_controls()
    print('grouped aggregate checks and 640 ramp and control cases passed')
    total = 0
    for v in _values():
        _check(v)
        total += 1
    malformed()
    large_virtual_table()
    commands()
    print('verified frame and minimum-size checks', total)
    print('malformed input, virtual table and command checks passed')


if __name__ == '__main__':
    main()
