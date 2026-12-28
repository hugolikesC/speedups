"""Small differential and invariant checks for the stream kernel."""

from random import Random

import kernel


def _direct(items, state, k, score, post):
    if state is None:
        values = tuple(post(score(x)) for x in items)
    else:
        values = tuple(post(score(x, state.__getitem__)) for x in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def _bounds(stream, state, capacity):
    for bank in (stream._keys, stream._raw):
        assert len(bank.ring) == len(bank.credit) == len(bank.data) <= capacity
        assert set(bank.ring) == bank.credit.keys() == bank.data.keys()
        assert all(0 <= c <= 3 for c in bank.credit.values())
    assert stream._state == state
    assert stream._stale <= stream._keys.data.keys()
    if state is None:
        assert not stream._deps and not stream._users and not stream._stale
    else:
        assert stream._deps.keys() == stream._keys.data.keys()
        reverse = {}
        for x, names in stream._deps.items():
            assert names <= state.keys()
            for name in names:
                reverse.setdefault(name, set()).add(x)
        assert reverse == stream._users
    if stream._items is None:
        assert stream._reply is None and stream._active is None and stream._prefix is None
    else:
        assert 0 < len(stream._items) <= capacity
        assert len(stream._reply) <= capacity
        assert set(stream._items) == stream._active <= stream._keys.data.keys()
        if stream._prefix is not None:
            assert stream._prefix == set(stream._items[:stream._reply[-1] + 1])


def _run(score, post, initial, k, capacity, frames, manual=None):
    supplied = None if initial is None else initial.copy()
    stream = kernel.make(score, post, supplied, k, capacity)
    assert supplied == initial
    state = None if initial is None else initial.copy()
    if supplied is not None:
        supplied.clear()  # A caller can reuse its original dictionary.
    saved = []
    for index, (items, changes) in enumerate(frames):
        old_items = tuple(list(items))
        old_changes = changes.copy()
        if state is not None:
            state.update(changes)
        expected = _direct(items, state, k, score, post)
        if manual is not None:
            assert expected == manual[index]
        reply = stream.apply(items, changes)
        assert type(reply) is tuple and all(type(x) is int for x in reply)
        assert reply == expected
        _bounds(stream, state, capacity)
        saved.append((reply, expected, items, old_items, changes, old_changes))
    for reply, expected, items, old_items, changes, old_changes in saved:
        assert reply == expected and items == old_items and changes == old_changes
    return sum(len(frame[0]) for frame in frames)


def _hand():
    def branch(x, read):
        return x + read("a" if (x + read("flip")) % 2 == 0 else "b")

    def threshold(raw):
        return int(raw >= 10)

    initial = {"a": 6, "b": 6, "flip": 0}
    items = (4, 1, 4, 0, 2, 3)
    frames = [(items, change) for change in (
        {}, {"flip": 1}, {"b": 7}, {"a": 8}, {"b": 4}, {"a": 7, "b": 8}
    )]
    full = [(1, 0, 1, 0, 0, 0)] * 3 + [
        (1, 0, 1, 0, 0, 1), (0, 0, 0, 0, 0, 1), (1, 0, 1, 0, 1, 1)
    ]
    ranks = [(0, 2, 1)] * 3 + [(0, 2, 5), (5, 0, 1), (0, 2, 4)]
    total = 0
    for cap in (0, 1, 5, 6, 9):
        total += _run(branch, threshold, initial, None, cap, frames, full)
        total += _run(branch, threshold, initial, 3, cap, frames, ranks)
    total += _run(branch, threshold, initial, None, 6,
                  [(items, {}), ((), {"flip": 1}), ((), {"a": 8}), (items, {})],
                  [full[0], (), (), full[3]])
    total += _run(abs, threshold, None, 2, 10,
                  [((2, -11, 9, 10, -11, 0, 3, 10), {})], [(1, 3)])
    return total


def _cutoff():
    # Entire raw vectors move. The callback alone knows where badges split.
    def score(x, read):
        return read(str(x)) + read("drift")

    def post(v):
        return int(v >= 1000)

    items = (6, 8, 4, 6, 10, 1, 8, 7, 5, 2, 3, 0)
    state = {str(x): 1010 if x in (4, 6) else 900 + x for x in items}
    state["drift"] = 0
    changes = [{"drift": i} for i in range(8)]
    # A new tie after the cutoff, then edits involving earlier duplicates.
    changes.extend([{"7": 1010}, {"4": 0}, {"8": 1100}, {"6": 0}, {"8": 0}])
    manual = [(0, 2)] * 9 + [(0, 3), (0, 1), (1, 6), (7, 0)]
    frames = [(items, edit) for edit in changes]
    return sum(_run(score, post, state, 2, cap, frames, manual)
               for cap in (1, len(items), 2**140))


def _clocks():
    # Three unrelated scans must not evict the hot pair. A fourth must
    # make progress even when the formerly hot pair never returns.
    stream = kernel.make(abs, abs, None, None, 4)
    batches = [(3, 4, 10, 11), (4, 3, 11, 10), (3, 4, 3, 4)]
    batches.extend(tuple(range(start, start + 32)) for start in (100, 200, 300, 400))
    for i, batch in enumerate(batches):
        assert stream.apply(batch, {}) == batch
        _bounds(stream, None, 4)
        if i == 5:
            assert {3, 4} <= stream._keys.data.keys()
    assert not {3, 4}.intersection(stream._keys.data)

    # Distinct sources can protect an intermediate value even if the
    # corresponding source entries have rotated out.
    folded = kernel.make(lambda x: x // 10, abs, None, None, 2)
    tests = [(30, 31, 40, 41), (32, 42), (100, 200, 300)]
    for items in tests:
        assert folded.apply(items, {}) == tuple(x // 10 for x in items)
        _bounds(folded, None, 2)
    assert set(folded._raw.data) == {3, 4}
    assert 30 not in folded._keys.data
    return sum(map(len, batches + tests))


def _watched(x, read):
    if x % 9 == 0:
        return -x
    name = "v" + str(x % 4)
    local = read(name)
    if local < -6:
        return local - x
    if (local + read("route")) % 2:
        offset = read("odd") + read(name)
    else:
        offset = read("even") - read(name)
    return read("bias") + offset + 2 * x


def _frames(rng, initial, k):
    large = 2**201 + 13
    pool = (-large, -large + 1, large, large + 5, -13, -5, -2, -1, 0, 1, 2, 7, 8)
    state = initial.copy() if initial else {}
    frames = []
    for i in range(24):
        edits = {}
        if state:
            if i % 8 == 0:
                edits = dict.fromkeys(state, rng.randint(-5, 6))
            elif i % 8 == 1:
                edits["route"] = state["route"] + 1
            elif i % 8 == 2:
                edits["v1"] = state["v1"]
            elif i % 8 == 3:
                edits["bias"] = rng.choice((-large, 0, large))
            elif i % 8 == 4:
                edits = {"odd": rng.randint(-4, 4), "even": rng.randint(-4, 4)}
            elif i % 8 == 5:
                edits["v2"] = rng.choice(pool)
            elif i % 8 == 6:
                edits["route"] = rng.randint(-5, 5)
            state.update(edits)
        if k is None and i in (6, 15):
            items = ()
        elif i % 8 in (1, 2, 3, 4) and frames[-1][0]:
            items = tuple(list(frames[-1][0]))
        elif i % 8 == 5:
            items = tuple(reversed(frames[-1][0]))
        elif i % 8 == 7:
            items = tuple(range(i * 40, i * 40 + 20))
        else:
            n = rng.randint(k or 1, 22)
            items = tuple(rng.choice(pool) for _ in range(n))
        frames.append((items, edits))
    return frames


def main():
    total = _hand() + _cutoff() + _clocks()
    rng = Random(1)
    state = {"bias": 0, "route": 1, "odd": -7, "even": 5,
             "v0": 2, "v1": -2, "v2": 9, "v3": 0}
    modes = ((None, lambda x: x * 13 - 5), ({}, lambda x, read: -x),
             (state, _watched))
    for initial, score in modes:
        for post in (lambda raw: int(raw >= 11), lambda raw: -(raw // 3)):
            for k in (None, 1, 4, 9):
                frames = _frames(rng, initial, k)
                for capacity in (0, 1, 5, 16, 64):
                    total += _run(score, post, initial, k, capacity, frames)
    assert total < 80000


if __name__ == "__main__":
    main()
