"""Differential checks for fresh and overlapping two-stage jobs."""

from random import Random

from candidate import run


def _reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    replies = []
    for changes, items in frames:
        state.update(changes)
        values = []
        for x in items:
            raw = score(x, state.__getitem__) if initial else score(x)
            values.append(post(raw))
        if k:
            positions = sorted(range(len(values)), key=lambda i: (-values[i], i))
            replies.append(tuple(positions[:k]))
        else:
            replies.append(tuple(values))
    return tuple(replies)


def _check(score, post, payload, ranks):
    before = repr(payload)
    for k in ranks:
        expected = _reference(score, post, k, payload)
        got = run(score, post, k, payload)
        assert type(got) is tuple and got == expected
        for frame in got:
            assert type(frame) is tuple and all(type(x) is int for x in frame)
        assert repr(payload) == before


_BIG = 1 << 157
_FIELDS = (("side", 0), ("left", 9), ("right", 9), ("extra", 2),
           ("margin", -3), ("unused", 8))


def _branch(x, read):
    if x % 5 == 0:
        return x * 3
    if x < 0:
        return read("margin") - x
    name = "right" if read("side") & 1 else "left"
    base = read(name)
    if x & 1:
        base += read(name)
    if base % 3:
        base += read("extra")
    return base - x


def _cases():
    assert run(int, int, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    _check(abs, int, ((), ()), (0, 2))
    _check(_branch, int, (_FIELDS, ()), (0,))
    _check(abs, int, ((), (((), ()),)), (0,))
    _check(int, int, ((), (((), (-_BIG,)),)), (0, 1))
    _check(_branch, abs, (_FIELDS, (((("left", -_BIG),), (1,)),)), (0, 1))

    # Install an untraced index first. The selector then changes without
    # changing the raw result. Later edits to the new dependency must count.
    keys = (0, 1, 2, 3, -1, 1, 5)
    frames = (
        ((), keys), ((), keys[::-1]), ((("unused", 9),), keys[::-1]),
        ((("side", 1),), keys), ((("side", 1),), keys),
        ((("left", _BIG),), keys), ((("right", -_BIG), ("extra", -1)), keys),
        ((("unused", -7),), keys), ((("margin", _BIG),), keys[::-1]),
        ((("left", 9), ("side", 0), ("extra", 7)), keys), ((), (1,)),
        ((), (1,)), ((), (2,)),
    )
    _check(_branch, int, (_FIELDS, frames), (0, 1))
    _check(_branch, lambda n: n // 4, (_FIELDS, frames[:10]), (0, 3, 7))
    _check(_branch, abs, (_FIELDS, frames + (((("side", 1),), ()), ((), keys))), (0,))

    # Equal projected vectors may reuse positions. A uniform intervening
    # batch must not leave the old vector paired with the uniform reply.
    vectors = tuple(((), xs) for xs in ((6, 2, 8, 0), (7, 3, 9, 1),
                                        (5, 5, 5, 5), (6, 2, 8, 0)))
    _check(int, lambda x: x // 2, ((), vectors), (0, 1, 2, 4))

    paired = tuple(i // 2 for i in range(256))
    _check(lambda x: x % 4, lambda n: 1 - n, ((), (((), paired),)), (0, 1, 3, 256))
    assert run(lambda x: x % 4, lambda n: 1 - n, 3, ((), (((), paired),))) == ((0, 1, 8),)
    unique = tuple(range(-96, 96))
    _check(lambda x: -_BIG, abs, ((), (((), unique),)), (0, 1, 8))
    _check(int, int, ((), (((), (-_BIG,) * 128),)), (0, 5))
    _check(_branch, lambda x: x % 3, (_FIELDS, (((), unique),)), (0, 5, 192))
    # The sample and the endpoints can both overstate repetition.
    mixed = (0,) * 16 + tuple(range(200, 320)) + (0,)
    waves = (((), mixed), ((), (0,) + unique + (0,)), ((), unique[::-1]),
             ((), (1, 2, 3)), ((), unique), ((), unique))
    _check(int, lambda x: -x, ((), waves), (0, 1, 2, 3))


def _randomized(seed):
    rng = Random(seed)
    for watched in (False, True):
        for _ in range(14):
            state = dict(_FIELDS) if watched else {}
            prior = ()
            frames = []
            for _ in range(rng.randint(1, 12)):
                changed = []
                if watched:
                    for name in rng.sample(tuple(state), rng.randrange(len(state) + 1)):
                        value = rng.choice((state[name], rng.randrange(-20, 20), _BIG, -_BIG))
                        changed.append((name, value))
                        state[name] = value
                if prior and rng.randrange(2):
                    items = prior if rng.randrange(2) else prior[::-1]
                else:
                    width = rng.choice((3, 50, 500))
                    items = tuple(rng.choice((rng.randrange(-width, width), -2, -1, _BIG))
                                  for _ in range(rng.randrange(130)))
                frames.append((tuple(changed), items))
                prior = items
            shortest = min(len(items) for _, items in frames)
            ranks = (0, 1, shortest) if shortest else (0,)
            score = _branch if watched else lambda x: x * 5 - x % 7
            _check(score, lambda x: x // 3, (_FIELDS if watched else (), tuple(frames)), ranks)


if __name__ == "__main__":
    _cases()
    _randomized(1)
    _randomized(2)
    print("Hand cases and seeded comparisons passed")
