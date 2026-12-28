"""Independent direct evaluation, order, capacity and credit checks."""

from random import Random

import kernel


HUGE = 1 << 191


def plain(x):
    return x // 3 if x % 5 else -x


def watched(x, read):
    if x % 7 == 0:
        return -x
    gate = read("switch")
    base = read("left" if (x + gate) % 2 else "right")
    if base > x:
        return base - read("switch") + read("extra")
    return x + base + read("bias")


def project(value):
    return value // 4 if value % 3 else -3


def bounds(stream, cap):
    for bank in (stream.source, stream.posts):
        assert len(bank.data) <= cap
        assert bank.hot <= bank.warm <= bank.data.keys()
    assert stream.reads.keys() <= stream.source.data.keys()
    forward = {(x, name) for x, names in stream.reads.items() for name in names}
    reverse = {(x, name) for name, users in stream.users.items() for x in users}
    assert forward == reverse
    if stream.last is not None:
        items, keys, answer, _ = stream.last
        assert 0 < cap and len(answer) <= len(items) <= cap
        assert set(items) == keys.keys() <= stream.source.data.keys()
    if cap == 0:
        assert not stream.users and stream.last is None


def verify(score, post, initial, k, cap, frames):
    state = None if initial is None else initial.copy()
    stream = kernel.make(score, post, initial, k, cap)
    assert initial == state
    saved = []
    size = 0
    for i, (items, changes) in enumerate(frames):
        saved_items = tuple(list(items))
        saved_changes = tuple(changes.items())
        if state is None:
            values = tuple(post(score(x)) for x in items)
        else:
            state.update(changes)
            values = tuple(post(score(x, state.__getitem__)) for x in items)
        expected = values
        if k is not None:
            order = sorted(range(len(items)), key=lambda p: (-values[p], p))
            expected = tuple(order[:k])
        got = stream.apply(items, changes)
        assert type(got) is tuple and all(type(v) is int for v in got)
        assert got == expected, (i, k, cap, got, expected)
        assert items == saved_items and saved_changes == tuple(changes.items())
        assert stream.fields == state
        bounds(stream, cap)
        saved.append((got, expected))
        size += len(items)
    assert all(got == expected for got, expected in saved)
    return size


def hand():
    def choose(x, read):
        if x == 5:
            return 8
        if x == 0:
            return read("leader")
        return read("right" if read("switch") else "left") + x

    state = dict(switch=0, left=4, right=4, leader=9)
    stream = kernel.make(choose, lambda v: v // 2, state, 3, 5)
    state["leader"] = -100
    items = (2, 0, 1, 2, 5)
    first = stream.apply(items, {})
    assert first == (1, 4, 0)
    assert stream.apply(items, {"switch": 1}) == first
    assert stream.reads[2] == {"switch", "right"}
    assert stream.apply(items, {"left": 100}) == first
    assert stream.apply(items, {"right": 6}) == (0, 1, 3)
    assert stream.apply(items, {"right": 6, "left": 3, "switch": 0}) == first
    assert first == (1, 4, 0)
    bounds(stream, 5)

    # A tie after the old cutoff is harmless. An earlier tie can enter.
    ranks = kernel.make(lambda x, read: read(str(x)), int,
                        {"0": 0, "1": 8, "2": 9, "3": 6, "4": 2}, 2, 6)
    queue = (0, 1, 2, 3, 4, 2)
    assert ranks.apply(queue, {}) == (2, 5)
    assert ranks.apply(queue, {"1": 9}) == (1, 2)
    assert ranks.apply(queue, {"4": 9}) == (1, 2)
    assert ranks.apply(queue, {"0": 9}) == (0, 1)
    bounds(ranks, 6)
    empty = [((), {}), ((1, 1, -2), {}), ((), {}), ((-3, 2), {})]
    return 49 + verify(lambda x, read: x, project, {}, None, 1, empty)


def credits():
    hot = tuple(range(4))
    cold = tuple(range(10, 22))
    other = tuple(range(22, 34))

    def compare(batches):
        # Count would-be source misses. The reference LRU admits each
        # distinct request immediately, in order of first appearance.
        stream = kernel.make(plain, project, None, None, 4)
        recent = []
        misses = lru = 0
        for items in batches:
            for x in dict.fromkeys(items):
                misses += x not in stream.source.data
                if x in recent:
                    recent.remove(x)
                else:
                    lru += 1
                    if len(recent) == 4:
                        recent.pop(0)
                recent.append(x)
            assert stream.apply(items, {}) == tuple(project(plain(x)) for x in items)
            bounds(stream, 4)
        return misses, lru

    assert compare((hot, hot, hot, cold, other, hot)) == (28, 32)
    assert compare((hot, hot, hot) + (cold[:4],) * 4) == (16, 8)
    # A hot tail must survive even when cold arrivals come first.
    assert compare((hot, cold + hot)) == (16, 20)
    shared = kernel.make(lambda x: x % 10, project, None, None, 4)
    for start in (0, 10, 20, 34, 44):
        batch = tuple(range(start, start + 4))
        assert shared.apply(batch, {}) == tuple(project(x % 10) for x in batch)
        assert set(shared.posts.data) == set(hot)
        bounds(shared, 4)
    # Replacing one hot key in a full frame should keep a complete replay.
    fit = kernel.make(int, int, None, 2, 4)
    for batch in (hot, hot, hot, (9, 1, 2, 3)):
        assert fit.apply(batch, {}) == tuple(sorted(range(4), key=batch.__getitem__,
                                                   reverse=True)[:2])
        assert fit.last[0] == batch and set(fit.source.data) == set(batch)
        bounds(fit, 4)
    # One inactive slot has a single credit, an older one has two.
    tiers = kernel.make(int, int, None, None, 6)
    all_six = tuple(range(6))
    for batch in (all_six, all_six, (0, 2, 3, 4, 5), (2, 3, 4, 5, 6)):
        assert tiers.apply(batch, {}) == batch
        bounds(tiers, 6)
    assert set(tiers.source.data) == {0, 2, 3, 4, 5, 6}
    return 40 + 28 + 20 + 20 + 16 + 22


def random_frames(rng, initial, k):
    keys = (-HUGE, -HUGE + 1, -12, -2, -1, 0, 1, 2, 3, 8, 9, 21, HUGE, HUGE + 1)
    minimum = k or 0
    items = ()
    for i in range(22):
        if i % 5 == 0:
            n = minimum if i == 0 else rng.randrange(minimum, 26)
            items = tuple(rng.choice(keys) for _ in range(n))
        elif i % 5 == 1:
            items = items[::-1]
        elif i % 5 == 2:
            pos = rng.randrange(len(items) + 1)
            items = items[:pos] + (rng.choice(keys),) + items[pos:]
        elif i % 5 == 4 and len(items) > minimum:
            items = items[1:]
        changes = {}
        if initial is not None:
            if i % 6 == 0:
                changes = {field: rng.choice(keys) for field in initial}
            elif i % 6 in (1, 2):
                changes = {"switch": 1}
            elif i % 6 != 3:
                changes = {rng.choice(tuple(initial)): rng.choice(keys)}
        yield items, changes


def stable_frames(rng, watch):
    items = tuple(rng.randrange(-14, 16) for _ in range(157))
    for i in range(20):
        at = rng.randrange(len(items))
        if i % 7 == 1:
            items = items[:at] + (1, 1, -2) + items[at:]
        elif i % 7 == 2:
            items = items[:at] + items[at + 2:]
        elif i % 7 == 3:
            items = items[:at] + items[at:at + 5][::-1] + items[at + 5:]
        elif i % 7 == 4:
            items = items[-12:] + items[:-12]
        elif i % 7 == 5:
            items = (HUGE,) + items[1:-1] + (-HUGE,)
        changes = {"left": i - 4} if watch and i % 4 == 1 else {}
        yield items, changes


def cutoff():
    # Position 10 was a tied loser. Lowering a leader far to the right
    # makes that loser essential even though a candidate ties the old cut.
    old = [0] * 160
    old[1], old[5], old[10], old[130] = 9, 8, 8, 10
    old = tuple(old)
    lowered = old[:130] + (8,) + old[131:]
    earlier = (8,) + old
    previous = old, dict.fromkeys(old), (130, 1, 5), 8
    data = {x: x for x in old}
    assert kernel._splice(previous, lowered, data, 3) is None
    assert kernel._splice(previous, earlier, data, 3) == (131, 2, 0)
    frames = [(items, {}) for items in (old, lowered, old, earlier, old[::-1])]
    size = verify(int, int, None, 3, 200, frames)

    # Changes below the boundary can coexist with edits. A winning tie
    # caused by a changed key outside the edit must defeat the shortcut.
    def movable(x, read):
        return read("moving") if x == 0 else x

    frames = [(old, {}), (earlier, {"moving": 7}),
              (old, {"moving": 8}), (lowered, {"moving": 11})]
    return size + verify(movable, int, {"moving": 0}, 3, 200, frames)


def main():
    size = hand() + credits() + cutoff()
    state = dict(switch=0, left=7, right=-10, extra=HUGE, bias=3)
    for seed in (1, 2):
        rng = Random(seed)
        for score, initial in ((plain, None), (watched, state)):
            for k in (None, 1, 5):
                for cap in (0, 1, 6, 32, HUGE):
                    size += verify(score, project, initial, k, cap,
                                   random_frames(rng, initial, k))
            for k in (1, 11):
                size += verify(score, project, initial, k, 256,
                               stable_frames(rng, initial is not None))
    assert size < 80000


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable assertions.")
    main()
