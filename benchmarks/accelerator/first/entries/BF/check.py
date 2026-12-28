"""Small deterministic comparisons with a fresh calculation at each position."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    result = []
    for changes, items in frames:
        fields.update(changes)
        if initial:
            values = [post(score(x, fields.__getitem__)) for x in items]
        else:
            values = [post(score(x)) for x in items]
        if k:
            order = sorted(range(len(items)), key=lambda p: (-values[p], p))
            result.append(tuple(order[:k]))
        else:
            result.append(tuple(values))
    return tuple(result)


def check(score, post, k, payload):
    expected = reference(score, post, k, payload)
    actual = run(score, post, k, payload)
    assert type(actual) is tuple
    for row in actual:
        assert type(row) is tuple and all(type(v) is int for v in row)
    assert actual == expected, (k, actual, expected)
    return actual


def identity(x):
    return x


def folded(x):
    return (x * x - 1) // 7


def watch(x, read):
    if x < 0:
        return x
    if x % 2:
        return x + read("base") + read("base")
    return x + read("right" if read("mode") % 2 else "left")


def shifted(x, read):
    return x + read("mode")


FIELDS = (("mode", 0), ("left", 2), ("right", 2), ("base", -1), ("unused", 0))
BIG = (1 << 257) + 7


def hand():
    assert check(identity, identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    for score, fields in ((identity, ()), (watch, FIELDS)):
        assert check(score, folded, 0, (fields, ())) == ()
        assert check(score, folded, 0, (fields, (((), ()),))) == ((),)
        for k in (0, 1):
            check(score, identity, k, (fields, (((), (-BIG,)),)))
            check(score, identity, k, (fields, (((), (BIG,)), ((), (BIG,)))))

    # Switching the selector leaves the answers equal until right changes.
    items = (0, 1, -2, 2, -1, 3, 0, 2)
    edits = ((), (("unused", 4),), (("mode", 1),), (("right", -5),),
             (("left", BIG),), (("right", -5),))
    payload = FIELDS, tuple((changes, items) for changes in edits)
    first = (2, -1, -2, 4, -1, 1, 2, 4)
    last = (-5, -1, -2, -3, -1, 1, -5, -3)
    assert check(watch, identity, 0, payload) == (first,) * 3 + (last,) * 3
    assert check(watch, identity, 3, payload) == ((3, 7, 0),) * 3 + ((5, 1, 4),) * 3
    check(watch, folded, 0, (FIELDS, (((), items), ((("left", -BIG),), ()),
                                       ((), ()), ((), items[::-1]), ((), items))))


def transitions():
    row = tuple(range(180))
    # Reordered rows can seed an untracked table. A field edit must clear it.
    frames = (((), row), ((), row[::-1]), ((("base", BIG),), row),
              ((("mode", 1),), row), ((("right", -BIG),), row[::-1]))
    for k in (0, 1, 4, 180):
        check(watch, folded, k, (FIELDS, frames))
    broad = tuple(((("mode", n),), row) for n in range(8))
    check(shifted, folded, 2, (FIELDS, broad))

    # Exercise retirement and disjoint requests, including heap ties.
    repeated = tuple(range(8)) * 20
    rows = tuple(((), repeated + tuple(range(i, i + 96))) for i in range(50, 1550, 100))
    rows += (((), (BIG,) * 170), ((), (-BIG,) * 180))
    assert check(identity, folded, 3, ((), rows))[-1] == (0, 1, 2)


def randomized():
    pool = tuple(range(-9, 16)) + (-BIG, BIG, BIG + 1)
    names = tuple(dict(FIELDS))
    for seed in (1, 2):
        rng = Random(seed)
        for score, fields in ((identity, ()), (watch, FIELDS), (shifted, FIELDS)):
            for k in (0, 1, 2, 7):
                for _ in range(6):
                    frames = []
                    for step in range(12):
                        changes = ()
                        if fields and step % 5:
                            count = rng.choice((1, 1, 2, len(fields)))
                            changes = tuple((name, rng.choice(pool))
                                            for name in rng.sample(names, count))
                        if step % 4 == 0:
                            items = tuple(rng.choice(pool) for _ in range(rng.randint(k, 56)))
                        elif step % 4 == 3:
                            items = items[::-1]
                        frames.append((changes, items))
                    check(score, folded, k, (fields, tuple(frames)))


if __name__ == "__main__":
    hand()
    transitions()
    randomized()
