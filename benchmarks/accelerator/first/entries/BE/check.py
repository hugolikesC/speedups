"""Small deterministic comparisons with fresh per-position evaluation."""

from random import Random

from candidate import run


_BIG = 1 << 185
_FIELDS = (("switch", 0), ("left", 7), ("right", 7), ("adjust", -9))


def _fresh(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    replies = []
    for changes, items in frames:
        fields.update(changes)
        values = []
        for x in items:
            raw = score(x, fields.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            positions = sorted(range(len(values)), key=lambda i: (-values[i], i))
            replies.append(tuple(positions[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def _check(score, post, k, payload):
    before = repr(payload)
    expected = _fresh(score, post, k, payload)
    actual = run(score, post, k, payload)
    assert before == repr(payload)
    assert type(actual) is tuple and len(actual) == len(expected)
    for i, (reply, correct) in enumerate(zip(actual, expected)):
        assert type(reply) is tuple and all(type(v) is int for v in reply)
        assert reply == correct, (k, i, reply[:15], correct[:15])
    return actual


def _same(x):
    return x


def _plain(x):
    return x // 2 if x % 3 else -x


def _watched(x, read):
    if not x % 7:
        return x
    field = "right" if (read("switch") + x) % 2 else "left"
    factor = read(field)
    if factor % 3 == 0:
        return x * factor + read("adjust") - read(field)
    return x + factor + read("switch") % 2


def _band(x):
    return -(x // 4) if x % 5 else x % 11 - 6


def _basic():
    prime = ((), (((), (4, 7, 4)),))
    assert _check(_same, _same, 2, prime) == ((1, 0),)
    assert _check(_same, _same, 0, ((), ())) == ()
    assert _check(_watched, _band, 0, (_FIELDS, ())) == ()
    assert _check(_same, _same, 0, ((), (((), ()),))) == ((),)
    single = (_FIELDS, (((("left", -_BIG),), (2,)),))
    for k in (0, 1):
        _check(_watched, _same, k, single)
        _check(_plain, _band, k, ((), (((), (-_BIG,)),)))
    tie = ((), (((), (-5,) * 35),))
    assert _check(_same, _same, 4, tie) == ((0, 1, 2, 3),)
    repeated = (0, 1, 2, 3) * 4
    pair = ((), (((), repeated), ((), repeated[::-1])))
    assert _check(lambda x: x // 2, lambda v: v * v, 3, pair) == ((2, 3, 6), (0, 1, 4))
    items = (-_BIG, _BIG, -3, -3, 0, 1, 2, 3, 5, 8, 11) * 3
    for k in (0, 1, 3, len(items)):
        _check(_watched, _band, k, (_FIELDS, (((), items),)))
        _check(_plain, _band, k, ((), (((), items),)))


def _branches():
    def choose(x, read):
        if x == 0:
            return 0
        return x + read("right" if read("switch") else "left")

    items = (0, 1, 1, -2)
    frames = (((), items), ((("switch", 1),), items), ((("right", -3),), items),
              ((("left", 70),), items), ((("right", -3),), items),
              ((("switch", 0), ("left", -5)), items[::-1]))
    old = _check(choose, _same, 0, (_FIELDS, frames))
    assert old[0] == old[1] == (0, 8, 8, 5)
    assert old[2] == old[3] == old[4] == (0, -2, -2, -5)
    assert old[-1] == (-7, -4, -4, 0)
    _check(choose, _same, 3, (_FIELDS, frames))
    gap = (((), items), ((("left", 0),), ()), ((), items), ((), ()))
    assert _check(choose, _same, 0, (_FIELDS, gap))[2] == items
    assert old[0] == (0, 8, 8, 5)


def _turnover():
    base = tuple(range(96))
    distant = tuple(range(500, 596))
    mixed = (base, distant, distant[::-1], base[1:] + base[:1],
             tuple(range(-400, -304)), base, (0,) * 96, base)
    for k in (0, 1, 5):
        _check(_same, _same, k, ((), tuple(((), row) for row in mixed)))
    changes = (((), base), ((("left", 11),), distant), ((), base),
               ((("left", 11),), base), ((("left", -30),), base),
               ((("left", 7),), distant[::-1]))
    _check(lambda x, read: x + read("left"), _same, 3, (_FIELDS, changes))
    # Many distinct sources share very few post inputs across a cache reset.
    chunks = tuple(((), tuple(range(i, i + 850))) for i in range(0, 5100, 850))
    _check(lambda x: x % 13, _band, 4, ((), chunks + chunks[:1]))
    _check(_plain, _band, 0, ((), (((), (9, -2) * 2050),)))


def _random(seed):
    rng = Random(seed)
    pool = (_BIG, -_BIG, 0, -1, 1, 2, 3, 5, 7)
    for initial, score in (((), _plain), (_FIELDS, _watched)):
        for _ in range(36):
            k = rng.choice((0, 0, 1, 2, 7))
            frames = []
            state = dict(initial)
            for _ in range(rng.randint(1, 9)):
                changes = []
                for field in rng.sample(list(state), rng.randint(0, len(state))):
                    value = rng.choice((state[field], rng.randrange(-9, 10), rng.choice(pool)))
                    state[field] = value
                    changes.append((field, value))
                if frames and rng.randrange(3) == 0:
                    items = frames[-1][1]
                    if rng.randrange(2):
                        items = items[::-1]
                else:
                    items = tuple(rng.choice(pool) if rng.randrange(2) else rng.randrange(-60, 61)
                                  for _ in range(rng.randint(k, 84)))
                frames.append((tuple(changes), items))
            _check(score, _band, k, (initial, tuple(frames)))


if __name__ == "__main__":
    _basic()
    _branches()
    _turnover()
    _random(1)
    _random(2)
    print("PASS direct comparisons, ties, dependency changes and turnover")
