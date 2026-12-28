"""Standalone differential and boundary checks for controls.py."""

from random import Random

from controls import Basic, Whole

_MAX = 2**63 - 1
_UNIT = 10**9


def oracle(spec, request):
    """Compose powers of a weighted transition by squaring, without cycle tests."""
    nexts, costs = spec
    state, runs = request
    total = 0
    for symbol, count in runs:
        power = [(row[symbol], fee[symbol]) for row, fee in zip(nexts, costs)]
        while count:
            if count & 1:
                state, charge = power[state]
                total += charge
            count >>= 1
            if count:
                power = [(power[t][0], c + power[t][1]) for t, c in power]
    return state, total


def verify(engine, request, expected):
    actual = engine.apply(request)
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (request, expected, actual)
    return actual


def examples():
    chain = (((1,), (2,), (1,)), ((10,), (-3,), (1,)))
    loops = (((0, 0),), ((-_UNIT, _UNIT),))
    saved = []
    for factory in (Whole, Basic):
        a, b = factory(chain), factory(loops)
        verify(a, (2, ()), (2, 0))
        verify(a, (1, ((0, 0),)), (1, 0))
        saved.append(verify(a, (0, ((0, _MAX),)), (1, 12 - 2**63)))
        saved.append(verify(b, (0, ((1, _MAX),)), (0, _MAX * _UNIT)))
        verify(a, (0, ((0, 4),)), (2, 5))  # repeat with less than a turn left
        verify(b, (0, ((0, _MAX),)), (0, -_MAX * _UNIT))
        verify(a, (0, ((0, 1_000_000),)), (2, -999_991))
        verify(b, (0, ((1, _MAX), (0, _MAX), (1, 0))), (0, 0))
        verify(a, (0, ((0, 1_000_001),)), (1, -999_990))
        verify(a, (0, ((0, 1), (0, 0), (0, _MAX - 1))), (1, 12 - 2**63))
    return saved


def largest_shape():
    # A maximal transient leads to a self-loop. Exercise the last column.
    last = 4095
    nexts = tuple((min(s + 1, last),) * 256 for s in range(last + 1))
    costs = ((1,) * 256,) * last + ((-2,) * 256,)
    for factory in (Whole, Basic):
        engine = factory((nexts, costs))
        verify(engine, (0, ((255, _MAX),)), (last, last - 2 * (_MAX - last)))


def differential(seed):
    rng = Random(seed)
    for size, width in ((1, 1), (3, 2), (17, 5), (96, 16)):
        nexts = tuple(tuple(rng.randrange(size) for _ in range(width))
                      for _ in range(size))
        costs = tuple(tuple(rng.randint(-_UNIT, _UNIT) for _ in range(width))
                      for _ in range(size))
        spec = nexts, costs
        engines = Whole(spec), Basic(spec)
        for i in range(32):
            counts = (0, 1, size, size + 1, rng.randrange(512), _MAX,
                      rng.randrange(1_000_001, _MAX))
            runs = tuple((rng.randrange(width), rng.choice(counts))
                         for _ in range(64 if i == 0 else rng.randrange(10)))
            request = rng.randrange(size), runs
            expected = oracle(spec, request)
            for engine in engines:
                verify(engine, request, expected)


def main():
    saved = examples()
    largest_shape()
    for seed in (1, 2):
        differential(seed)
    assert saved == [(1, 12 - 2**63), (0, _MAX * _UNIT)] * 2
    print("Whole and Basic checks passed")


if __name__ == "__main__":
    main()
