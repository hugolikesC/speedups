"""Deterministic differential checks for the online processor."""

from random import Random

import kernel


def plain(x):
    return 7 * x - x % 13


def watched(x, read):
    if x % 7 == 0:
        return x
    route = read("switch")
    value = read("left" if (route + x) % 2 else "right")
    if value > read("limit"):
        value -= read("offset")
    return value + x - read("switch")


def rounded(x):
    return (x // 5) % 9 - 4


def huge(x):
    return x * (1 << 143) - (1 << 212)


def state():
    return {"switch": 0, "left": 10, "right": -4, "offset": 13,
            "limit": 5, "unused": 2}


def require(got, expected):
    assert type(got) is tuple and all(type(x) is int for x in got)
    assert got == expected, (got, expected)


def exercise(score, post, initial, k, capacity, frames, retained):
    current = None if initial is None else initial.copy()
    engine = kernel.make(score, post, initial, k, capacity)
    assert initial == current
    # The caller can reuse its dict after construction.
    if initial is not None:
        for name in initial:
            initial[name] += 49
        caller = tuple(initial.items())

    count = 0
    for items, changes in frames:
        frozen_items = tuple(x for x in items)
        frozen_changes = tuple(changes.items())
        if current is None:
            values = [post(score(x)) for x in items]
        else:
            current.update(changes)
            values = [post(score(x, current.__getitem__)) for x in items]
        if k is None:
            expected = tuple(values)
        else:
            assert 1 <= k <= len(items)
            expected = tuple(sorted(range(len(values)), key=lambda i: (-values[i], i))[:k])
        result = engine.apply(items, changes)
        require(result, expected)
        assert items == frozen_items and tuple(changes.items()) == frozen_changes
        if initial is not None:
            assert tuple(initial.items()) == caller
        retained.append((result, expected, items, frozen_items, changes, frozen_changes))
        count += len(items)

        # Check aggregate retention, including keys shared by the two forms.
        if capacity:
            keys = set(engine.table)
            if engine.items is not None:
                assert len(engine.items) <= capacity
                assert len(engine.values) == len(engine.items)
                assert len(engine.answer) <= capacity
                keys.update(engine.items)
            else:
                assert engine.values is None and engine.answer is None
            assert len(keys) <= capacity
            if current is not None:
                assert engine.seen.fields == current
                assert all(current[field] == v for field, v in engine.seen.items())
    return count


def hand():
    def choose(x, read):
        return 0 if not x else x + read("b" if read("switch") else "a")

    fields = {"a": 8, "b": 14, "switch": 0}
    full = kernel.make(choose, lambda x: x // 2, fields, None, 6)
    rank = kernel.make(choose, lambda x: x // 2, fields, 2, 6)
    first = full.apply((2, 0, 2, 1), {})
    require(first, (5, 0, 5, 4))
    require(rank.apply((2, 0, 2, 1), {}), (0, 2))
    require(full.apply((2, 0, 2, 1), {"b": 20}), first)
    require(full.apply((1, 2, 0, 2), {"a": 8}), (4, 5, 0, 5))
    require(full.apply((1, 2, 0, 2), {"switch": 1}), (10, 11, 0, 11))
    require(full.apply((), {"b": 24}), ())
    require(full.apply((2, 1, 2), {}), (13, 12, 13))
    require(rank.apply((1, 2, 0, 2), {"a": -8}), (2, 1))
    require(first, (5, 0, 5, 4))
    assert fields == {"a": 8, "b": 14, "switch": 0}
    return 27


def generated(rng, k, watch):
    floor = k or 0
    pool = (-2**255, 2**255, -(2**160 + 1), -7, -2, 0, 4, 9, 19)
    items = ()
    for turn in range(18):
        mode = turn % 9
        if mode == 0:
            items = tuple(rng.randrange(-50, 51) for _ in range(rng.randrange(16, 33)))
        elif mode == 1:
            items = tuple(x for x in items)
        elif mode == 2:
            shuffled = list(items)
            rng.shuffle(shuffled)
            items = tuple(shuffled)
        elif mode == 3:
            items = items[:-1] + (rng.choice(pool),)
        elif mode == 4:
            items = (turn,) * floor
        elif mode == 5:
            items = tuple(rng.choice(pool) for _ in range(rng.randrange(54, 81)))
        elif mode == 6:
            items = items[::-1]
        elif mode == 7:
            items = tuple(rng.choice(pool) for _ in range(rng.randrange(max(1, floor), 20)))
        else:
            items = tuple(rng.randrange(-10**5, 10**5) for _ in range(rng.randrange(50, 70)))

        changes = {}
        if watch:
            if mode == 1:
                changes["unused"] = turn
            elif mode == 3:
                changes["switch"] = 1 if turn < 9 else 0
            elif mode == 4:
                changes["left"] = rng.choice(pool)
            elif mode == 6:
                changes["right"] = rng.randrange(-20, 21)
            elif mode == 7:
                changes = {name: rng.choice(pool) for name in state()}
            elif mode == 8:
                changes = {"switch": 0, "left": 10, "right": -4}
        yield items, changes


def boundaries():
    block = tuple(range(48))
    spill = block[:-1] + (1 << 300,)
    # Only the three sampled keys recur. Every other value must be computed.
    misleading = tuple(block[i] if i in (12, 24, 36) else -500 - i for i in block)
    return ((block, {}), (block[::-1], {}), (spill, {}), (spill, {"unused": 2}),
            (block, {}), (misleading, {}), ((7,) * 85, {}),
            ((7,) * 53, {"left": 100}), ((8,) * 90, {}), ((8,) * 51, {"right": 200}),
            ((8, 7, 7, 8), {"switch": 1}), ((8, 7, 7, 8), {"offset": 19}))


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    retained = []
    count = hand()
    for seed in (1, 2):
        rng = Random(seed)
        for watch in (False, True):
            for k in (None, 1, 3, 11):
                for capacity in (0, 1, 13, 64, 500):
                    count += exercise(watched if watch else plain, rounded if seed == 1 else huge,
                                      state() if watch else None, k, capacity,
                                      generated(rng, k, watch), retained)
    for capacity in (0, 1, 48, 200):
        for k in (None, 2):
            count += exercise(watched, rounded, state(), k, capacity, boundaries(), retained)
    for k in (None, 1, 4):
        same = (2**300, -2**300, -5, 6)
        count += exercise(lambda x, read: x, abs, {}, k, 4,
                          ((same, {}), (same[::-1], {}), (same, {})), retained)
    for capacity in (0, 1, 2):
        count += exercise(watched, huge, state(), None, capacity,
                          (((), {}), ((1,), {}), ((1, 1), {}), ((1,), {"left": 10}),
                           ((1,), {"left": 21}), ((), {"switch": 1}), ((1,), {})), retained)
    # A change of branch can preserve the entire final vector. Even if the
    # ranking is reused, the next edit must be checked against the new branch.
    def choose(x, read):
        return read("b" if read("route") else "a") if x == 0 else x

    keys = (0, 12, 0, 4)
    count += exercise(choose, lambda v: v // 4, {"route": 0, "a": 8, "b": 10}, 2, 4,
                      ((keys, {}), (keys, {"route": 1}), (keys, {"b": 16}),
                       (keys, {"route": 0, "a": -4, "b": 16})), retained)
    for result, expected, items, keys, changes, old in retained:
        require(result, expected)
        assert items == keys and tuple(changes.items()) == old
    assert count < 80000, count
    return count, len(retained)


if __name__ == "__main__":
    main()
