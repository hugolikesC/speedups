"""Deterministic online differential checks, without external inputs."""

from random import Random

import kernel


def exact(actual, expected, context):
    assert type(actual) is tuple and all(type(x) is int for x in actual), context
    assert actual == expected, (context, actual, expected)


def exercise(score, post, initial, frames, k, capacity, hand=None):
    supplied = None if initial is None else initial.copy()
    engine = kernel.make(score, post, supplied, k, capacity)
    assert supplied == initial
    if supplied is not None:
        supplied.clear()  # The engine must own its field values.
    state = None if initial is None else initial.copy()
    saved = []
    count = 0
    for step, (items, changes) in enumerate(frames):
        before = changes.copy()
        item_copy = tuple(list(items))
        if state is None:
            values = tuple(post(score(x)) for x in items)
        else:
            state.update(changes)
            values = tuple(post(score(x, state.__getitem__)) for x in items)
        if k is None:
            expected = values
        else:
            assert k <= len(items)
            expected = tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])
        context = k, capacity, step
        if hand is not None:
            exact(expected, hand[step], context)
        actual = engine.apply(items, changes)
        exact(actual, expected, context)
        assert (items, changes) == (item_copy, before)
        saved.append((actual, expected, context))
        if capacity:
            assert len(engine) <= capacity and len(engine.memo) <= capacity
            if engine.items_seen is not None:
                assert len(engine.items_seen) <= capacity
                assert set(engine.items_seen) <= set(engine)
            grouped = [key for group in engine.paths.values() for key in group]
            assert len(grouped) == len(set(grouped))
            assert set(grouped) <= set(engine)
        count += len(items)
    for actual, expected, context in saved:
        exact(actual, expected, ("saved", context))
    return count


def hand_checks():
    def score(x, read):
        if x == 1:
            return read("a") if read("switch") == 0 else read("b")
        if x == 2:
            return read("c")
        return x

    initial = {"switch": 0, "a": 29, "b": 20, "c": 31}
    keys = (1, 2, 1, 2, 19, 18, 2, 5)
    frames = tuple((keys, delta) for delta in (
        {}, {"switch": 1}, {"a": 200}, {"b": 39}, {"c": 10}, {"b": -1},
        {"switch": 0, "a": 100, "c": 100}))
    # The first branch change gives the same projected value but new reads.
    ranks = ((1, 3, 6), (1, 3, 6), (1, 3, 6), (0, 1, 2), (0, 2, 1),
             (1, 3, 4), (0, 1, 2))
    count = 0
    for capacity in (0, 1, 4, 8, 17):
        count += exercise(score, lambda v: v // 10, initial, frames, 3, capacity, ranks)
        count += exercise(score, lambda v: v // 10, initial, frames, None, capacity)
    simple = (((9, -9, 9, 2), {}), ((2, 9, -9, 9), {}))
    count += exercise(abs, lambda v: v // 2, None, simple, 2, 4, ((0, 1), (1, 2)))
    count += exercise(lambda x, read: x, abs, {}, simple, 2, 0, ((0, 1), (1, 2)))
    count += exercise(lambda x, read: x, abs, {}, (((), {}), ((-5, 2), {}), ((), {})),
                      None, 2, ((), (5, 2), ()))
    return count


def difficult():
    def watched(x, read):
        return read(str(x))

    fields = {str(i): 0 for i in range(70)}
    items = tuple(range(16)) + (69,) * 9
    reversed_items = items[::-1]
    frames = (
        (items, {}), (items, {"69": 1}), (items, {"69": 0}),
        (items, {str(i): -99 for i in range(12)}),
        (items, {"14": 1, "15": 1, "2": 1}),
        (reversed_items, {str(i): 0 for i in range(70)}),
        (items, {}), (items, {"69": 5}), (items, {"69": -5, "0": 5}),
        (items[1:] + (50,), {"0": 500}), (items[1:] + (50,), {"0": -2, "50": 11}),
        (items, {"1": 11}), (items, {"1": 11}), (items, {"2": 11}),
    )
    count = 0
    for k in (None, 1, 3, 9, 25):
        for cap in (1, 16, 25, 1 << 80):
            count += exercise(watched, lambda x: x, fields, frames, k, cap)
    # A changed layout can retain all the old cutoff ties, promote a new
    # contender after those ties, or lose every candidate above that cutoff.
    equal = tuple(range(20))
    frames = tuple((row, {}) for row in (
        equal, equal[::-1], equal + (100,), (100,) + equal, (-50,) * 30,
        (-50,) * 3 + equal, (100,) * 15 + equal, equal))
    count += exercise(lambda x: x // 20, lambda v: v, None, frames, 3, 40)
    return count


def plain(x):
    return (x // 3) * 5 - (x % 7)


def branched(x, read):
    if x % 5 == 0:
        return -x
    if x % 7 == 0:
        return read("shared") + read("shared") - x
    gate = read("gate")
    index = (x + gate) % 13
    a = read(str(index))
    if (a + gate) % 3:
        return a + read("shared") + x % 7
    return read(str((index + 1) % 13)) - x


def project(value):
    return value // 11 if value % 4 else 0


def random_checks(seed):
    random = Random(seed)
    huge = 1 << 211
    domain = tuple(range(-16, 17)) + (-huge, huge + 1)
    initial = {str(i): i - 7 for i in range(13)}
    initial.update(gate=0, shared=huge)
    frames = []
    keys = [random.choice(domain) for _ in range(24)]
    current = initial.copy()
    for step in range(28):
        if step % 9 == 3:
            random.shuffle(keys)
        elif step % 9 == 5:
            keys.insert(random.randrange(len(keys)), random.choice(domain))
        elif step % 9 == 7:
            keys.pop(random.randrange(len(keys)))
        elif step % 9 == 8:
            keys[random.randrange(len(keys))] = random.choice(domain)

        if step % 11 == 8:
            changes = {field: random.choice(domain) for field in current}
        elif step % 4 == 1:
            field = random.choice(tuple(current))
            changes = {field: current[field]}
        elif step % 4 == 2:
            changes = {}
        else:
            field = random.choice(tuple(current))
            changes = {field: random.choice(domain)}
        current.update(changes)
        frames.append((tuple(keys), changes))
    count = 0
    for score, fields in ((plain, None), (branched, initial)):
        for k in (None, 1, 5, 13):
            cases = tuple((() if k is None and j == 13 else keys,
                           {} if fields is None else changes)
                          for j, (keys, changes) in enumerate(frames))
            for capacity in (0, 1, 8, 24, 40):
                count += exercise(score, project, fields, cases, k, capacity)
    return count


def main():
    count = hand_checks() + difficult() + random_checks(1) + random_checks(2)
    assert count < 80000
    return count


if __name__ == "__main__":
    main()
