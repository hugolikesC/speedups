"""Differential and boundary checks for the weighted orbit engine."""

from random import Random

from engine import make

_MAX = 2**63 - 1
_BOUND = 10**9


def _walk(spec, request):
    nexts, costs = spec
    state, runs = request
    total = 0
    for symbol, count in runs:
        for _ in range(count):
            total += costs[state][symbol]
            state = nexts[state][symbol]
    return state, total


def _square(spec, request):
    """Independent oracle for large counts on small graphs."""
    nexts, costs = spec
    state, runs = request
    total = 0
    for symbol, count in runs:
        dest = [row[symbol] for row in nexts]
        gain = [row[symbol] for row in costs]
        while count:
            if count & 1:
                total += gain[state]
                state = dest[state]
            count >>= 1
            if count:
                gain = [a + gain[t] for a, t in zip(gain, dest)]
                dest = [dest[t] for t in dest]
    return state, total


def _check(engine, request, expected):
    answer = engine.apply(request)
    if (type(answer) is not tuple or answer != expected
            or any(type(x) is not int for x in answer)):
        raise AssertionError((request, answer, expected))
    return answer


def _single(targets, weights):
    return tuple((t,) for t in targets), tuple((w,) for w in weights)


def _boundaries():
    # Tail 0 -> 1 -> 2, cycle 2 -> 3 -> 4 -> 2, and a second entrance.
    spec = _single((1, 2, 3, 4, 2, 1), (9, -4, 7, -10, 1, -6))
    engine = make(spec)
    other = make(_single((0,), (-_BOUND,)))
    _check(engine, (0, ()), (0, 0))
    saved = _check(engine, (0, ((0, 2),)), (2, 5))
    _check(engine, (2, ((0, 2),)), (4, -3))
    _check(engine, (0, ((0, 5),)), (2, 3))
    other_saved = _check(other, (0, ((0, _MAX),)), (0, -_BOUND * _MAX))
    for start in range(6):
        for n in (_MAX, _MAX - 1, 2**62, 11, 6, 5, 4, 3, 2, 1, 0):
            request = start, ((0, n),)
            _check(engine, request, _square(spec, request))
    _check(other, (0, ((0, 1), (0, _MAX))), (0, -_BOUND * (_MAX + 1)))
    del engine, other
    if saved != (2, 5) or other_saved != (0, -_BOUND * _MAX):
        raise AssertionError("An earlier answer changed")

    # A zero-cost cycle and a different symbol with the same two states.
    spec = (((1, 0), (0, 0)), ((_BOUND, 7), (-_BOUND, -9)))
    engine = make(spec)
    for runs in (((0, _MAX), (1, 0), (0, _MAX)),
                 ((1, 2), (0, _MAX), (1, _MAX), (0, 3))):
        request = 1, runs
        _check(engine, request, _square(spec, request))


def _limits():
    # Five ring symbols force a cache reset. The last symbol has a long tail.
    size = 4096
    nexts = tuple(((i + 1) % size,) * 5 + (min(i + 1, size - 1),)
                  for i in range(size))
    costs = ((1, -2, 3, -4, _BOUND, -_BOUND),) * size
    engine = make((nexts, costs))
    for symbol in (0, 1, 2, 3, 4, 0):
        for n in (2, size - 1, size, _MAX):
            _check(engine, (3, ((symbol, n),)),
                   ((3 + n) % size, n * costs[0][symbol]))
    _check(engine, (0, ((5, _MAX),)), (size - 1, -_BOUND * _MAX))
    runs = tuple((b, _MAX - b) for b in range(5)) * 2
    _check(engine, (3, runs), ((3 + sum(n for _, n in runs)) % size,
                               sum(n * costs[0][b] for b, n in runs)))

    spec = (((0,) * 255 + (1,), (1,) * 255 + (0,)),
            (tuple(range(256)), tuple(range(0, -256, -1))))
    request = 1, ((255, _MAX), (0, 0), (224, _MAX))
    _check(make(spec), request, _square(spec, request))


def _generated(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    for size in (1, 3, 9, 24):
        symbols = 1 + pick(6)
        nexts = tuple(tuple(pick(size) for _ in range(symbols))
                      for _ in range(size))
        costs = tuple(tuple(pick(2 * _BOUND + 1) - _BOUND for _ in range(symbols))
                      for _ in range(size))
        spec = nexts, costs
        engine = make(spec)
        for _ in range(64):
            runs = tuple((pick(symbols), pick(4 * size)) for _ in range(pick(14)))
            request = pick(size), runs
            _check(engine, request, _walk(spec, request))
        for _ in range(8):
            runs = tuple((pick(symbols), _MAX - pick(1000)) for _ in range(4))
            request = pick(size), runs
            _check(engine, request, _square(spec, request))


if __name__ == "__main__":
    _boundaries()
    _limits()
    _generated(1)
    _generated(2)
    print("Checks passed.")
