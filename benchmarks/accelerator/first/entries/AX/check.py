"""Independent per-position evaluation and full sorting checks."""

from random import Random

from candidate import run


def _direct(score, post, k, payload):
    initial, frames = payload
    fields = dict(initial)
    answers = []
    for changes, items in frames:
        fields.update(changes)
        values = []
        for x in items:
            raw = score(x, lambda name: fields[name]) if initial else score(x)
            values.append(post(raw))
        if k:
            order = sorted((-v, pos) for pos, v in enumerate(values))
            answers.append(tuple(pos for _, pos in order[:k]))
        else:
            answers.append(tuple(values))
    return tuple(answers)


def _compare(score, post, initial, frames, ranks):
    payload = (initial, frames)
    saved = []
    for k in ranks:
        expected = _direct(score, post, k, payload)
        result = run(score, post, k, payload)
        assert type(result) is tuple and len(result) == len(frames)
        for reply in result:
            assert type(reply) is tuple and all(type(x) is int for x in reply)
        assert result == expected, (k, payload, result, expected)
        saved.append((result, expected))
    assert all(result == expected for result, expected in saved)


def _identity(x):
    return x


def _watch(x, read):
    if x % 7 == 0:
        return x
    field = ("a", "b", "c")[(read("mode") + x) % 3]
    delta = read(field)
    if delta < 0:
        delta -= read("offset")
    return x + delta + read(field)


def _band(x):
    return -abs(x - 3) // 5


def _edges(initial, huge):
    assert run(_identity, _identity, 2, ((), (((), (4, 7, 4)),))) == ((1, 0),)
    for score, start in ((_identity, ()), (_watch, initial)):
        change = (("mode", 1),) if start else ()
        _compare(score, _identity, start, (), (0, 1))
        _compare(score, _identity, start, ((change, ()),), (0,))
        for items in ((-1,), (huge,) * 5, (-huge, -1, -2, -2, 0, huge, -huge)):
            _compare(score, _band, start, ((change, items),), (0, 1, len(items)))

    base = tuple(range(-8, 8))
    frames = (
        ((), base), ((), base[::-1]), ((), (huge,) + base), ((), base),
        ((("mode", 1),), base), ((("b", -huge),), base),
        ((("mode", 1),), base), ((("offset", huge),), base[::-1]),
        (initial, base), ((), base), ((), base[::-1]),
    )
    _compare(_watch, _identity, initial, frames, (0, 1, 7, 16))
    _compare(_watch, _band, initial, frames + (
        ((("a", -9),), ()), ((), base), ((), ()), ((), base),
    ), (0,))
    _compare(_watch, _band, initial, frames + (
        ((("mode", 2),), (huge,)), ((), base), ((), (-1,)), ((), base),
    ), (0, 1))


def _reuse(initial):
    # Different ordered keys produce the same ordered scores.
    a = tuple(range(64))
    b = tuple(x + 100 for x in a)
    c = b + (b[0],) * 80
    frames = tuple(((), xs) for xs in (
        a, b, c, c[::-1], a, a[::-1], (9,) * 61, (8,) * 61,
        tuple(range(201, 280)), tuple(range(201, 280)), (0, -2, 1, 3),
    ))
    _compare(lambda x: (x % 100) // 4, _band, (), frames, (0, 1, 2, 4))
    _compare(lambda x: -8, _identity, (), frames, (0, 1, 4))
    repeated = (((), a * 3), ((), a[::-1]), ((), (-19,) + a), ((), b))
    _compare(_watch, _band, initial, repeated, (0, 1, 13, 64))
    _compare(_identity, _band, (), (((), (-(1 << 90),) * 32),), (0, 1, 32))

    def offset(x, read):
        return x // 4 + read("offset")

    edits = tuple(((("offset", v),), a) for v in (0, 1, -1, 15, 100, 101))
    edits += (((("mode", 2),), a), ((), a[::-1]), (initial, a))
    _compare(offset, _band, initial, edits, (0, 1, 17, 64))


def _random_cases(initial, huge):
    for seed in (1, 2):
        rng = Random(seed)
        pool = tuple(range(-10, 11)) + (-huge, huge, 0, -1, -2)
        for score, start in ((_identity, ()), (_watch, initial)):
            for _ in range(14):
                frames = []
                for _ in range(rng.randint(1, 9)):
                    n = rng.choice((1, 4, 12, 31, 32, 33, 81))
                    if frames and rng.randrange(3) == 0:
                        items = frames[-1][1][::rng.choice((-1, 1))]
                    else:
                        items = tuple(rng.choices(pool, k=n))
                    changes = tuple((name, rng.choice(pool)) for name, _ in start
                                    if rng.randrange(6) == 0)
                    frames.append((changes, items))
                smallest = min(len(items) for _, items in frames)
                ranks = (0, 1, rng.randint(1, smallest), smallest)
                _compare(score, _band, start, tuple(frames), ranks)


def main():
    initial = (("mode", 0), ("a", -2), ("b", 1), ("c", 1), ("offset", -1))
    huge = (1 << 200) + 7
    _edges(initial, huge)
    _reuse(initial)
    _random_cases(initial, huge)


if __name__ == "__main__":
    main()
