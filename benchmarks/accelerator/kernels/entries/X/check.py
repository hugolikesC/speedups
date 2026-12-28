"""Bounded differential checks for the four stream modes."""

from random import Random

from kernel import make


def check_value(got, expected):
    assert type(got) is tuple and all(type(value) is int for value in got)
    assert got == expected, (got, expected)


def compare(score, post, initial, k, capacity, frames, retained):
    live = None if initial is None else initial.copy()
    supplied = None if live is None else live.copy()
    engine = make(score, post, supplied, k, capacity)
    assert supplied == live
    if supplied is not None:
        # The caller can repurpose its dict after construction.
        supplied.clear()
    count = 0
    for items, updates in frames:
        count += len(items)
        batch = updates.copy()
        original = list(items)
        if live is None:
            values = tuple(post(score(key)) for key in items)
        else:
            live.update(batch)
            values = tuple(post(score(key, live.__getitem__)) for key in items)
        if k is None:
            expected = values
        else:
            expected = tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])
        actual = engine.apply(items, batch)
        check_value(actual, expected)
        assert batch == updates and list(items) == original
        batch.clear()
        retained.append((actual, expected))
    return count


def switch(key, read):
    if key != 7:
        return key
    return read("right") if read("switch") else read("left")


def hand_check():
    items = (7, 23, 21, 7, 9, 10)
    initial = {"left": 11, "right": 18, "switch": 0}
    full = make(switch, lambda x: x // 10, initial, None, 6)
    page = make(switch, lambda x: x // 10, initial, 3, 6)
    held = []
    # The switch changes a dependency without changing a projected value.
    for change in ({}, {"left": 19}, {"switch": 1}, {"left": 100}):
        result = full.apply(items, change)
        check_value(result, (1, 2, 2, 1, 0, 1))
        held.append(result)
        check_value(page.apply(items, change), (1, 2, 0))
    check_value(full.apply(items, {"right": 21}), (2, 2, 2, 2, 0, 1))
    check_value(page.apply(items, {"right": 21}), (0, 1, 2))
    check_value(page.apply(items, {"switch": 0, "left": -1}), (1, 2, 5))
    check_value(full.apply((), {"switch": 0}), ())
    check_value(full.apply((7,), {}), (10,))
    for answer in held:
        check_value(answer, (1, 2, 2, 1, 0, 1))


def watched(x, read):
    if x % 9 == 0:
        return -x
    direction = read("mode")
    if (direction + x) % 3:
        bias = read("bias")
        if bias < 0:
            return x * read("scale") + read("bias")
        return x + bias + read("left")
    side = read("right")
    if side & 1:
        return side - x + read("mode") * read("left")
    return x - side


def plain(x):
    return x * (x - 7) // 9


def collapse(x):
    return 4 if x >= 52 else -5 if x < -47 else 0


def wide(x):
    return -(x << 92) + 1


def inputs(rng, initial, k, capacity):
    keys = (-2, -1, 0, 1, 2, 3, 7, 8, 26, -(1 << 319), (1 << 410) + 5)
    fields = {} if initial is None else initial.copy()
    shortest = k or 0
    sizes = (shortest, max(shortest, 1), max(shortest, capacity),
             max(shortest, 8), max(shortest, capacity + 1), max(shortest, 37))
    items = ()
    for t in range(42):
        phase = t % 7
        if phase == 0:
            n = sizes[t // 7]
            items = tuple(rng.choice(keys) for _ in range(n))
        elif phase == 3:
            items = items[::-1]
        elif phase == 5:
            items = tuple(rng.randrange(-12, 14) if rng.randrange(3) == 0 else x
                          for x in items)
        changes = {}
        if fields:
            if phase == 1:
                changes = {"mode": fields["mode"] + 1}
            elif phase == 2:
                changes = {"bias": rng.randrange(-4, 5)}
            elif phase == 3:
                changes = {"left": fields["left"], "right": fields["right"] + 1}
            elif phase == 4:
                changes = {name: rng.choice(keys) for name in fields}
            elif phase == 6:
                changes = fields.copy()
            fields.update(changes)
        yield items, changes


def boundary_frames():
    items = (1, 2, 0, 2, 1, 3, 3, 0)
    changes = ({}, {"d": 39}, {"d": 40}, {"b": 40}, {"b": 49},
               {"a": 50}, {"d": 100}, {"c": -50})
    for change in changes:
        yield items, change
    yield (3, 3, 1), {"b": 0}
    yield items, {"b": 80, "d": -10}
    yield tuple(range(4)) * 16, {"c": 60}
    yield items, {"d": 33}


def plateaus():
    # Two occurrences per source. Every raw value changes on a drift step.
    items = tuple(range(64)) * 2
    for offset in (0, 1, 11, 23, 45, 80, 98, 99):
        yield items, {"offset": offset}
    yield items, {"boost": 100}
    yield items, {"offset": 0, "boost": 0}
    yield items[::-1], {"offset": -1}
    yield items, {"offset": 0}


def main():
    hand_check()
    retained = []
    count = 0
    fields = {"mode": 0, "bias": -2, "scale": 7, "left": 0, "right": 1, "unused": 9}
    for seed in (1, 2):
        rng = Random(seed)
        for fn, initial in ((plain, None), (watched, fields),
                            (lambda x, read: plain(x), {})):
            for k in (None, 1, 3, 8):
                for limit in (0, 1, 4, 16, 40):
                    count += compare(fn, collapse if seed == 1 else wide, initial, k, limit,
                                     inputs(rng, initial, k, limit), retained)

    def local(x, read):
        return read("abcd"[x])

    for k in (None, 3, 6):
        for limit in (0, 3, 4, 8, 64):
            # Keep the shorter frame legal when asking for a six-place page.
            jobs = ((items, change) for items, change in boundary_frames()
                    if k is None or len(items) >= k)
            count += compare(local, lambda x: x // 10, dict(a=40, b=30, c=50, d=5),
                             k, limit, jobs, retained)

    def demand(x, read):
        return (x % 4) * 100 + read("offset") + (read("boost") if x == 0 else 0)

    for k in (None, 8):
        for limit in (0, 63, 128):
            count += compare(demand, lambda x: x // 100, dict(offset=0, boost=0),
                             k, limit, plateaus(), retained)
    assert count < 79000, count
    for answer, expected in reversed(retained):
        check_value(answer, expected)


if __name__ == "__main__":
    main()
