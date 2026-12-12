"""Independent linear-scan checks for reusable and one-off row filters."""

from dataclasses import FrozenInstanceError
from random import Random
from sys import hash_info
from types import MappingProxyType

if __package__:
    from .rowfilter import FilterPlan, RowFilter
else:
    from rowfilter import FilterPlan, RowFilter


def _reference(rows, where, start=0, stop=None):
    """Literal scans over input positions, without using postings or plans."""
    result = []
    for i in range(start, len(rows) if stop is None else stop):
        for name, op, value in where:
            item = rows[i][name]
            if op == 'eq' and item != value:
                break
            if op == 'ne' and item == value:
                break
            if op == 'lt' and item >= value:
                break
            if op == 'le' and item > value:
                break
            if op == 'gt' and item <= value:
                break
            if op == 'ge' and item < value:
                break
        else:
            result.append(i)
    return tuple(result)


def _check(rows, engine, where, start, stop):
    expected = _reference(rows, where)
    plan = engine.compile(where)
    assert isinstance(plan, FilterPlan)
    assert tuple(plan.iter_match()) == tuple(engine.iter_match(where)) == expected
    assert plan.match() == engine.match(where) == expected
    bounded = engine.compile(where, start, stop)
    window = _reference(rows, where, start, stop)
    assert tuple(bounded.iter_match()) == bounded.match() == window
    for candidate, target in ((plan, expected), (bounded, window)):
        assert candidate.count() == len(target)
        span = candidate.contiguous_span()
        if span is not None:
            assert tuple(range(*span)) == target
    for limit in (0, 1, 5, 256, 1 << 200):
        result = engine.match(where, limit)
        assert type(result) is tuple and result == plan.match(limit) == expected[:limit]
        assert bounded.match(limit) == window[:limit]


def _boundaries():
    empty = RowFilter((), ('v',))
    for where in ((), (('v', 'eq', 1),), (('v', 'ne', 3),)):
        _check((), empty, where, 0, 0)

    p = hash_info.modulus
    pools = (
        (False, True, True),
        (True,),
        ('a', '', 'A', '☃', 'é', 'e\u0301', '\x00', 'ß', 'ss'),
        (-2, -1, 0, 1, -p, p, 2*p, p-1, 1-p, 1 << 4096, -(1 << 4096)),
    )
    for pool in pools:
        rows = tuple(MappingProxyType({'v': x, 'k': i % 3})
                     for i, x in enumerate(pool * 4))
        for indexed in ((), ('v',), ('k', 'v')):
            engine = RowFilter(rows, indexed)
            _check(rows, engine, (), len(rows), 0)
            for value in pool:
                for op in ('eq', 'ne'):
                    clause = ('v', op, value)
                    _check(rows, engine, (clause,), 1, len(rows)-1)
                    _check(rows, engine, (('k', 'eq', 2), clause, clause), 3, None)
                    _check(rows, engine, (clause, ('v', 'ne', value)), 1, 2)

    rows = tuple({'k': i*p} for i in range(-200, 201))
    engine = RowFilter(rows, ('k',))
    for value in (0, -200*p, 200*p, 201*p):
        _check(rows, engine, (('k', 'eq', value),), 25, 393)


def _randomized():
    rng = Random(81367)
    values = {
        'name': ('Ω', 'a', '', '\x00', 'b', 'z'),
        'active': (False, True),
        'rank': tuple(range(-5, 9)),
        'size': (-1, -2, 0, 1, 12, 99, 10**100),
    }
    fields = tuple(values)
    for trial in range(500):
        n = rng.randrange(90)
        rows = tuple(MappingProxyType({f: rng.choice(values[f]) for f in fields})
                     for _ in range(n))
        indexed = rng.sample(fields, rng.randrange(len(fields)+1))
        ranged = rng.sample(('rank', 'size'), rng.randrange(3))
        engine = RowFilter(rows, indexed, ranged)
        where = []
        for _ in range(rng.choice((0, 1, 1, 2, 3, 6, 16, 17, 32))):
            field = rng.choice(fields)
            ops = ['eq', 'ne']
            if type(values[field][0]) is int:
                ops += ['lt', 'le', 'gt', 'ge']
            where.append((field, rng.choice(ops), rng.choice(values[field])))
        start = rng.randrange(n+1)
        stop = None if trial % 7 == 0 else rng.randrange(start, n+1)
        _check(rows, engine, tuple(where), start, stop)


def _range_plans():
    base = 1 << 2048
    rows = tuple({'cluster': i < 700, 'active': i % 2 == 0,
                  'v': base + i, 'mixed': i * 173 % 1024}
                 for i in range(1024))
    engine = RowFilter(rows, indexed=('active', 'cluster'), ranged=('v', 'mixed'))
    cluster = (('cluster', 'eq', True),)
    active = (('active', 'eq', True),)
    sparse = (('v', 'gt', base+219), ('v', 'le', base+227))
    assert engine.compile(()).contiguous_span() == (0, 1024)
    assert engine.compile((), 4, 4).contiguous_span() == (0, 0)
    assert engine.compile(cluster, 22, 811).contiguous_span() == (22, 700)
    assert engine.compile(active).contiguous_span() is None
    assert engine.compile(sparse).contiguous_span() == (220, 228)
    assert engine.compile(sparse, 223, 700).contiguous_span() == (223, 228)
    assert engine.compile((('v', 'lt', base),)).contiguous_span() == (0, 0)
    assert engine.compile((('v', 'eq', base+1),)).contiguous_span() == (1, 2)
    assert engine.compile((('v', 'ge', base),)+cluster).contiguous_span() == (0, 700)
    # A sparse source displaces the equality posting. Every old constraint,
    # including binary inequality and holes in a range, must still apply.
    for where in (active+sparse, sparse+active, cluster+active+sparse,
                  (('active', 'ne', True),)+sparse, sparse+(('v', 'ne', base+221),),
                  sparse+(('mixed', 'gt', 380), ('mixed', 'lt', 850)),
                  (('mixed', 'eq', 17), ('v', 'lt', base+800)),
                  sparse+(('v', 'eq', base+400),)):
        _check(rows, engine, where, 215, 880)
        for hint in (0, 1, 1 << 120):
            p = engine.compile(where, 201, 899, limit=hint)
            expected = _reference(rows, where, 201, 899)
            assert p.match() == expected and p.match(2) == expected[:2]
    assert engine.compile(sparse+active).contiguous_span() is None
    for op, bound in (('ge', base+10), ('lt', base+900), ('gt', base+1023),
                      ('le', base-1), ('lt', base+1024), ('ge', base)):
        where = active + (('v', op, bound),)
        _check(rows, engine, where, 0, 1024)
    assert engine.compile(sparse, limit=1).count() == 8


def _long_plans():
    rows = tuple({'x': i % 4, 'rank': i} for i in range(10))
    engine = RowFilter(rows, ('x',))
    for length in (16, 17, 3000):
        clauses = tuple(('rank', 'lt', 10+j) for j in range(length))
        where = clauses + (('x', 'eq', 1), ('rank', 'ge', 2))
        _check(rows, engine, where, 2, 9)
        _check(rows, engine, clauses, 1, 7)


def _read_bounds():
    # Record actual work to catch accidental full scans and eager evaluation.
    reads = []

    class Row:
        def __init__(self, i):
            self.i = i

        def __getitem__(self, name):
            reads.append((self.i, name))
            if name == 'rank':
                return self.i
            if name == 'rare':
                return self.i % 100
            if name == 'common':
                return self.i % 2 == 0
            raise KeyError(name)

    rows = tuple(map(Row, range(1000)))
    engine = RowFilter(rows, ('rare', 'common'))
    reads.clear()
    where = (('rank', 'ge', 800), ('common', 'eq', True), ('rare', 'eq', 2))
    plan = engine.compile(where, 700, 999)
    assert plan.match(0) == engine.match(where, 0) == ()
    assert not reads
    assert plan.match(1) == (802,)
    assert [i for i, field in reads if field == 'rank'] == [702, 802]
    reads.clear()
    # Independent iterators, including after a partial traversal.
    left, right = plan.iter_match(), plan.iter_match()
    assert not reads
    assert next(left) == next(right) == 802
    assert tuple(left) == tuple(right) == (902,)
    assert plan.match() == (802, 902)
    try:
        plan._lo = 0
    except FrozenInstanceError:
        pass
    else:
        raise AssertionError('plan is mutable')

    reads.clear()
    scan = RowFilter(rows)
    assert scan.match((('rank', 'gt', 1),), 2) == (2, 3)
    assert reads == [(i, 'rank') for i in range(4)]
    reads.clear()
    assert scan.compile((('rank', 'ge', 950),), 950, 999).match(1) == (950,)
    assert reads == [(950, 'rank')]

    # No input reads during planning. A sparse posting replaces the broad
    # equality source and only its displaced predicate needs evaluation.
    ranged = RowFilter(rows, ('common', 'rare'), ('rank',))
    reads.clear()
    plan = ranged.compile((('common', 'eq', True), ('rank', 'ge', 901),
                           ('rank', 'lt', 909)), limit=1)
    assert not reads and plan.match(1) == (902,)
    assert reads == [(901, 'common'), (902, 'common')]
    reads.clear()
    plan = ranged.compile((('rare', 'eq', 2), ('rank', 'ge', 400)))
    assert not reads and plan.match(1) == (402,)
    assert reads == [(i, 'rank') for i in (2, 102, 202, 302, 402)]


def run():
    if not __debug__:
        raise RuntimeError('row filter tests require Python assertions')
    _boundaries()
    _randomized()
    _range_plans()
    _long_plans()
    _read_bounds()


if __name__ == '__main__':
    run()
    print('Row filter checks passed')
