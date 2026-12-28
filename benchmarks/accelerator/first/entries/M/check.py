"""Fresh per-position oracle and small deterministic regression cases."""

from random import Random

from candidate import run


def _fresh(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    for changes, items in frames:
        state.update(changes)
        values = []
        for item in items:
            raw = score(item, state.__getitem__) if initial else score(item)
            values.append(post(raw))
        if k:
            values = sorted(range(len(items)), key=lambda j: (-values[j], j))[:k]
        answers.append(tuple(values))
    return tuple(answers)


def _check(score, post, k, payload):
    expected = _fresh(score, post, k, payload)
    answer = run(score, post, k, payload)
    assert type(answer) is tuple and len(answer) == len(expected)
    for frame, (got, want) in enumerate(zip(answer, expected)):
        assert type(got) is tuple and all(type(x) is int for x in got)
        assert got == want, (frame, k, got, want)
    return answer


def _identity(x):
    return x


def _plain(rows):
    return (), tuple(((), row) for row in rows)


def _hand():
    assert _check(_identity, _identity, 2, _plain(((4, 7, 4),))) == ((1, 0),)
    for k in (0, 1):
        assert _check(_identity, _identity, k, ((), ())) == ()
        _check(_identity, abs, k, _plain(((-(1 << 200),),)))
    assert _check(abs, _identity, 0, _plain(((), (), (-2,), ()))) == ((), (), (2,), ())

    def score(item, read):
        if item == 0:
            return -1
        if item == 1:
            return read("right" if read("mode") else "left")
        return read("gain") + read("gain")

    state = (("left", 10), ("right", 11), ("mode", 0), ("gain", 8), ("idle", 0))
    row = (0, 1, 2, 1, 0)
    edits = ((), (("idle", 1),), (("mode", 1),), (("left", 35),),
             (("right", -15),), (("right", -15),), (("gain", 0),), (("mode", 0),))
    frames = tuple((edit, row) for edit in edits)
    def bucket(x):
        return x // 10
    results = _check(score, bucket, 0, (state, frames))
    assert results[2] == (-1, 1, 1, 1, -1)
    assert results[4] == (-1, -2, 1, -2, -1)
    assert _check(score, bucket, 2, (state, frames))[-1] == (1, 3)
    with_empty = frames[:4] + ((edits[4], ()), ((), row))
    assert _check(score, bucket, 0, (state, with_empty))[-1] == results[4]
    _check(score, bucket, 0, (state, ()))


def _ranking():
    huge = 1 << 300
    sparse = tuple(-huge if i % 8 == 0 else i for i in range(256))
    tied = tuple(-huge + (i in (4, 5)) for i in range(256))
    rows = (sparse, tied, (-huge,) * 128, (huge,) * 129,
            tuple(range(200)), tuple(range(199, -1, -1)), sparse)
    for k in (1, 4, 8, 128):
        _check(_identity, _identity, k, _plain(rows))
    assert _check(_identity, _identity, 4, _plain(rows))[1] == (4, 5, 0, 1)


def _reuse():
    _check(lambda x: x // 16, abs, 0, _plain((tuple(range(512)),)))
    _check(_identity, _identity, 4, _plain((tuple(range(1024)),)))
    # A narrow raw prefix is followed by unique values.
    rare = (tuple(range(200)), tuple(range(500, 700)), tuple(range(200)))
    _check(lambda x: 0 if x < 16 else x, abs, 3, _plain(rare))
    # Repetition in the prefix, many distinct later inputs, few raw scores.
    row = (2, -2) * 10 + tuple(range(51, 152))
    packed = _plain((row, row[::-1], row, row[1:] + row[:1], row))
    for k in (0, 3):
        _check(lambda x: x // 24, lambda x: 3 * x - 7, k, packed)
        _check(lambda x: x // 7, lambda x: -x, k, packed)

    # Persistent endpoints hide unrelated interiors. Return to a known
    # batch after changing an unrelated field and then the active field.
    rows = tuple((1,) + tuple(range(i * 60, i * 60 + 50)) + (0,) for i in range(9))
    frames = tuple(((("shift", i),), row) for i, row in enumerate(rows))
    frames += (((("extra", 2),), rows[-1]), ((("shift", -3),), rows[-1]))
    start = (("shift", 0), ("extra", 0))
    _check(lambda x, read: x + read("shift"), abs, 0, (start, frames))
    _check(_identity, abs, 4, _plain(rows))


def _watch(x, read):
    if x % 7 == 0:
        return -x
    slot = ("a", "b", "c")[(read("mode") + x) % 3]
    if read(slot) & 1:
        return x + read(slot) * read("shift")
    return x - read(slot)


def _random(seed):
    rng = Random(seed)
    pool = tuple(range(-24, 25)) + (1 << 180, -(1 << 220))
    initial = (("a", -7), ("b", 5), ("c", 0), ("mode", 1), ("shift", 12))
    for state, score in ((initial, _watch), ((), lambda x: (x // 5) * 2)):
        for k in (0, 1, 3, 12):
            row = tuple(rng.choice(pool) for _ in range(140))
            frames = []
            for j in range(32):
                if j % 8 in (2, 6):
                    row = tuple(rng.choice(pool) for _ in range(rng.randint(k, 190)))
                elif j % 8 == 4:
                    row = row[::-1]
                elif j % 8 == 5 and row:
                    pos = rng.randrange(len(row))
                    row = row[:pos] + (rng.choice(pool),) + row[pos + 1:]
                changed = rng.sample(state, rng.randint(0, len(state)))
                edits = tuple((name, rng.choice(pool)) for name, _ in changed)
                frames.append((edits, row))
            _check(score, lambda x: x // 6, k, (state, tuple(frames)))


if __name__ == "__main__":
    _hand()
    _ranking()
    _reuse()
    _random(1)
    _random(2)
