"""Small deterministic differential and retention checks."""

from random import Random

import kernel


def exact(actual, expected):
    assert type(actual) is tuple and all(type(x) is int for x in actual)
    assert actual == expected, (actual, expected)


def storage(engine, capacity):
    if capacity == 0:
        return
    for bank in (engine.values, engine.finish):
        assert len(bank) + len(bank.once) <= capacity
        assert not (set(bank) & set(bank.once))
    if engine.last_items is not None:
        assert len(engine.last_items) <= capacity
        assert all(x in engine.values for x in engine.last_items)
    if engine.last_values is not None:
        assert len(engine.last_values) <= capacity
    if engine.answer is not None:
        assert len(engine.answer) <= capacity
    if engine.watch is not None:
        seen = set()
        for mask, keys in engine.watch.groups.items():
            assert mask and keys and seen.isdisjoint(keys)
            seen.update(keys)
        assert seen <= set(engine.values).union(engine.values.once)


def run(score, post, initial, k, capacity, frames, hand=None):
    fields = None if initial is None else initial.copy()
    supplied = None if initial is None else initial.copy()
    engine = kernel.make(score, post, supplied, k, capacity)
    assert supplied == initial
    if supplied:
        # The caller can change its dictionary independently after make.
        supplied[next(iter(supplied))] += 333
    saved = []
    total = 0
    for index, (items, changes) in enumerate(frames):
        prior_items = tuple(list(items))
        prior_changes = changes.copy()
        if fields is None:
            scores = [post(score(x)) for x in items]
        else:
            fields.update(changes)
            scores = [post(score(x, fields.__getitem__)) for x in items]
        if k is None:
            expected = tuple(scores)
        else:
            expected = tuple(sorted(range(len(items)), key=lambda i: (-scores[i], i))[:k])
        if hand is not None:
            assert expected == hand[index]
        result = engine.apply(items, changes)
        exact(result, expected)
        assert (items, changes) == (prior_items, prior_changes)
        storage(engine, capacity)
        saved.append((result, expected, changes, prior_changes))
        total += len(items)
    for result, expected, changes, prior_changes in saved:
        exact(result, expected)
        assert changes == prior_changes
    return total


def branch(x, read):
    return x + read("right" if read("side") else "left")


def hand_checks():
    items = (0, 0, 1, 9)
    updates = ({}, {}, {"side": 1}, {"left": 120}, {"right": 7},
               {"right": 9}, {"side": 0, "left": -20})
    frames = tuple((items, change) for change in updates)
    initial = {"side": 0, "left": 8, "right": 8}
    # An equal raw result changes dependencies. A later different raw
    # result stays in the same bin before a change breaks the rank tie.
    values = ((0, 0, 0, 1),) * 5 + ((0, 0, 1, 1), (-2, -2, -2, -2))
    places = ((3, 0),) * 5 + ((2, 3), (0, 1))
    total = 0
    for capacity in (0, 1, 4, 9):
        for k, expected in ((None, values), (2, places)):
            total += run(branch, lambda v: v // 10, initial, k, capacity, frames, expected)
    plain = (((-4, 7, 7, -4), {}), ((), {}), ((7, -4), {}))
    total += run(abs, lambda v: -v, None, None, 0, plain,
                 ((-4, -7, -7, -4), (), (-7, -4)))
    return total


def sweeps():
    # The four repeated keys produce only two distinct post inputs.
    hot = (4, 2, 3, 5)
    engine = kernel.make(lambda x: x // 2, lambda v: -abs(v - 3), None, 3, 8)
    total = 0
    saved = []
    for start in range(100, 400, 50):
        cold = tuple(2 * i for i in range(start, start + 23))
        for items in (hot, hot, cold):
            expected = tuple(sorted(range(len(items)),
                                    key=lambda i: (abs(items[i] // 2 - 3), i))[:3])
            actual = engine.apply(items, {})
            exact(actual, expected)
            storage(engine, 8)
            saved.append((actual, expected))
            total += len(items)
        assert all(x in engine.values for x in hot)
        assert all(x in engine.finish for x in (1, 2))
    for actual, expected in saved:
        exact(actual, expected)
    # A formerly promoted key must be recomputed even if the earlier post
    # value was zero. It can immediately resume protected membership.
    watch = kernel.make(lambda x, read: x + read("offset"), lambda v: v // 10,
                        {"offset": 0}, None, 8)
    for offset in (0, 0, 1):
        exact(watch.apply(hot, {"offset": offset}), (0, 0, 0, 0))
        total += len(hot)
    cold = tuple(range(100, 123))
    exact(watch.apply(cold, {}), tuple((x + 1) // 10 for x in cold))
    total += len(cold)
    assert all(x in watch.values for x in hot)
    exact(watch.apply((), {"offset": 10}), ())
    exact(watch.apply(hot, {"offset": 20}), (2, 2, 2, 2))
    total += len(hot)
    storage(watch, 8)
    return total


def plain(x):
    return (x * x - 13 * x) // 7


def watched(x, read):
    if x % 7 == 0:
        return x
    choose = read("mode")
    field = "low" if (choose + x) % 3 == 0 else "high"
    v = read(field)
    if v < 0:
        return x - read("adjust") + read(field)
    if v % 2:
        return v + read("offset") + read("mode")
    return x * v


def random_frames(rng, names, k):
    pool = (0, 1, 2, -1, -4, 7, 13, -(1 << 140), (1 << 153) + 1)
    previous = ()
    for tick in range(25):
        if tick % 6 in (1, 2):
            items = previous
        elif tick % 6 == 3:
            items = previous[::-1]
        elif k is None and tick % 6 == 4:
            items = ()
        else:
            n = (k or 0) + rng.randrange(33)
            items = tuple(rng.choice(pool) if rng.randrange(3) else rng.randrange(-100, 101)
                          for _ in range(n))
        if not names or tick % 5 in (0, 1):
            changes = {}
        elif tick % 5 == 2:
            changes = {rng.choice(names): rng.choice(pool)}
        elif tick % 5 == 3:
            changes = {name: rng.choice(pool) for name in names}
        else:
            changes = last_changes.copy()
        yield items, changes
        previous = items
        last_changes = changes


def main():
    total = hand_checks() + sweeps()
    fields = {"unused" + str(i): i for i in range(67)}
    fields.update({"low": 0, "high": 1, "offset": -7, "adjust": 2, "mode": 3})
    rng = Random(1)
    for score, initial in ((plain, None), (lambda x, read: plain(x), {}), (watched, fields)):
        names = () if not initial else ("low", "high", "offset", "mode", "adjust", "unused0")
        for k in (None, 1, 2, 9):
            for capacity in (0, 1, 3, 8, 24, 2**80):
                frames = random_frames(rng, names, k)
                total += run(score, lambda v: v // 9, initial, k, capacity, frames)
    assert total < 80000


if __name__ == "__main__":
    main()
