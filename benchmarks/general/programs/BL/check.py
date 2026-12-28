"""Independent interpreter and contract checks for ordered rules."""

from itertools import product
from random import Random

from trial import cases, direct, label, optimized, strong


def _oracle(job):
    kind, _, rules, batches = job
    output = []
    for pos, delete, new, records in batches:
        rules = rules[:pos] + new + rules[pos+delete:]
        for data, initial in records:
            matches = [op for guard, op in rules
                       if all(data[k] == v for k, v in guard)]
            if kind == 'route':
                output.append(matches[0] if matches else initial)
            elif kind == 'price':
                balance = initial
                lines = []
                for code, rate, flat in matches:
                    adjustment = (balance * rate + 5000) // 10000
                    balance = max(0, balance + adjustment + flat)
                    lines.append((code, balance))
                output.append((balance, tuple(lines)))
            else:
                layers = [(color, max(initial + delta, 1)) for color, delta in matches]
                output.append(tuple(layers))
    return tuple(output)


def _valid(obj, depth=0):
    assert depth <= 12
    if type(obj) is tuple:
        for child in obj:
            _valid(child, depth + 1)
    elif type(obj) is str:
        assert obj.isascii()
    elif type(obj) is int:
        assert obj.bit_length() <= 256
    else:
        assert type(obj) in (bytes, bool, type(None))


def _check(job, saved):
    _valid(job)
    expected = _oracle(job)
    assert len(repr(job)) < 1 << 20
    for method in (strong, optimized, direct):
        result = method(job)
        _valid(result)
        assert result == expected, (method.__name__, result, expected)
        assert len(repr(result)) < 1 << 20
        saved.append((result, expected))


def _edits(seed):
    rng = Random(seed)
    sizes = (2, 3, 2)
    records = tuple((bytes(values), 3) for values in product(range(2), range(3), range(2)))
    tests = ((), ((0, 1),), ((0, 1), (0, 1)), ((1, 0), (1, 2)),
             ((2, 1), (1, 2)), ((2, 0), (0, 1), (1, 0)))
    pool = tuple((test, (i, 1-i)) for i, test in enumerate(tests))
    initial = pool * 12
    size = len(initial)
    batches = [(0, 0, (), records)]
    for i in range(32):
        pos = rng.choice((0, size, min(31, size), rng.randrange(size+1)))
        drop = rng.randrange(min(12, size-pos) + 1)
        add = tuple(rng.choice(pool) for _ in range(rng.randrange(10)))
        batches.append((pos, drop, add, records if i % 5 else ()))
        size += len(add) - drop
    batches.extend(((0, size, (), records), (0, 0, pool, records)))
    return 'paint', sizes, initial, tuple(batches)


def main():
    names = label()
    assert type(names) is tuple and len(names) == len(set(names)) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    saved = []
    one, two = cases(1), cases(2)
    for suite in (two, one):
        assert type(suite) is dict and tuple(suite) == ('first', 'second', 'third', 'adverse')
        for name, job in suite.items():
            assert one[name] != two[name]
            _check(job, saved)

    for seed in (1, 2):
        _check(_edits(seed), saved)
    _check(('paint', (), (), ()), saved)
    _check(('route', (), (((), 'A'), ((), 'B')),
            ((0, 0, (), ((b'', '-'),)), (0, 1, (), ((b'', '-'),)))), saved)
    wide = ((((8, 255), (8, 0)), 'never'), (((8, 255), (8, 255)), 'full'))
    data = ((bytes(8) + b'\xff', 'none'), (bytes(9), 'none'))
    _check(('route', (1,)*8 + (256,), wide,
            ((0, 0, (), data), (0, 0, (((), 'any'),), data), (0, 1, (), data))), saved)
    a = (((0, 1),), (1, 0, 100))
    b = ((), (2, -1000, 0))
    records = ((b'\x01', 1000), (b'\x00', 1000))
    job = ('price', (2,), (a, b, a),
           ((0, 0, (), records), (0, 1, (), records), (1, 0, (a,), records)))
    _check(job, saved)
    assert optimized(job)[0] == (1090, ((1, 1100), (2, 990), (1, 1090)))
    assert cases(1) == one and cases(2) == two
    assert all(result == expected for result, expected in saved)
    print('ok')


if __name__ == '__main__':
    main()
