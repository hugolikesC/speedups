"""Standalone checks for validate.py."""

from random import Random

from validate import reference, validate


def _equal(replies, expected):
    if type(replies) is not list or replies != expected:
        raise AssertionError("wrong replies")
    for pair in replies:
        if type(pair) is not tuple or any(type(x) is not int for x in pair):
            raise AssertionError("wrong reply type")


def _reject(sample):
    try:
        validate(sample)
    except ValueError:
        return
    raise AssertionError("invalid sample accepted")


def _replace(tree, path, value):
    if not path:
        return value
    items = list(tree)
    i = path[0]
    items[i] = _replace(items[i], path[1:], value)
    return type(tree)(items)


def _boundaries():
    spec = (((1,), (0,)), ((-7,), (4,)))
    runs = ((0, 100_000), (0, 0))
    requests = [(0, runs)] + [(0, ())] * 62 + [(1, ())]
    sample = spec, requests
    expected = [(0, -150_000)] + [(0, 0)] * 62 + [(1, 0)]
    saved = validate(sample)
    _equal(saved, expected)
    _equal(reference(*sample), expected)

    # Only the last request differs in start, and it has no runs.
    for path, bad_values in (
        ((), [None, (spec,), (*sample, 0)]),
        ((0,), [(spec[0],), (*spec, 0)]),
        ((0, 0), [(), ((0,),), ((0,),) * 97]),
        ((0, 1), [(), ((0,),), ((0,),) * 3]),
        ((0, 0, 0), [(), (0,) * 17]),
        ((0, 0, 1), [(), (0, 1)]),
        ((0, 1, 1), [(), (0, 1)]),
        ((0, 0, 1, 0), [-1, 2]),
        ((0, 1, 1, 0), [-10**9 - 1, 10**9 + 1]),
        ((1,), [tuple(requests), requests[:1] + requests[2:], requests + requests[:37]]),
        ((1, 0), [(0,), (0, runs, 0)]),
        ((1, 0, 0), [-1, 2]),
        ((1, -1, 0), [0]),
        ((1, 0, 1), [runs[:1], runs + ((0, 0),) * 63]),
        ((1, 0, 1, 1), [(), (0,), (0, 0, 0)]),
        ((1, 0, 1, 1, 0), [-1, 1]),
        ((1, 0, 1, 0, 1), [-1, 0, 99_999, 1_000_001, 2**63 - 1, 2**63]),
        ((1, -1, 1), [((0, 900_001),)]),
    ):
        for bad in bad_values:
            _reject(_replace(sample, path, bad))

    # Use replacements that would still pass equality and range checks.
    class Subtuple(tuple):
        pass

    class Sublist(list):
        pass

    class Subint(int):
        pass

    _reject((spec, Sublist(requests)))
    _reject(((((0,),) * 97, ((0,),) * 97), requests))
    _reject(((((0,) * 17,) * 2, ((0,) * 17,) * 2), requests))
    for path in ((), (0,), (0, 0), (0, 1), (0, 0, 1), (0, 1, 1),
                 (1, 0), (1, 0, 1), (1, 0, 1, 1)):
        item = sample
        for index in path:
            item = item[index]
        for bad in (list(item), Subtuple(item)):
            _reject(_replace(sample, path, bad))
    for path in ((0, 0, 1, 0), (0, 1, 1, 0), (1, 0, 0),
                 (1, 0, 1, 1, 0), (1, 0, 1, 1, 1)):
        for bad in (False, 0.0, Subint(0)):
            _reject(_replace(sample, path, bad))

    big = (((95,) * 16,) * 96, ((10**9,) * 16,) * 95 + ((-10**9,) * 16,))
    chunk = (0, ((15, 10_000),) + ((0, 0),) * 63)
    batch = [chunk] * 99 + [(95, chunk[1])]
    answers = [(95, -9_998 * 10**9)] * 99 + [(95, -10_000 * 10**9)]
    _equal(validate((big, batch)), answers)
    _equal(reference(big, batch), answers)
    _reject(_replace((big, batch), (0, 1, 50, 10), 10**9 + 1))
    _equal(saved, expected)


def _differential(seed):
    rng = Random(seed)
    s, m = rng.randint(3, 12), rng.randint(2, 8)
    nexts = tuple(tuple(rng.randrange(s) for _ in range(m)) for _ in range(s))
    costs = tuple(tuple(rng.randint(-100, 100) for _ in range(m)) for _ in range(s))
    spec = nexts, costs
    requests = [(0, ((0, 0), (1, 100_000))), (1, ())]
    for _ in range(rng.randint(62, 98)):
        runs = tuple((rng.randrange(m), rng.randrange(501))
                     for _ in range(rng.randrange(16)))
        requests.append((rng.randrange(s), runs))
    before = requests.copy()
    _equal(reference(spec, requests), validate((spec, requests)))
    if requests != before:
        raise AssertionError("requests changed")


def _general():
    n = 2**63 - 1
    single = (((0,),), ((-10**9,),))
    _equal(reference(single, []), [])
    saved = reference(single, [(0, ((0, n),) * 65)])
    expected = [(0, -65 * n * 10**9)]
    _equal(saved, expected)

    # A one-step prefix, then a signed 3-cycle. The other symbol resets.
    spec = (((1, 0), (2, 0), (3, 0), (1, 0)), ((7, 0), (3, 2), (-9, 4), (1, 6)))
    q = (n - 1) // 3
    requests = [(0, ((0, n),)), (0, ((0, n - 2), (0, 2))),
                (0, ((0, n - 1), (1, 1), (0, 1))), (2, ((0, 0),)), (3, ())]
    _equal(reference(spec, requests),
           [(1, 7 - 5 * q), (1, 7 - 5 * q), (1, 19 - 5 * q), (2, 0), (3, 0)])
    cancel = (((1,), (0,)), ((4,), (-4,)))
    _equal(reference(cancel, [(0, ((0, n),)), (1, ((0, n - 1),))]),
           [(1, 4), (1, 0)])

    ring = tuple(((i + 1) % 4096,) * 256 for i in range(4096))
    costs = ((0,) * 255 + (1,),) * 4096
    _equal(reference((ring, costs), [(4095, ((255, n),))]), [(4094, n)])
    _equal(saved, expected)


def main():
    _boundaries()
    for seed in (1, 2):
        _differential(seed)
    _general()
    print("Checks passed")


if __name__ == "__main__":
    main()
