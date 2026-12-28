"""Small differential checks with fresh per-position evaluation."""

from random import Random

from candidate import run


def _reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    for changes, items in frames:
        state.update(changes)
        values = []
        for x in items:
            raw = score(x, state.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            answers.append(tuple(order[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def _check(score, post, ks, payload):
    original = repr(payload)
    for k in ks:
        expected = _reference(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple and len(actual) == len(expected)
        for i, (row, answer) in enumerate(zip(actual, expected)):
            assert type(row) is tuple and all(type(x) is int for x in row)
            assert row == answer, (k, i, row, answer)
        assert repr(payload) == original
    return len(ks) * sum(len(items) for _, items in payload[1])


def _same(x):
    return x


def _watched(x, read):
    if x % 7 == 0:
        return x
    field = "left" if (x + read("gate")) % 2 else "right"
    y = read(field) * x
    if y < 0:
        y += read("offset")
    return y + read(field)


def _grade(value):
    return value // 5 if value < 0 else 4 - value % 9


def _edges():
    big = 1 << 180
    state = (("gate", 0), ("left", -2), ("right", 3), ("offset", big))
    tiny = ((), (((), (4, 7, 4)),))
    assert run(_same, _same, 2, tiny) == ((1, 0),)
    total = _check(_same, _same, (0, 1, 2, 3), tiny)
    for fn, initial in ((_same, ()), (_watched, state)):
        total += _check(fn, _grade, (0, 1), (initial, ()))
        total += _check(fn, _grade, (0, 1), (initial, (((), (-big,)),)))
        total += _check(fn, _grade, (0,), (initial, (((), ()), ((), ()))))
    changes = ((("gate", 1),), (("left", big), ("right", -big)))
    frames = (((), (2, 1)), (changes[0], ()), (changes[1], ()), ((), (2, 1)))
    total += _check(_watched, _grade, (0, 1, 2), (state, ((changes[1], (1, 2)),)))
    return total + _check(_watched, _grade, (0,), (state, frames))


def _rank():
    # With k = 3 the stride is 8. The sample can miss almost every
    # high value, hit only high ties, or land in one large tie at the cut.
    n = 192
    rows = [
        tuple(-1 if i % 8 == 0 else n - i for i in range(n)),
        tuple(10 if i % 8 == 0 else -1 for i in range(n)),
        tuple(4 if i in (33, 83) else 1 for i in range(n)),
        (-1,) * n,
        tuple((1 << 150) * (i % 5 - 2) for i in range(n)),
    ]
    return _check(_same, _same, (0, 1, 3, 16, 17, n),
                  ((), tuple(((), items) for items in rows)))


def _phases():
    first = tuple(range(160))
    second = first[:70] + (-101, -102) + first[72:]
    rows = (first, first, second, second[::-1], first[5:], (-2,) * 160,
            tuple(range(-350, -50)), tuple(range(1, 32)), tuple(range(32)))
    frames = tuple(((), row) for row in rows)
    total = _check(lambda x: x % 4 if x >= 0 else x, _grade, (0, 1, 6), ((), frames))
    fields = (("gate", 1), ("left", -2), ("right", 3), ("offset", 1))
    edits = ((), (("right", 3),), (), (), (("gate", 0),),
             (("left", -1),), (("offset", -5),), (), ())
    return total + _check(_watched, _grade, (0, 1, 6), (fields, tuple(zip(edits, rows))))


def _grouping():
    repeated = tuple(range(64)) * 2
    rotated = repeated[3:] + repeated[:3]
    changed = rotated[:80] + (-1, -2) + rotated[82:]
    ks = (0, 1, 8, 128)
    total = _check(lambda x: x % 4, _grade, ks, ((), (((), repeated),)))

    def bucket(x, read):
        z = x + read("shift")
        return z % 4 if read("small") else z

    state = (("shift", 0), ("small", 1))
    frames = (((), repeated), ((), rotated), ((), changed),
              ((("shift", 1),), repeated), ((("shift", 5),), repeated),
              ((("small", 0),), repeated), ((), changed))
    return total + _check(bucket, _grade, ks, (state, frames))


def _random(seed):
    rng = Random(seed)
    fields = (("gate", 0), ("left", 2), ("right", 1), ("offset", -4))
    names = [name for name, _ in fields]
    frames = []
    for i in range(18):
        n = rng.choice((9, 31, 32, 65, 127, 128, 175))
        if i and i % 4 == 1:
            items = frames[-1][1]
        elif i % 3 == 0:
            items = tuple(rng.randint(-4, 4) for _ in range(n))
        else:
            items = tuple(rng.randint(-200, 200) for _ in range(n))
        edited = rng.sample(names, rng.choice((0, 0, 1, 2, 4)))
        changes = tuple((key, rng.randint(-3, 3)) for key in edited)
        frames.append((changes, items))
    ks = (0, 1, 5)
    total = _check(_watched, _grade, ks, (fields, tuple(frames)))
    plain = tuple(((), items) for _, items in frames)
    return total + _check(lambda x: x // 3, _grade, ks, ((), plain))


if __name__ == "__main__":
    positions = _edges() + _rank() + _phases() + _grouping() + _random(1) + _random(2)
    print("Passed differential checks on", positions, "positions.")
