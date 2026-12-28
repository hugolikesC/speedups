"""Small differential tests against an uncached per-position evaluation."""

from random import Random

from candidate import run


def _reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    for changes, items in frames:
        state.update(changes)
        values = []
        for item in items:
            raw = score(item, lambda name: state[name]) if initial else score(item)
            values.append(post(raw))
        if k:
            positions = sorted(range(len(items)), key=lambda i: (-values[i], i))
            replies.append(tuple(positions[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def _check(score, post, payload):
    initial, frames = payload
    limit = min((len(items) for _, items in frames), default=0)
    for k in dict.fromkeys((0, min(limit, 1), min(limit, 4), limit)):
        expected = _reference(score, post, k, payload)
        actual = run(score, post, k, payload)
        assert type(actual) is tuple
        for reply in actual:
            assert type(reply) is tuple and all(type(v) is int for v in reply)
        assert actual == expected, (k, expected, actual)


def _identity(value):
    return value


def _plain(key):
    return key * 11 - 3 if key & 1 else -key


def _watched(key, read):
    if key % 7 == 0:
        return key
    choice = (read("mode") ^ key) & 1
    field = "left" if choice else "right"
    value = read(field)
    if value > key:
        value += read("offset") - read(field)
    return value - key + read("mode")


def _post(raw):
    return raw % 11 if raw % 3 else -(raw // 3)


def _edges():
    assert run(_identity, _identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    initial = (("mode", 0), ("left", -2), ("right", 6), ("offset", 4), ("idle", 9))
    huge = 1 << 250
    a = (1, 2, 1, 4, -huge, 7, huge, 0, 2)
    b = tuple(range(100, 180))
    c = (-13, -12, -13, -12) * 19
    for score, fields in ((_plain, ()), (_watched, initial)):
        _check(score, _post, (fields, ()))
        for items in ((), (-huge,), a, b, c, (3,) * 15, (1, 2, 2, 1)):
            _check(score, _post, (fields, (((), items),)))
        order = (a, a, b, c, a, b[::-1], a[::-1], b, (-91,), (-91,), (-91, 1))
        _check(score, _post, (fields, tuple(((), row) for row in order)))

    # Changes can arrive during empty batches. An old branch can become
    # active again even when the first change produced a tie.
    frames = (
        ((("mode", 1),), a),
        ((("idle", huge),), a),
        ((("mode", 1),), b),
        ((("offset", -huge), ("right", 4)), a),
        ((("mode", 0), ("left", 4)), a),
        ((("right", 4),), c),
        ((("left", huge),), c),
        ((("mode", 1),), b),
        ((("offset", 0),), a),
        ((), a),
    )
    _check(_watched, _post, (initial, frames[:1]))
    _check(_watched, _post, (initial, frames))
    empty = (((("mode", -1),), ()), ((("left", 2),), ()))
    _check(_watched, _post, (initial, frames[:3] + empty + frames[3:]))
    _check(_watched, _post, (initial, empty))


def _random_cases(seed):
    rng = Random(seed)
    names = ("mode", "left", "right", "offset", "idle")
    pool = tuple(range(-12, 13)) + (2**140 + 1, -2**201)
    for watched in (False, True):
        for job in range(12):
            initial = tuple((name, rng.choice(pool)) for name in names) if watched else ()
            frames = []
            for turn in range(rng.randint(1, 14)):
                if watched and job % 3:
                    changed = rng.sample(names, rng.randrange(len(names) + 1))
                    changes = tuple((key, rng.choice(pool)) for key in changed)
                else:
                    changes = ()
                size = rng.randint(1, 67)
                if turn and rng.randrange(3) == 0:
                    items = rng.choice(frames)[1]
                elif rng.randrange(2):
                    items = tuple(rng.choices(pool, k=size))
                else:
                    start = rng.randint(-100, 100)
                    items = tuple(range(start, start + size))
                frames.append((changes, items))
            _check(_watched if watched else _plain, _post, (initial, tuple(frames)))


if __name__ == "__main__":
    _edges()
    _random_cases(1)
    _random_cases(2)
