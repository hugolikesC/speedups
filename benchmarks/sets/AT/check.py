"""Bounded standalone checks for validate.py."""

from random import Random

from validate import reference, validate


class Int(int):
    pass


class Tuple(tuple):
    pass


class List(list):
    pass


def expect(actual, expected):
    if type(actual) is not list or actual != expected:
        raise AssertionError("incorrect replies")
    for reply in actual:
        if type(reply) is not tuple or any(type(i) is not int for i in reply):
            raise AssertionError("incorrect reply type")


def reject(sample):
    try:
        validate(sample)
    except ValueError:
        return
    raise AssertionError("accepted an invalid sample")


def by_rank(spec, requests):
    """Count how many IDs beat each candidate, for tiny streams only."""
    initial, k = spec
    scores = list(initial)
    answers = []
    for batch in requests:
        for i, score in batch:
            scores[i] = score
        top = [None] * k
        for i, score in enumerate(scores):
            rank = sum(s > score or (s == score and j < i)
                       for j, s in enumerate(scores))
            if rank < k:
                top[rank] = i
        answers.append(tuple(top))
    return answers


def check_reference():
    expect(reference(((0,), 1), []), [])
    expect(reference(((0,), 1), [(), ((0, -10**12),)]), [(0,), (0,)])
    saved = reference(((5, 5, -2), 2),
                      [(), ((1, 0), (2, 6)), ((2, 5),), ((1, 5),)])
    for seed in (1, 2):
        rng = Random(seed)
        for n in range(1, 10):
            initial = tuple(rng.randrange(-2, 3) for _ in range(n))
            requests = [tuple((i, rng.randrange(-2, 3))
                              for i in rng.sample(range(n), size))
                        for size in range(n + 1)]
            for k in range(1, n + 1):
                spec = initial, k
                expect(reference(spec, requests), by_rank(spec, requests))
    expect(saved, [(0, 1), (2, 0), (0, 2), (0, 1)])


def check_limits():
    ascending = tuple(range(2048))
    change = ((0, 2047),)
    lower = ((ascending, 1), [(), change, change] + [()] * 61)
    saved = validate(lower)

    n = 12288
    spec = ((-10**12,) * n, 1024)
    full = tuple((i, 10**12 if i >= n - 1025 else -10**12) for i in range(n))
    batches = [full] * 13 + [full[:256]] + [()] * 86  # 160000 pairs
    original = batches.copy()
    expect(validate((spec, batches)), [tuple(range(n - 1025, n - 1))] * 100)
    if batches != original:
        raise AssertionError("requests mutated")
    batches[13] = full[:257]
    reject((spec, batches))
    expect(saved, [(2047,)] + [(0,)] * 63)

    # An initial tie can disappear. Swapping unique scores is never a tie.
    expect(validate((((1,) + ascending[1:], 1), [((0, 0),)] + [()] * 63)),
           [(2047,)] * 64)
    reject(((ascending, 1), [((0, 1), (1, 0))] + [()] * 63))


def check_invalid():
    initial = (0,) * 2048
    spec = initial, 1
    change = ((1, 2),)
    requests = [change] + [()] * 63
    sample = spec, requests
    expect(validate(sample), [(1,)] * 64)
    for bad in (None, (), (spec,), sample + (0,), list(sample), Tuple(sample)):
        reject(bad)
    for bad in ((), (initial,), spec + (1,), list(spec), Tuple(spec)):
        reject((bad, requests))
    for bad in (initial[1:], (0,) * 12289, list(initial), Tuple(initial)):
        reject(((bad, 1), requests))
    for bad in (0, 1025, True, Int(1), 1.0):
        reject(((initial, bad), requests))
    for bad in (tuple(requests), List(requests), requests[:-1],
                requests + [()] * 37, [change] * 64, [()] * 64,
                [((1, 0),)] + [()] * 63):
        reject((spec, bad))
    for bad in ([], Tuple(change), ((),), ((1,),), ((1, 2, 3),),
                ([1, 2],), (Tuple((1, 2)),), ((0, 1), (0, 2))):
        reject((spec, requests[:-1] + [bad]))
    for bad in (-1, 2048, False, Int(0), 0.0):
        reject((spec, requests[:-1] + [((bad, 1),)]))
    for bad in (-10**12 - 1, 10**12 + 1, False, Int(0), 0.0):
        reject((((bad,) + initial[1:], 1), requests))
        reject((spec, requests[:-1] + [((0, bad),)]))


if __name__ == "__main__":
    check_reference()
    check_limits()
    check_invalid()
    print("Checks passed")
