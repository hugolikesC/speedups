"""Direct differential checks for fresh jobs."""

from random import Random

from candidate import run


BIG = (1 << 341) + 27
STATE = (("route", 0), ("left", -3), ("right", 4), ("extra", 7))


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    output = []
    for changes, items in frames:
        for name, value in changes:
            state[name] = value
        if initial:
            values = [post(score(x, state.__getitem__)) for x in items]
        else:
            values = [post(score(x)) for x in items]
        if k:
            positions = sorted(range(len(items)), key=lambda i: (-values[i], i))
            output.append(tuple(positions[:k]))
        else:
            output.append(tuple(values))
    return tuple(output)


def check(score, post, k, payload, known=None):
    expected = reference(score, post, k, payload)
    if known is not None:
        assert expected == known
    result = run(score, post, k, payload)
    assert type(result) is tuple and len(result) == len(expected)
    for i, reply in enumerate(result):
        assert type(reply) is tuple and all(type(x) is int for x in reply)
        assert reply == expected[i], (i, k, len(reply))
    return sum(len(xs) for _, xs in payload[1])


def choose(x, read):
    if x == 0:
        return 7
    field = "right" if read("route") else "left"
    return x * read(field) + read(field)


def hand_checks():
    total = 0
    for initial, fn in (((), int), (STATE, choose)):
        total += check(fn, int, 0, (initial, ()), ())
        total += check(fn, int, 0, (initial, (((), ()),)), ((),))
        total += check(fn, int, 1, (initial, (((), (-BIG,)),)), ((0,),))
    total += check(int, int, 2, ((), (((), (4, 7, 4)),)), ((1, 0),))
    edits = ((), (("right", 3),), (("route", 1), ("left", 4)),
             (("left", 0),), (("route", 0),))
    job = STATE, tuple((ed, (2, -2, 0, 2)) for ed in edits)
    first, second = (9, -3, -7, 9), (-9, 3, -7, -9)
    total += check(choose, lambda v: -v, 0, job, (first, first, second, second, (0, 0, -7, 0)))
    total += check(choose, lambda v: -v, 2, job, ((0, 3), (0, 3), (1, 2), (1, 2), (0, 1)))
    return total


def targeted():
    total = 0
    ids = tuple(range(-100, 156))
    dense = tuple(i % 13 - 6 for i in ids)
    mixed = (BIG,) * 16 + ids
    sequences = (ids, ids[::-1], ids[:-1] + (BIG,), dense, dense[::-1], mixed,
                 (-BIG,) * 47, (BIG,) * 48, (-BIG,) * 49, (0,) * 256, ids)
    job = (), tuple(((), xs) for xs in sequences)
    for k in (0, 1, 3, 47):
        total += check(int, int, k, job)
        total += check(lambda x: x % 9, lambda v: -v * v, k, job)
    watched = STATE, tuple((changes, dense if i < 4 else ids) for i, changes in enumerate((
        (), (("route", 1),), (("right", BIG),), (("route", 0), ("left", -BIG)),
        (), (("route", 1),), (("route", 1),), (("left", 0), ("right", 0)), ())))
    total += check(choose, lambda v: v % 5, 0, watched)
    total += check(choose, lambda v: v % 5, 4, watched)

    # Grow a table across overlapping ranges, force eviction and then replace it.
    base = tuple(range(2304))
    spans = (base, base[::-1], tuple(range(1152, 3456)), tuple(range(2304, 4608)),
             tuple(range(7000, 9304)), tuple(range(4097)), (BIG,) * 4097)
    total += check(int, lambda v: 1 - v, 0, ((), tuple(((), xs) for xs in spans)))
    return total


def random_checks():
    rng = Random(86731)
    total = 0
    for initial, fn in (((), lambda x: x - 11 if x % 3 else x % 17), (STATE, choose)):
        for k in (0, 1, 4, 11):
            for _ in range(5):
                state = dict(initial)
                job = []
                for step in range(9):
                    n = rng.randint(k, 192)
                    xs = tuple(rng.choices((BIG, -BIG, -1, 0, 1, 2, 8, 3), k=n))
                    if step % 3 == 1:
                        xs = tuple(rng.randint(-200, 200) for _ in range(n))
                    if step % 3 == 2:
                        xs = job[-1][1]
                    edits = []
                    if initial:
                        names = rng.sample(tuple(state), rng.randrange(len(state) + 1))
                        for name in names:
                            val = rng.choice((state[name], BIG, -BIG, 0, 1, -1, 7))
                            edits.append((name, val))
                            state[name] = val
                    job.append((tuple(edits), xs))
                total += check(fn, lambda v: v if v % 4 else v % 31, k, (initial, tuple(job)))
    return total


if __name__ == "__main__":
    counts = hand_checks(), targeted(), random_checks()
    print("PASS hand, targeted and randomized checks", counts, "items", sum(counts))
