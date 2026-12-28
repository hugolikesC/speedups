"""Small online differential tests with direct evaluation on each frame."""

from random import Random

import kernel


def _reference(items, fields, score, post, k):
    if fields is None:
        values = tuple(post(score(x)) for x in items)
    else:
        values = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def _state(stream, capacity):
    # Internal bounds and consistency of both directions of the sparse index.
    memo = stream.memo
    assert len(memo) <= capacity and len(memo.posts) <= capacity
    assert len(memo.paths) <= capacity and not memo.touched and not memo.budget
    if memo.fields is not None:
        assert memo.keys() <= memo.paths.keys()
    if stream.items is not None:
        assert len(stream.items) <= capacity
        assert set(stream.items).issubset(memo)
    for key, path in memo.paths.items():
        assert len(path) == len(set(path))
        assert all(key in memo.listeners[name] for name in path)
    for name, group in memo.listeners.items():
        assert all(name in memo.paths[key] for key in group)


def _run(score, post, initial, k, capacity, frames, hand=None):
    given = None if initial is None else initial.copy()
    stream = kernel.make(score, post, given, k, capacity)
    assert given == initial
    if given is not None:
        given.clear()
    fields = None if initial is None else initial.copy()
    held = []
    for i, (items, edits) in enumerate(frames):
        before = tuple(list(items)), tuple(edits.items())
        if fields is not None:
            fields.update(edits)
        expected = _reference(items, fields, score, post, k)
        if hand is not None:
            assert expected == hand[i]
        result = stream.apply(items, edits)
        assert type(result) is tuple and all(type(v) is int for v in result)
        assert result == expected, (k, capacity, i, result, expected)
        _state(stream, capacity)
        held.append((items, edits, before, result, expected))
    for items, edits, before, result, expected in held:
        assert (items, tuple(edits.items())) == before
        assert result == expected
    return len(held), sum(len(row[0]) for row in held)


def _hand_score(x, read):
    if x == 0:
        return 6
    if x == 1:
        return read("a") if read("toggle") else read("b")
    return read("z")


def _hand():
    fields = dict(toggle=0, a=5, b=-6, z=100)
    items = (1, 0, 1, 2, 0)
    edits = ({}, {"a": 7}, {"toggle": 1}, {"b": 4, "z": 7},
             {"toggle": 0}, {"b": 9}, {"toggle": 1, "a": -1})
    frames = [(items, e) for e in edits]
    a = (-2, 1, -2, 25, 1)
    b = (1, 1, 1, 25, 1)
    c = (1, 1, 1, 1, 1)
    d = (2, 1, 2, 1, 1)
    e = (-1, 1, -1, 1, 1)
    full = (a, a, b, c, c, d, e)
    rank = ((3, 1, 4), (3, 1, 4), (3, 0, 1), (0, 1, 2),
            (0, 1, 2), (0, 2, 1), (1, 3, 4))
    for cap in (0, 1, 5):
        for k, hand in ((None, full), (3, rank)):
            yield _run(_hand_score, lambda v: v // 4, fields, k, cap, frames, hand)


def _watch(x, read):
    if x % 7 == 0:
        return -x
    mode = read("gate" + str(x % 4)) % 4
    if mode == 0:
        return x
    name = "v" + str((mode + x) % 9)
    total = read(name) + read(name) - x
    if total & 1:
        total += read("v" + str((x + total) % 9))
    return total


def _plain(x):
    return (x - 2) * (x + 2) if x % 3 else -x


def _project(x):
    return x // 9 if x % 5 else -(x % 19)


def _random_frames(rng, initial, k):
    big = 2 ** 211 + 3
    choices = tuple(range(-26, 27)) + (-big, big, 0, 0)
    fields = initial.copy() if initial else {}
    previous = ()
    frames = []
    for i in range(16):
        edits = {}
        if fields:
            names = tuple(fields)
            if i % 5 == 0:
                edits = {name: rng.choice(choices) for name in names}
            elif i % 5 == 1:
                name = rng.choice(names)
                edits[name] = fields[name]
            elif i % 5 != 4:
                for name in rng.sample(names, rng.randrange(1, 4)):
                    edits[name] = rng.choice(choices)
            fields.update(edits)

        if k is None and i in (2, 11):
            items = ()
        elif k is None and i == 3:
            items = (-big,)
        elif i % 4 == 1:
            items = tuple(list(previous))
        elif i % 4 == 2:
            items = previous[::-1]
        else:
            count = rng.randint(k or 1, 64)
            items = (big, -big, big)[:count] + tuple(rng.choice(choices) for _ in range(count - 3))
        frames.append((items, edits))
        previous = items
    return frames


def _random():
    for seed in (1, 2):
        rng = Random(seed)
        fields = {"gate" + str(i): i for i in range(4)}
        fields.update({"v" + str(i): i - 5 for i in range(9)})
        for initial, score in ((None, _plain), ({}, lambda x, read: _plain(x)), (fields, _watch)):
            for k in (None, 1, 4, 15):
                frames = _random_frames(rng, initial, k)
                for cap in (0, 1, 12, 96):
                    yield _run(score, _project, initial, k, cap, frames)


def _local(x, read):
    return read(str(x))


def _sparse():
    # Ties straddle the reserve. Demotions exhaust it, and another row
    # switches the request set while some older keys stay dirty.
    fields = {str(i): 50 - i // 3 for i in range(160)}
    row = tuple(range(96)) + (7, 3, 16, 8, 15, 1, 1, 79)
    other = tuple(range(96, 160))
    frames = [(other, {}), (row, {}), (row, {"96": -20, "159": 100}),
              (row, {"96": 12}), (row, {"2": 2 ** 280, "70": -10}),
              (row, {"70": 50}), (row, {"1": -7}), (row, {"3": 45})]
    frames.extend((row, {str(i): -i - 10}) for i in range(21))
    frames.extend(((row, {"1": 92, "7": 92, "100": 93}),
                   (row, fields.copy()), (row, {"1": -50}), (other, {}),
                   (row[::-1], {}), (row, {}), (row, {"93": 51})))
    for k in (None, 1, 7, 17):
        yield _run(_local, int, fields, k, 171, frames)


def _reorders():
    # Both hot repairs and batched misses, including masked entries that
    # remain resident as arrivals push the table past capacity.
    rng = Random(2)
    fields = {str(i): i % 6 for i in range(64)}
    keys = list(range(40)) + [1, 7, 15, 18, 18, 18]
    frames = []
    for step in range(42):
        if step % 7 == 0:
            rng.shuffle(keys)
        if step in (7, 21):
            keys[:13] = range(40, 53)
        elif step in (14, 28):
            keys[:13] = range(13)
        size = (1, 2, 3, 9, 1, 1, 2)[step % 7]
        changes = {str(i): rng.randrange(-2, 6) for i in rng.sample(range(64), size)}
        frames.append((tuple(keys), changes))
    for cap in (29, 46):
        for k in (None, 3):
            yield _run(_local, lambda x: x // 2, fields, k, cap, frames)


def main():
    results = [*_hand(), *_random(), *_sparse(), *_reorders()]
    frames = sum(f for f, n in results)
    occurrences = sum(n for f, n in results)
    assert occurrences < 80000
    print("PASS", len(results), "streams,", frames, "frames,", occurrences, "items")


if __name__ == "__main__":
    main()
