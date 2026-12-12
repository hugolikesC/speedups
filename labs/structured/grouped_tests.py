"""Run python3 -B grouped_tests.py or add --bench to time whole queries."""
import argparse
from itertools import product
from random import Random

if __package__:
    from . import columnpack, indexed
    from .grouped import sum_by
else:
    import columnpack
    import indexed
    from grouped import sum_by


def _reference(groups, amounts):
    totals = {}
    for label, amount in zip(groups, amounts):
        if type(label) is not str or type(amount) is not int:
            raise TypeError
        totals[label] = totals.get(label, 0) + amount
    return totals


def _wire(n, labels, amounts):
    return [n, {'g': labels, 'x': amounts, 'unused': ['=', 'other field']}]


def _check(wire, expected):
    frame = indexed.frame(wire)
    view = indexed.IndexedTable(frame)
    for table in (view, columnpack.Table(wire)):
        result = sum_by(table, 'g', 'x')
        assert list(result.items()) == list(expected.items())
        assert all(type(x) is int for x in result.values())
    assert view.bytes_read < len(frame)


def _small():
    # Construct explicit expected rows independently of the column decoder.
    for b, slots, step in product((1, 2, 5), (['z'], ['q', 'q', 'a', 'q', 'b']),
                                  (None, -7, 0, 3)):
        for n in range(max(b, (len(slots)-1)*b+1), 3*len(slots)*b + 2):
            labels = (sum(([c]*b for c in slots), []) * 5)[:n]
            amounts = [11 + (step or 0)*i for i in range(n)]
            metric = ['=', 11] if step is None else ['+', 11, step]
            _check(_wire(n, ['p', b, *slots], metric), _reference(labels, amounts))
    _check(_wire(8, ['r', 3, 'b', 1, 'a', 4, 'b'], ['+', 3, -1]),
           {'b': -4, 'a': 0})
    _check(_wire(5, ['m', 'main', 0, 'x', 1, 'y', 3, 'x'], ['=', 0]),
           {'x': 0, 'y': 0, 'main': 0})
    _check(_wire(2, ['m', False, 0, 'x', 1, 'y'], ['=', 2]), {'x': 2, 'y': 2})
    _check(_wire(3, ['s', 'id', 7, 0, 2, ''], ['t', 1, 2, 3]), {'id07': 10})
    _check(_wire(4, ['d', ['x', 'y'], '0110'], ['t', 2, -2, 0, 1]), {'x': 3, 'y': 0})
    _check(_wire(4, ['s', '', 4, -1, 1, ''], ['v', 1, 2, 3, 4]),
           {'4': 1, '3': 2, '2': 3, '1': 4})
    _check(_wire(5, ['=', 'only'], ['p', 2, -4, 9]), {'only': 6})
    _check(_wire(6, ['p', 1, 'a', 'b'], ['m', -1, 0, 2, 3, 0]), {'a': 0, 'b': -2})
    assert sum_by(columnpack.Table([0, {}]), 'g', 'x') == {}


def _huge():
    # Timings never depend on expanding these virtual rows.
    m = 10**35+3
    n = 2*m+1
    a, d = 2**105, -7
    _check(_wire(n, ['p', 1, 'even', 'odd'], ['+', a, d]),
           {'even': a*(m+1)+d*m*(m+1), 'odd': a*m+d*m*m})
    # For block width b and 2*q complete blocks, the two sums of row
    # indices differ by q*b*b. The extra h entries belong to the first key.
    q, b, h = 10**25, 10**18+7, 123
    stop = 2*q*b
    both = stop*(stop-1)//2
    second = (both+q*b*b)//2
    extra = sum(range(stop, stop+h))
    _check(_wire(stop+h, ['p', b, 'A', 'B'], ['+', 0, 1]),
           {'A': both-second+extra, 'B': second})
    _check(_wire(n, ['r', m, 'X', 1, 'Y', m, 'X'], ['+', -m, 1]),
           {'X': 0, 'Y': 0})
    _check(_wire(n, ['m', 'D', 0, 'A', m, 'B', 2*m, 'A'], ['+', 0, 1]),
           {'A': 2*m, 'D': 2*m*(m-1), 'B': m})
    _check(_wire(n, ['=', 'one'], ['=', -5]), {'one': -5*n})


def _invalid():
    for bad in (True, False, None, 0.0, [], {}):
        for group, amount in ((['p', 2, 'ok', bad], ['+', 1, 1]),
                              (['=', bad], ['=', 1]),
                              (['r', 2, 'ok', 1, bad], ['=', 1]),
                              (['m', bad, 0, 'ok'], ['=', 1]),
                              (['p', 1, 'ok'], ['=', bad]),
                              (['=', 'ok'], ['v', 1, bad, 0]),
                              (['v', 'ok', 'also', 'ok'], ['v', bad, 1, 0])):
            try:
                sum_by(columnpack.Table(_wire(3, group, amount)), 'g', 'x')
            except TypeError:
                continue
            raise AssertionError("invalid group or metric accepted")
    table = columnpack.Table(_wire(3, ['=', 'a'], ['=', 1]))
    for key, metric, error in [('missing', 'x', KeyError), ('g', 'missing', KeyError),
                               ('x', 'x', TypeError), ('g', 'g', TypeError),
                               (0, 'x', TypeError), ('g', None, TypeError)]:
        try:
            sum_by(table, key, metric)
        except error:
            continue
        raise AssertionError("bad arguments accepted")


def run_tests():
    if not __debug__:
        raise RuntimeError("enable assertions")
    _small()
    _huge()
    _invalid()
    rng = Random(430)
    for _ in range(80):
        n = rng.randrange(1, 60)
        labels = [rng.choice(('δ', 'x', '', 'x', 'y')) for _ in range(n)]
        amounts = [rng.randrange(-100, 101) for _ in range(n)]
        raw = [{'g': k, 'x': x, 'unused': i} for i, (k, x) in enumerate(zip(labels, amounts))]
        _check(columnpack.encode(raw), _reference(labels, amounts))


def benchmark():
    from statistics import median
    from timeit import repeat

    n = 8192
    print('Microseconds per query, median of 7 batches of 3 queries, rows', n)
    print('Each call opens prebuilt bytes, reads both fields and computes totals.')
    for name, labels, amounts in (
        ('periodic', ['p', 9, 'c', 'b', 'c', 'a'], ['+', -13, 7]),
        ('runs', ['r', n//4, 'c', n//2, 'a', n//4, 'c'], ['+', 100, -1]),
        ('sparse', ['m', 'b', 3, 'a', 5678, 'c'], ['=', 19]),
        ('fallback', ['d', ['a', 'b', 'c'], '0120'*(n//4)],
         ['v', *(i*i % 997 for i in range(n))]),
    ):
        frame = indexed.frame(_wire(n, labels, amounts))

        def scan():
            t = indexed.IndexedTable(frame)
            return _reference(t['g'], t['x'])

        def grouped():
            return sum_by(indexed.IndexedTable(frame), 'g', 'x')

        assert list(scan().items()) == list(grouped().items())
        times = [1e6*median(repeat(query, number=3, repeat=7))/3
                 for query in (scan, grouped)]
        print('%-9s scan %.2f  sum_by %.2f  ratio %.2fx' %
              (name, times[0], times[1], times[0]/times[1]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bench', action='store_true')
    run_tests()
    print('grouped tests passed')
    if parser.parse_args().bench:
        benchmark()
