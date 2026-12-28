"""Direct differential checks for map, watched map and both ranking modes."""

from random import Random

from kernel import make


_HUGE = 1 << 250
_NAMES = ("a", "b", "c", "d", "e", "f")


def _plain(x):
    return x if abs(x) > 100 else (x * x - x) % 13 - 7


def _watched(x, read):
    if x % 7 == 0:
        return x
    first = _NAMES[x % 6]
    mode = read(first)
    if mode % 3 == 0:
        return x + mode + read(first)
    if read("gate") % 2:
        return read(_NAMES[(x + mode) % 6]) - x
    return read("bias") + x * mode


def _post(x):
    return -(x // 4) if x & 1 else x // 2


def _reference(score, post, fields, items, k):
    if fields is None:
        values = tuple(post(score(x)) for x in items)
    else:
        values = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def _exact(got, want):
    assert type(got) is tuple and got == want, (got, want)
    assert all(type(x) is int for x in got)


def _limits(stream, capacity):
    for policy in (stream.sources, stream.raws):
        assert sum(map(len, policy.buckets)) == len(policy.credit)
        assert policy.recent <= policy.credit.keys()
        for bucket in policy.buckets:
            assert all(policy.credit[x] is bucket for x in bucket)
    existing = stream.sources.credit.keys()
    assert len(existing) <= capacity and stream.sources.recent <= existing
    assert stream.values.keys() <= existing
    assert stream.uses.keys() <= stream.values.keys()
    assert stream.transformed.keys() == stream.raws.credit.keys()
    assert len(stream.transformed) <= capacity
    for key, fields in stream.uses.items():
        for name in fields:
            assert key in stream.users[name]
    for name, users in stream.users.items():
        assert users and users <= stream.uses.keys()
        for key in users:
            assert name in stream.uses[key]


def _replay(score, post, initial, k, capacity, frames):
    fields = None if initial is None else initial.copy()
    supplied = None if initial is None else initial.copy()
    stream = make(score, post, supplied, k, capacity)
    assert supplied == initial
    if supplied is not None:
        supplied.clear()  # The caller no longer owns the stream's field state.
    held = []
    total = 0
    for items, changes in frames:
        before = changes.copy()
        original = tuple(list(items))
        if fields is not None:
            fields.update(changes)
        expected = _reference(score, post, fields, items, k)
        result = stream.apply(items, changes)
        _exact(result, expected)
        assert original == items and changes == before
        _limits(stream, capacity)
        held.append((result, expected))
        total += len(items)
    for pair in held:
        _exact(*pair)
    return total


def _hand():
    def flag(x, read):
        if not x:
            return 2
        name = "right" if x % 2 and not read("flip") else "left"
        return x + read(name)

    items = (3, 2, 3, 0, 4, 1)
    original = dict(left=6, right=0, flip=0)
    changed = dict(flip=1, left=-2)
    for k, first, second in ((None, (1, 4, 1, 1, 5, 0), (0, 0, 0, 1, 1, -1)),
                             (4, (4, 1, 0, 2), (3, 4, 0, 1))):
        processor = make(flag, lambda n: n // 2, original, k, 6)
        saved = processor.apply(items, {})
        _exact(saved, first)
        _exact(processor.apply(items, changed), second)
        _exact(processor.apply(items, {"right": 1000}), second)
        _exact(saved, first)
    return 36


def _frames(seed, k, initial):
    rng = Random(seed)
    fields = None if initial is None else initial.copy()
    for frame in range(16):
        changes = {}
        if fields is not None:
            if frame in (4, 12):
                changes = {name: rng.randrange(-4, 5) for name in fields}
            elif frame % 4 == 1:
                changes = {"gate": fields["gate"]}
            elif frame % 4 == 2:
                changes = {"gate": 1 - fields["gate"], "bias": -_HUGE - frame}
            elif frame % 4 == 3:
                changes = {_NAMES[frame % 6]: frame - 8}
            fields.update(changes)
        if k is None and frame in (2, 12):
            items = ()
        elif frame in (1, 5, 9):
            items = items[::-1]
        elif frame == 6:
            items = (1,) * 27
        else:
            data = [rng.randrange(-6, 7) for _ in range(rng.randrange(24, 42))]
            data.extend((_HUGE, -_HUGE, 1))
            if frame in (7, 14):
                data[:20] = range(100 * frame, 100 * frame + 20)
            rng.shuffle(data)
            items = tuple(data)
        yield items, changes


def _sparse():
    identity = lambda x: x
    patterns = []
    for replacements in ((), ((23, 10),), ((1, -9), (7, -7)),
                         ((0, -2), (1, _HUGE), (2, _HUGE), (61, -_HUGE)),
                         ((9, 10), (10, -_HUGE), (60, 4), (63, 10))):
        values = [0] * 64
        for i, v in replacements:
            values[i] = v
        patterns.append((tuple(values), {}))
    total = 0
    for k in (1, 2, 3, 4, 32, 60, 61, 62, 63, 64):
        total += _replay(identity, identity, None, k, 5, patterns)

    # Change the positions of rare exceptions across a cached, large tie.
    frames = []
    for i in range(3):
        values = [-_HUGE] * 513
        for j in range(i, 513, 19):
            values[j] = _HUGE if j % 2 else -_HUGE - 1
        frames.append((tuple(values), {}))
    total += _replay(identity, identity, None, 500, 3, frames)
    return total


def _pressure():
    processor = make(lambda x: x % 10000, lambda x: -x, None, None, 4)
    frames = [(1, 2), (1, 2, 10001, 10002)]
    frames.extend(tuple(range(i * 256, (i + 1) * 256)) for i in range(1, 5))
    held = []
    for j, items in enumerate(frames):
        actual = processor.apply(items, {})
        expected = tuple(-(x % 10000) for x in items)
        _exact(actual, expected)
        held.append((actual, expected))
        _limits(processor, 4)
        for cache in (processor.values, processor.transformed):
            if 1 <= j <= 4:
                assert 1 in cache and 2 in cache
            elif j == 5:
                assert 1 not in cache and 2 not in cache
    for pair in held:
        _exact(*pair)
    return sum(map(len, frames))


def _admission():
    # Hits in a read-only frame earn protection on the next sweep.
    processor = make(abs, abs, None, None, 3)
    total = 0
    for frame, keep in (((1, 2, 3), {1, 2, 3}),
                        ((1, 1), {1, 2, 3}),
                        ((4, 4, 4, 5, 5, 6, 7), {1, 4, 5}),
                        ((8, 9, 10), {1, 4, 8}),
                        ((11, 12, 13) * 3, {11, 12, 13})):
        _exact(processor.apply(frame, {}), frame)
        assert processor.values.keys() == keep
        _limits(processor, 3)
        total += len(frame)
    # Old cold entries must not hide indefinitely behind newer arrivals.
    processor = make(abs, abs, None, None, 3)
    for frame in ((1, 2, 3), (4,), (5,), (6,)):
        _exact(processor.apply(frame, {}), frame)
        _limits(processor, 3)
        total += len(frame)
    assert processor.values.keys() == {4, 5, 6}
    return total


def main():
    total = _hand() + _sparse() + _pressure() + _admission()
    initial = dict(a=-2, b=1, c=3, d=2, e=-1, f=0, bias=_HUGE, gate=0)
    for seed in (1, 2):
        for score, fields in ((_plain, None), (_watched, initial)):
            for capacity in (0, 1, 6, 32, 128):
                for k in (None, 1, 7, 27):
                    total += _replay(score, _post, fields, k, capacity,
                                     _frames(seed, k, fields))
    total += _replay(lambda x, read: x, _post, {}, None, 1,
                     (((), {}), ((5, -4, 5), {}), ((-4, -4), {})))
    assert total < 80000
    return total


if __name__ == "__main__":
    main()
