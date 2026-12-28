"""Standalone checks for validate.py."""

from itertools import product

from validate import reference, validate


def _expected(spec, requests):
    answers = []
    for request in requests:
        reply = []
        for left, right in request:
            part = spec[left:right]
            if part:
                low = min(part)
                reply.append((low, left + part.index(low)))
            else:
                reply.append((None, None))
        answers.append(tuple(reply))
    return answers


def _check(actual, expected):
    assert type(actual) is list and actual == expected
    for reply in actual:
        assert type(reply) is tuple
        for pair in reply:
            assert type(pair) is tuple
            assert all(x is None or type(x) is int for x in pair)


def _sample(n=1024, count=64, total=100_000):
    spec = (-10**9, 10**9) * (n // 2) + (0,) * (n % 2)
    full, tail = divmod(total, n)
    pairs = [(0, n)] * full + [(0, tail), (n, n)]
    requests = [tuple(pairs[i:i + 80]) for i in range(0, len(pairs), 80)]
    return spec, requests + [()] * (count - len(requests))


def _reject(sample):
    try:
        validate(sample)
    except ValueError:
        return
    raise AssertionError("invalid sample accepted")


def _invalid_cases():
    class Number(int):
        pass

    class Record(tuple):
        pass

    class Batch(list):
        pass

    spec, requests = _sample()
    _reject([spec, requests])
    _reject((spec, requests, None))
    _reject(Record((spec, requests)))
    _reject((list(spec), requests))
    _reject((Record(spec), requests))
    _reject((spec, tuple(requests)))
    _reject((spec, Batch(requests)))
    for value in (False, Number(1), 1.0, None, -10**9 - 1, 10**9 + 1):
        _reject((spec[:-1] + (value,), requests))
    for request in ([], Record(), ((0, 0),) * 81):
        _reject((spec, requests[:-1] + [request]))
    for pair in ([0, 1], Record((0, 1)), (0,), (0, 0, 0), (False, 1),
                 (0, True), (Number(0), 1), (0, Number(1)), (0.0, 1),
                 (0, 1.0), (-1, 1), (2, 1), (0, 1025)):
        _reject((spec, requests[:-1] + [(pair,)]))
    for n in (1023, 16385):
        _reject(_sample(n=n))
    for count in (63, 101):
        _reject(_sample(count=count))
    for total in (99_999, 5_000_001):
        _reject(_sample(n=16384, total=total))

    # Empty requests cannot substitute for an empty interval.
    _reject((spec, [tuple(p for p in r if p[0] < p[1]) for r in requests]))
    # Equal prefix values lose to a unique smaller value on every full scan.
    _reject(((4, 4, 1) + (5,) * 1021, requests))


def main():
    spec = (8, 3, 3, -1, -1)
    requests = [(), ((1, 3), (1, 4), (5, 5), (1, 5), (1, 3))]
    saved = reference(spec, requests)
    requests.clear()
    del spec

    for n in range(1, 6):
        intervals = tuple((i, j) for i in range(n + 1) for j in range(i, n + 1))
        for spec in product((-1, 0, 1), repeat=n):
            requests = [intervals, (), intervals[::-1]]
            _check(reference(spec, requests), _expected(spec, requests))
    _check(reference((1,), []), [])
    _check(reference((7,), [((0, 1),) * 81]), [((7, 0),) * 81])

    # The only tied minimum is in a subrange of the last request.
    mixed = ((0, 2, 2) + (3,) * 1021,
             [((0, 1024),) * 2] * 63 + [((1, 1), (1, 3))])
    for sample in (_sample(), mixed, _sample(16384, 100, 5_000_000)):
        snapshot = sample[1].copy()
        expected = _expected(*sample)
        actual = validate(sample)
        assert sample[1] == snapshot
        _check(actual, expected)
        _check(reference(*sample), expected)
        _check(actual, expected)

    _invalid_cases()
    _check(saved, [(), ((3, 1), (-1, 3), (None, None), (-1, 3), (3, 1))])
    print("All checks passed.")


if __name__ == "__main__":
    main()
