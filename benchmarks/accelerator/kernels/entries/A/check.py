"""Bounded differential and retention checks. Success is silent."""

from random import Random

import kernel


def _bounds(stream, cap):
    # Count even hint-only keys and references held through dependency edges.
    assert stream._active is None and stream._trace is None
    keys = set(stream)
    keys.update(stream._witness or ())
    if stream._last is not None:
        assert len(stream._last) <= cap and len(stream._reply) <= cap
        keys.update(stream._last)
    for key, links in stream._links.items():
        assert key in stream and all(key in bucket for bucket in links)
    for bucket in stream._users.values():
        keys.update(bucket)
        for key in bucket:
            assert key in stream and any(b is bucket for b in stream._links[key])
    assert len(keys) <= cap and len(stream._project) <= cap


def _run(score, post, initial, k, cap, frames):
    fields = None if initial is None else initial.copy()
    caller = None if initial is None else initial.copy()
    stream = kernel.make(score, post, caller, k, cap)
    assert caller == fields
    if caller is not None:
        caller.clear()  # subsequent work must use the private copy

    saved = []
    count = 0
    for items, changes in frames:
        count += len(items)
        inputs = tuple(list(items)), changes.copy()
        if fields is None:
            values = tuple(post(score(x)) for x in items)
        else:
            fields.update(changes)
            values = tuple(post(score(x, fields.__getitem__)) for x in items)
        expected = values if k is None else tuple(
            sorted(range(len(values)), key=lambda i: (-values[i], i))[:k]
        )
        reply = stream.apply(items, changes)
        assert type(reply) is tuple and all(type(x) is int for x in reply)
        assert reply == expected and (items, changes) == inputs
        saved.append((reply, expected, items, changes, inputs))
        _bounds(stream, cap)
    assert all(got == want and (items, edits) == old
               for got, want, items, edits, old in saved)
    return count


def _hand():
    def choose(x, read):
        return x + read("b" if read("mode") else "a")

    stream = kernel.make(choose, lambda s: s // 2, {"a": 3, "b": 8, "mode": 0}, None, 8)
    first = stream.apply((4, 1, 4, 3), {})
    assert first == (3, 2, 3, 3)
    assert stream.apply((4, 1, 4, 3), {"mode": 1}) == (6, 4, 6, 5)
    assert stream.apply((4, 1, 4, 3), {"a": -20, "b": 8}) == (6, 4, 6, 5)
    assert stream.apply((), {"b": -4}) == ()
    assert stream.apply((-1, 1, -1), {}) == (-3, -2, -3)
    assert first == (3, 2, 3, 3)
    rank = kernel.make(lambda x: x, lambda x: -abs(x - 3), None, 3, 1)
    assert rank.apply((2, 4, 2, 4, 3), {}) == (4, 0, 1)


def _feedback():
    # Both caches contain the same keys. One has also seen 64 real hits.
    cold, warm = (kernel.make(int, abs, None, None, 256) for _ in range(2))
    keys = tuple(range(64))
    for stream in (cold, warm):
        assert stream.apply(keys, {}) == keys
    assert warm.apply(keys[::-1], {}) == keys[::-1]
    mixed = tuple(range(52, 116))  # 12 known, 52 new
    assert cold.apply(mixed, {}) == warm.apply(mixed, {}) == mixed
    assert cold._cold and not warm._cold
    assert warm._gain[0] == 2  # only 12 of the 64 were hits

    # The only distinct key is outside the distributed sample.
    trap = (0,) * 99 + (9, 0)
    assert kernel.make(int, int, None, 1, 0).apply(trap, {}) == (99,)


_INITIAL = {"gate": 0, "left": -7, "right": 9, "bias": 11, "unused": 3}
_BIG = 1 << 143


def _plain(x):
    return 3 * x - x % 7


def _watch(x, read):
    if x % 7 == 0:
        return -x
    gate = read("gate")
    branch = "left" if (gate + x) % 2 else "right"
    v = read(branch)
    if v % 3:
        v += read("bias") + read(branch)
    return x + v - read("gate")


def _project(x):
    return x if abs(x) >= _BIG // 4 else (x // 5) % 9 - 4


def _random_frames(seed, k, watched):
    rng = Random(seed)
    state = _INITIAL.copy()
    previous = ()
    for j, target in enumerate((0, 1, 3, 8, 17, 63, 65, 11, 29, 79, 2, 12, 5, 4, 35, 32, 64)):
        size = max(target, k or 0)
        if j % 5 == 2:
            items = previous[::-1]
        elif j % 5 == 3:
            items = previous
        elif j % 5 == 4:
            items = tuple(rng.randrange(-5000, 5000) for _ in range(size))
        else:
            items = tuple(rng.choice((-_BIG, _BIG, -1, -2, rng.randint(-9, 9)))
                          for _ in range(size))
        changes = {}
        if watched:
            if j % 6 == 1:
                changes = {"gate": state["gate"] + 1}
            elif j % 6 == 2:
                changes = {"right": state["right"], "bias": state["bias"]}
            elif j % 6 == 3:
                changes = {f: rng.randrange(-30, 31) for f in state}
            elif j % 6 == 4:
                changes = {"left": rng.choice((-_BIG, _BIG)), "unused": j}
            elif j % 6 == 5:
                changes = {"bias": j}
            state.update(changes)
        yield items, changes
        previous = items


def _waves(watched):
    for j, items in enumerate((
        tuple(range(1024)), (1, 1, -2, 1, -2, 1, 1, -2),
        tuple(x % 13 - 6 for x in range(2048)), tuple(range(-30, -22)),
        tuple(range(5000, 6025)), (0, 1, 2, 0, 1, 2, 0, 1),
        (_BIG,) * 513, (3,) * 99 + (-_BIG, 1),
    )):
        yield items, ({"gate": j % 3, "right": j} if watched else {})


def _transitions():
    # Direct output with no trace, learned dependencies, an unrelated edit
    # and a switch to a different dependency branch on the same ordered keys.
    keys = tuple(range(129))
    frames = [(keys, {}), (keys, {"unused": 5}), (keys, {"unused": -9}),
              (keys, {"gate": 1}), (keys, {"right": _BIG}),
              (keys[::-1], {"left": -1, "gate": 2}),
              (keys[::-1], {"left": -1, "right": -_BIG})]
    count = 0
    for k in (None, 7, len(keys)):
        count += _run(_watch, _project, _INITIAL, k, _BIG, frames)
    # A uniform run arriving at a full watched bank must unlink its victim.
    count += _run(_watch, _project, _INITIAL, None, 1, [
        ((1, 1), {}), ((2,), {}), ((2,), {"left": -_BIG}),
        ((1, 2, 3, 1), {"gate": 1}), ((), {"bias": 8}), ((1,), {}),
    ])
    # Many distinct inputs collapse at the second stage.
    count += _run(int, lambda s: s % 2, None, 42, 0,
                  [(tuple(2 * x for x in keys), {}), (keys, {})])
    return count


def main():
    _hand()
    _feedback()
    count = 500 + _transitions()  # 500 bounds the hand and policy checks
    for watched in (False, True):
        score, initial = (_watch, _INITIAL) if watched else (_plain, None)
        for k in (None, 1, 3, 11):
            for cap in (0, 1, 7, 64, 256):
                for seed in (1, 2):
                    count += _run(score, _project, initial, k, cap,
                                  _random_frames(seed, k, watched))
        for k in (None, 5):
            count += _run(score, _project, initial, k, 16, _waves(watched))
    for k in (None, 2):
        count += _run(lambda x, read: x, lambda x: x % 3, {}, k, 4,
                      [((5, -3, 5), {}), ((-2, -1, -2, 7), {})])
    assert count < 80000


if __name__ == "__main__":
    main()
