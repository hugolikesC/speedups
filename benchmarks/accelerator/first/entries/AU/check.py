"""Independent full evaluation and stable position ranking."""

from random import Random

import candidate


def oracle(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    answers = []
    for changes, items in frames:
        fields.update(changes)
        row = []
        for item in items:
            raw = score(item, fields.__getitem__) if initial else score(item)
            row.append(post(raw))
        if k:
            positions = sorted(range(len(row)), key=lambda i: (-row[i], i))
            answers.append(tuple(positions[:k]))
        else:
            answers.append(tuple(row))
    return tuple(answers)


def check(held, score, post, payload, ranks):
    before = repr(payload)
    for k in ranks:
        expected = oracle(score, post, k, payload)
        result = candidate.run(score, post, k, payload)
        assert type(result) is tuple
        assert all(type(row) is tuple and all(type(x) is int for x in row) for row in result)
        assert result == expected, (k, payload, expected, result)
        assert before == repr(payload)
        held.append((result, expected))


def identity(x):
    return x


def choose(x, read):
    if x == 0:
        return 8
    if x < 0:
        return read("fixed")
    field = "left" if read("switch") else "right"
    return read(field) + read(field) + x


def mixed(x, read):
    if x % 5 == 0:
        return x
    j = (read("gate") + x) % 4
    value = read(str(j))
    if value & 1:
        value += read(str((value + j) % 4))
    return value - read(str(j)) // 2 + x


def separate(x, read):
    return read(str(x))


def bucket(x):
    return x // 3 if x & 1 else x % 5 - 7


def examples(held):
    small = ((), (((), (4, 7, 4)),))
    assert candidate.run(identity, identity, 2, small) == ((1, 0),)
    check(held, identity, identity, small, (0, 1, 2, 3))
    check(held, identity, identity, ((), ()), (0, 1))
    check(held, identity, identity, ((), (((), ()),)), (0,))
    check(held, identity, identity, ((), (((), (-3,)),) * 6), (0, 1))
    check(held, identity, bucket, ((), (((), (2, -3) * 47),)), (0, 1, 31, 94))
    check(held, identity, identity, ((), tuple(((), tuple(range(i, i+9)))
                                               for i in range(0, 100, 10))), (0, 3))

    initial = (("fixed", 8), ("switch", 1), ("left", 1), ("right", 1))
    check(held, choose, bucket, (initial, ()), (0, 2))
    row = (2, 0, -1, 2, 1)
    # The switch initially leaves all outputs unchanged. A later tie at
    # the cutoff must admit the earlier position. An old branch then moves.
    edits = ((), (("switch", 0),), (("right", 2),), (("right", 3),),
             (("left", 2 ** 240),), (("fixed", -10 ** 80),),
             (("switch", 1), ("left", -900)), (("left", -900),))
    stream = initial, tuple((change, row) for change in edits)
    assert candidate.run(choose, identity, 2, stream)[:4] == ((1, 2),) * 3 + ((0, 1),)
    check(held, choose, identity, stream, (0, 1, 2, 4, 5))
    check(held, choose, bucket, stream, (0, 2))
    check(held, choose, bucket, (initial, ((edits[1], row * 12),)), (0, 1, 4))

    gap = (((), row), ((("left", 22),), ()), ((), ()), ((), row[::-1]),
           ((("switch", 0), ("right", -50)), (0,)), ((), row),
           ((("right", 4),), row), ((), ()))
    check(held, choose, identity, (initial, gap), (0,))
    shifted = ((), (((), (9, 4, 3)), ((), (9, 4, 1)), ((), (4, 9, 3)),
                    ((), (3, 9, 4)), ((), (4, 4, 9)), ((), (9, 9, 9))))
    check(held, identity, identity, shifted, (0, 1, 2, 3))

    # Only one source changes at a time. An equal score can displace
    # a winner by position. A key edited while absent must be fresh later.
    fields = tuple((str(i), x) for i, x in enumerate((0, 7, 9, 7, 0, 0)))
    order = (0, 1, 2, 3, 4, 5, 1, 0)
    other = (2, 4, 5, 3, 4, 4, 5, 2)
    sparse = (fields, (((), order), ((("0", 6),), order), ((("0", 7),), order),
                       ((("2", -20),), order), ((("0", 6),), order), ((), other),
                       ((("1", 14),), other), ((), order), ((), order[::-1])))
    assert candidate.run(separate, identity, 2, sparse)[:5] == (
        (2, 1), (2, 1), (2, 0), (0, 1), (1, 3))
    check(held, separate, identity, sparse, (0, 1, 2, 5, 8))


def random_jobs(held):
    names = ("gate", "0", "1", "2", "3")
    pool = tuple(range(-18, 19)) + (0, 0, 1, 2 ** 300, -(2 ** 273) + 41)
    for seed in (1, 2):
        rng = Random(seed)
        for mode in ("plain", "sparse", "dense"):
            score = identity if mode == "plain" else mixed
            for count in (1, 2, 3, 4, 8, 15, 26):
                initial = () if mode == "plain" else tuple((s, rng.choice(pool)) for s in names)
                for minimum in (0, 1, 4):
                    frames = []
                    items = ()
                    for i in range(count):
                        if mode == "plain":
                            edits = ()
                        else:
                            m = len(names) if mode == "dense" else rng.randrange(3)
                            edits = tuple((s, rng.choice(pool)) for s in rng.sample(names, m))
                        if not i or i % 4 == 0:
                            n = rng.randint(minimum, 58)
                            items = tuple(rng.choice(pool) for _ in range(n))
                        elif i % 4 == 2:
                            items = items[::-1]
                        if not minimum and i % 6 == 5:
                            items = ()
                        frames.append((edits, items))
                    ranks = (0,) if not minimum else (0, 1, minimum) if minimum > 1 else (0, 1)
                    check(held, score, bucket, (initial, tuple(frames)), ranks)


def main():
    held = []
    examples(held)
    random_jobs(held)
    assert all(result == expected for result, expected in held)
    print("PASS", len(held), "retained runs and hand checks")


if __name__ == "__main__":
    main()
