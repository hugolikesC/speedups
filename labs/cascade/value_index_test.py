"""Differential tests for sparse integer value postings."""

from random import Random
from sys import hash_info
from types import MappingProxyType

if __package__:
    from .value_index import ValueIndex
else:
    from value_index import ValueIndex


def _expected(values, lo, hi, start, stop):
    return tuple(i for i in range(start, stop)
                 if (lo is None or values[i] >= lo) and
                    (hi is None or values[i] < hi))


def _check(index, values, lo, hi, start, stop, competing=None, limit=None):
    ranks = index.bounds(lo, hi)
    left, right = ranks
    assert 0 <= left <= right <= len(values)
    assert right-left == len(_expected(values, lo, hi, 0, len(values)))
    result = index.posting(ranks, start, stop, competing=competing, limit=limit)
    if result is not None:
        assert type(result) is tuple
        assert result == _expected(values, lo, hi, start, stop)
    return result


def _boundaries():
    assert ValueIndex((), 'x').posting((0, 0)) == ()
    p = hash_info.modulus
    big = 1 << 4096
    values = (-big, big, p, -p, 2*p, -1, -2, 0, 1, 0, -big, big) + (7,)*200
    rows = tuple(MappingProxyType({'x': v}) for v in values)
    index = ValueIndex(rows, 'x')
    for v in set(values) | {big+1, -big-1, 42}:
        got = _check(index, values, v, v+1, 0, len(values))
        if v != 7:
            assert got is not None
        assert _check(index, values, v, v, 1, len(values)) == ()
        assert _check(index, values, v+1, v, 0, 7) == ()
    assert _check(index, values, None, -big+1, 1, len(values)) == (10,)
    assert _check(index, values, big, None, 0, len(values)) == (1, 11)
    assert _check(index, values, None, None, 10, 10) == ()
    assert _check(index, values, None, None, 11, 2) == ()


def _planning():
    # A permutation gives exact range sizes, independent of input row order.
    values = tuple((i*173) % 4096 for i in range(4096))
    index = ValueIndex(tuple({'x': v} for v in values), 'x')
    hits = index.bounds(200, 208)
    assert index.posting(hits, limit=1) == _expected(values, 200, 208, 0, 4096)
    assert len(index.posting(hits, limit=1)) == 8
    assert index.posting(hits, competing=2) is None
    assert index.posting(hits, 50, 60) is None
    assert index.posting(index.bounds(0, 4096)) is None
    wider = index.bounds(0, 128)
    assert index.posting(wider, limit=1) is None
    assert index.posting(wider, limit=10**100) == _expected(values, 0, 128, 0, 4096)
    assert index.posting(wider, limit=0) is None
    assert index.posting(index.bounds(9000, None), limit=0) == ()
    # Tied values permit exact narrowing by ID even for a globally dense bucket.
    ties = (1,)*3000 + (0,)*1000
    index = ValueIndex(tuple({'x': v} for v in ties), 'x')
    one = index.bounds(1, 2)
    assert index.posting(one, 2996, 3500) == (2996, 2997, 2998, 2999)
    assert index.posting(one, 3000, 3999) == ()


def _randomized():
    rng = Random(20171)
    accepted = declined = 0
    for trial in range(100):
        n = rng.randrange(1, 512)
        values = tuple(rng.randrange(-n, n+1) for _ in range(n))
        index = ValueIndex(tuple({'x': v} for v in values), 'x')
        for item in range(15):
            lo = rng.choice(values)
            hi = lo + rng.choice((1, 2, 3, n//3, n))
            if item == 0:
                lo = None
            if item == 1:
                hi = None
            start = rng.randrange(n+1)
            stop = rng.randrange(start, n+1)
            if item % 4 == 0:
                start, stop = 0, n
            competing = rng.choice((None, 1, n//2, n))
            limit = rng.choice((None, 0, 1, 5, 100))
            result = _check(index, values, lo, hi, start, stop, competing, limit)
            if result is None:
                declined += 1
            elif result:
                accepted += 1
    assert accepted > 100 and declined > 100


def run():
    if not __debug__:
        raise RuntimeError('value index tests require Python assertions')
    _boundaries()
    _planning()
    _randomized()


if __name__ == '__main__':
    run()
    print('Unsorted integer index checks passed')
