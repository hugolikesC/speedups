"""Small deterministic differential checks for the online batch processor."""

from random import Random

import kernel


_BIG = 1 << 183


def _plain(x):
    return 3 * x + (x % 7)


def _watched(x, read):
    if x % 11 == 0:
        return x
    field = ("red", "green", "blue")[(read("switch") + x) % 3]
    y = read(field)
    if y & 1:
        y += read("offset") + read(field)
    return 3 * x + y


def _post(raw):
    return raw // 7


def _mostly_tied(raw):
    return raw if abs(raw) >= _BIG else -_BIG // 2


def _check_state(stream, capacity, state):
    cache = stream.table
    assert cache.fields == state and cache.active is None
    assert len(cache) <= capacity and len(cache.posted) <= capacity
    for readers in cache.users.values():
        assert readers.issubset(cache)
    if stream.last is not None:
        keys, answer, summary = stream.last
        assert 0 < len(keys) <= capacity and len(answer) <= capacity
        assert all(x in cache for x in keys)
        if summary is not None:
            common, deviations = summary
            assert deviations == tuple((i, cache[x]) for i, x in enumerate(keys)
                                       if cache[x] != common)


def _exercise(score, post, initial, k, capacity, frames, hand=None):
    state = None if initial is None else initial.copy()
    original = None if initial is None else initial.copy()
    stream = kernel.make(score, post, initial, k, capacity)
    if initial is not None:
        assert stream.table.fields is not initial
    saved = []
    inputs = []
    total = 0
    for step, (items, changes) in enumerate(frames):
        total += len(items)
        inputs.append((items, tuple(list(items)), changes, changes.copy()))
        if state is None:
            projected = tuple(post(score(x)) for x in items)
        else:
            state.update(changes)
            projected = tuple(post(score(x, state.__getitem__)) for x in items)
        if k is None:
            expected = projected
        else:
            expected = tuple(sorted(range(len(items)), key=lambda i: (-projected[i], i))[:k])
        if hand is not None:
            assert expected == hand[step]
        result = stream.apply(items, changes)
        assert type(result) is tuple and all(type(i) is int for i in result)
        assert result == expected, (step, k, capacity, result[:10], expected[:10])
        saved.append((result, expected))
        _check_state(stream, capacity, state)
    assert initial == original
    assert all(old == expected for old, expected in saved)
    assert all(keys == copy and edits == snapshot for keys, copy, edits, snapshot in inputs)
    return total


def _hand():
    def score(x, read):
        return x + read("b" if read("which") else "a") if x else 0

    state = {"which": 0, "a": 6, "b": -2}
    items = (0, 5, 5, -1, 9, 0)
    frames = [(items, changes) for changes in
              ({}, {"b": -4}, {"which": 1, "a": -12}, {"b": 4})]
    mapped = ((0, 5, 5, 2, 7, 0), (0, 5, 5, 2, 7, 0),
              (0, 0, 0, -3, 2, 0), (0, 4, 4, 1, 6, 0))
    ranked = ((4, 1, 2, 3), (4, 1, 2, 3), (4, 0, 1, 2), (4, 1, 2, 3))
    count = _exercise(score, lambda x: x // 2, state, None, 6, frames, mapped)
    count += _exercise(score, lambda x: x // 2, state, 4, 6, frames, ranked)
    return count


def _random_frames(rng, initial, k):
    frames = []
    previous = ()
    values = (-_BIG, _BIG, _BIG + 1, -(1 << 255), 0, -1, -2, 0, 13)
    current = initial.copy() if initial is not None else {}
    for step in range(26):
        edits = {}
        if current:
            field = rng.choice(tuple(current))
            if step % 7 == 1:
                edits[field] = current[field]
            elif step % 7 == 2:
                edits["switch"] = current["switch"] + 1
            elif step % 7 == 3:
                edits = {f: rng.choice(values) for f in current}
            elif step % 7 in (4, 5):
                edits[field] = rng.randint(-50, 50)
            current.update(edits)
        n = rng.randint(k or 0, 81)
        if k is None and step in (0, 3, 14):
            items = ()
        elif k is None and step in (1, 7):
            items = (rng.choice(values),)
        elif previous and step % 6 == 1:
            items = previous
        elif previous and step % 6 == 2:
            items = previous[1:] + (rng.choice(values),)
        elif previous and step % 6 == 3:
            sequence = list(previous)
            rng.shuffle(sequence)
            items = tuple(sequence)
        elif step % 6 == 4:
            period = tuple(rng.choice(values) for _ in range(rng.randint(1, 9)))
            items = (period * (n // len(period) + 1))[:n]
        else:
            items = tuple(rng.choice(values) if rng.randrange(3) else rng.randint(-80, 80)
                          for _ in range(n))
        previous = items
        frames.append((items, edits))
    return frames


def _windows():
    data = list(range(192))
    data[1] = data[161] = _BIG
    data[120] = 2 * _BIG
    data[26] = data[140] = -_BIG
    a = tuple(data)
    b = a[3:] + (192, 193, _BIG)
    c = (-3, -2, -1, 0) + b[:-4]
    d = c[6:] + (3 * _BIG,) * 6
    # A change hidden inside an apparent overlap must invalidate that guess.
    e = a[:83] + (4 * _BIG,) + a[84:]
    return [(row, {}) for row in (a, b, c, d, a, e, a, a, a[1:] + (222,))]


def _tiles():
    tile = (5, 5, 5, -8, _BIG, 2, -_BIG, 5, _BIG)
    data = (tile * 22)[:191]
    false = data[:136] + (4 * _BIG,) + data[137:]
    return [(row, {}) for row in (data, false, (-7,) * 196,
                                    (_BIG, -_BIG) * 96, (tile * 22)[:193])]


def _local_edits():
    def project(x, read):
        if x in (3, 8):
            return read("first" if x == 3 else "second")
        if x == 10:
            return read("bulk")
        return x

    fields = {"first": 0, "second": 0, "bulk": 0}
    keys = (3, 8, 3, 10, 3, 8) + (10,) * 20 + tuple(range(26, 192))
    changes = ({}, {"first": _BIG}, {"first": 2 * _BIG, "second": 2 * _BIG},
               {"first": -_BIG}, {"second": 0, "first": 1}, {"first": 2},
               {"bulk": _BIG}, {"bulk": 1}, {"second": -_BIG})
    frames = [(keys, edits) for edits in changes]
    return sum(_exercise(project, _mostly_tied, fields, k, 192, frames)
               for k in (156, 192))


def main():
    total = _hand() + _local_edits()
    initial = {"red": 0, "green": 1, "blue": -5, "switch": 0, "offset": _BIG}
    rng = Random(92153)
    for score, state in ((_plain, None), (_watched, initial)):
        for k in (None, 1, 7, 29):
            for cap in (0, 1, 9, 96):
                frames = _random_frames(rng, state, k)
                total += _exercise(score, _post, state, k, cap, frames)

    for cap in (0, 1, 200):
        for k in (None, 1, 64, 191):
            total += _exercise(_plain, _post, None, k, cap, _tiles())
    for k in (None, 2, 167, 192):
        total += _exercise(_plain, _mostly_tied, None, k, 192, _windows())

    # Truncate a live window at both ends, then grow it back. Change a watched
    # field while no output is requested, followed by reuse of earlier keys.
    items = tuple(range(100)) + (_BIG,) + tuple(range(101, 175))
    frames = [(row, {}) for row in (items, items[:150], items, items[14:], items)]
    total += _exercise(_watched, _mostly_tied, initial, 148, 200, frames)
    frames.extend([((), {"offset": -_BIG}), (items, {}), (items, {"switch": 2})])
    total += _exercise(_watched, _post, initial, None, 200, frames)
    for k in (None, 148):
        total += _exercise(lambda x, read: x, _mostly_tied, {}, k, 200, frames[:5])
    assert total < 80000
    print("PASS", total, "items across direct, watched, ranked and ordered checks")


if __name__ == "__main__":
    main()
