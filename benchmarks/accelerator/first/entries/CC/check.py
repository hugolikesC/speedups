"""Differential checks of first-job mapping and selection."""

from random import Random

from candidate import run


def _direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        fields.update(changes)
        if initial:
            values = [post(score(x, fields.__getitem__)) for x in items]
        else:
            values = [post(score(x)) for x in items]
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(order[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def _check(score, post, payload, ranks):
    for k in ranks:
        expected = _direct(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        assert all(type(row) is tuple and all(type(i) is int for i in row)
                   for row in actual)
        assert actual == expected, (k, payload, actual, expected)


def _identity(x):
    return x


def _branch(x, read):
    if x % 7 == 0:
        return -x
    if read("switch") & 1:
        return x + read("east") - read("fee") - read("fee")
    return x + read("west")


def _hand():
    huge = 1 << 250
    assert run(_identity, _identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    for initial, score in (((), _identity), ((("x", huge),), lambda x, r: r("x") - x)):
        _check(score, _identity, (initial, ()), (0, 1))
        _check(score, _identity, (initial, (((), ()),)), (0,))
        _check(score, _identity, (initial, (((), (-huge,)),)), (0, 1))
        _check(score, _identity, (initial, (((), (huge,) * 24),) * 5), (0, 1, 7, 24))

    keys = tuple(range(-25, 25)) + (-huge, huge, -huge, -1, -2)
    for score, post in ((_identity, _identity), (lambda x: x % 5, _identity),
                        (_identity, lambda x: x % 2), (lambda x: -huge, abs)):
        for orders in ((keys,), (keys, keys[::-1], keys, keys[3:] + keys[:3])):
            payload = ((), tuple(((), items) for items in orders))
            _check(score, post, payload, (0, 1, 5, 31, len(keys)))

    # The first replacement is part of the constant state. Later writes repeat it.
    initial = (("switch", 1), ("east", 4), ("west", 2), ("fee", 1))
    frozen = (((("west", huge), ("switch", 0)), keys), ((), keys),
              ((("west", huge),), keys[::-1]), ((("switch", 0),), keys))
    _check(_branch, abs, (initial, frozen), (0, 1, 9))

    # Switch branches without changing the score, then change the new dependency.
    items = (1, 2, 7, 2, -4)
    moving = (((), items), ((("switch", 0),), items), ((("west", 11),), items),
              ((("east", -huge),), (7,)), ((("switch", 1),), (7,)),
              ((("fee", -huge),), items), ((("fee", 0), ("east", 1)), items))
    _check(_branch, _identity, (initial, moving), (0, 1))
    empty = (((), items), ((("switch", 0),), ()), ((("west", 30),), ()), ((), items))
    _check(_branch, abs, (initial, empty), (0,))

    # A later tie cannot win. An earlier tie or a declining winner can change order.
    row = (0, 1, 2, 3, 4, 3)
    initial = tuple((str(i), v) for i, v in enumerate((0, 10, 8, 5, 2)))
    writes = ((), (("3", 8),), (("4", 8),), (("0", 8),), (("1", 1),),
              (("0", 0), ("3", 20)), (("2", -huge),), (("3", -huge),))
    payload = initial, tuple((change, row) for change in writes)
    _check(lambda x, read: read(str(x)), _identity, payload, (0, 1, 2, 4, 6))


def _random():
    rng = Random(592617)
    pool = tuple(range(-14, 16)) + (1 << 147, -(1 << 200))
    names = ("switch", "east", "west", "fee", "unused")
    for watch in (False, True):
        for _ in range(90):
            score = _branch if watch else lambda x: x * x - 3
            post = rng.choice((_identity, abs, lambda x: x % 4, lambda x: x // 7))
            initial = tuple((name, rng.choice(pool)) for name in names) if watch else ()
            k = rng.choice((0, 1, 2, 5, 8))
            row = tuple(rng.choices(pool, k=rng.randint(k, 40)))
            frames = []
            for _ in range(rng.randint(1, 16)):
                if rng.randrange(4) == 0:
                    row = tuple(rng.choices(pool, k=rng.randint(k, 40)))
                elif rng.randrange(5) == 0:
                    row = row[::-1]
                edits = ()
                if watch and rng.randrange(4):
                    edits = tuple((name, rng.choice(pool))
                                  for name in rng.sample(names, rng.randrange(6)))
                frames.append((edits, tuple(list(row))))
            _check(score, post, (initial, tuple(frames)), (0, k) if k else (0,))


if __name__ == "__main__":
    _hand()
    _random()
