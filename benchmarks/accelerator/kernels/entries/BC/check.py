"""Small differential checks for complete, immutable online replies."""

from random import Random

import kernel


def direct(score, post, fields, k, items):
    if fields is None:
        values = tuple(post(score(x)) for x in items)
    else:
        values = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def check(reply, expected):
    assert type(reply) is tuple and all(type(i) is int for i in reply)
    assert reply == expected, (reply, expected)


def hand():
    def choose(x, read):
        if x < 0:
            return x
        return x + read("hi" if read("gate") else "lo")

    def post(v):
        return v // 2

    items = (4, 5, 1, 4, -1)
    initial = {"gate": 0, "lo": 2, "hi": -6}
    mapped = kernel.make(choose, post, initial, None, 5)
    ranked = kernel.make(choose, post, initial, 3, 5)
    initial["lo"] = 999  # Each instance already has a private copy.
    steps = (
        ({}, (3, 3, 1, 3, -1), (0, 1, 3)),
        ({"hi": 2}, (3, 3, 1, 3, -1), (0, 1, 3)),
        ({"gate": 1}, (3, 3, 1, 3, -1), (0, 1, 3)),
        ({"hi": -6, "lo": 100}, (-1, -1, -3, -1, -1), (0, 1, 3)),
        ({"hi": -8}, (-2, -2, -4, -2, -1), (4, 0, 1)),
    )
    for changes, values, winners in steps:
        check(mapped.apply(items, changes), values)
        check(ranked.apply(items, changes), winners)

    # A losing key moves below the cutoff, then ties at an earlier position.
    def by_name(key, read):
        return read(str(key))

    order = (2, 1, 0, 0, 3)
    state = {"0": 20, "1": 12, "2": 4, "3": 0}
    engine = kernel.make(by_name, post, state, 2, 5)
    check(engine.apply(order, {}), (2, 3))
    check(engine.apply(order, {"1": 18}), (2, 3))
    check(engine.apply(order, {"1": 19}), (2, 3))
    check(engine.apply(order, {"2": 20}), (0, 2))
    check(engine.apply(order, {"0": 0}), (0, 1))
    check(engine.apply((2, 0, 3, 2, 1), {}), (0, 3))

    # Two winners trade places above a fixed cutoff, then tie at three positions.
    order = (0, 1, 2, 3, 0, 4, 4, 5, 5)
    state = {"0": 20, "1": 30, "2": 10, "3": 4, "4": 2, "5": 0}
    engine = kernel.make(by_name, post, state, 4, 9)
    check(engine.apply(order, {}), (1, 0, 4, 2))
    check(engine.apply(order, {"0": 32}), (0, 4, 1, 2))
    check(engine.apply(order, {"1": 32, "4": 6}), (0, 1, 4, 2))
    # Return to the first score vector with a different order of source keys.
    order = (0, 1, 2, 3, 0, 5, 5, 4, 4)
    check(engine.apply(order, {"0": 20, "1": 30, "4": 0, "5": 2}), (1, 0, 4, 2))


def plain(x):
    return x * 7 - 3


def empty_fields(x, read):
    return x * 5 + 1


def watched(x, read):
    if x % 11 == 0:
        return x
    name = ("a", "b", "c", "d")[(read("route") + x) % 4]
    amount = read(name)
    if amount < 0:
        return x - read("fee") + read(name)
    if x % 2:
        return x + amount
    return x + read(name) * read("scale")


def band(v):
    return abs(v) % 31 // 4 - 3


def scaled(v):
    return (v - 3) // 7


def trial(rng, score, post, initial, k, capacity, saved):
    supplied = None if initial is None else initial.copy()
    fields = None if initial is None else initial.copy()
    engine = kernel.make(score, post, supplied, k, capacity)
    assert supplied == initial
    names = tuple(fields or ())
    big = 1 << 170
    domain = (-big, -11, -5, -1, 0, 1, 1, 2, 3, 4, 8, 11, 17, big + 123)
    size = 0
    last = ()
    for i in range(32):
        phase = i % 8
        if phase == 0:
            length = max(k or 0, (1, 9, 29, 14)[i // 8])
            items = tuple(rng.choice(domain) for _ in range(length))
        elif phase in (1, 2, 3):
            items = tuple(list(last))
        elif phase == 4:
            items = tuple(reversed(last))
        elif phase == 5:
            items = tuple(rng.randrange(-200, 201) for _ in range(rng.randrange(12, 44)))
        elif phase == 6:
            items = (rng.choice(domain),) * max(k or 0, rng.randrange(1, 28))
        else:
            items = tuple(rng.choice(domain) for _ in range(k or 0))

        changes = {}
        if names:
            if phase == 0:
                changes = {"unused": i}
            elif phase == 1:
                changes = {"route": fields["route"], "fee": fields["fee"]}
            elif phase == 2:
                changes = {rng.choice(("a", "b", "c", "d")): rng.choice(domain)}
            elif phase == 3:
                changes = {"route": fields["route"] + 1}
            elif phase == 5:
                changes = {name: rng.choice(domain) for name in names}
            elif phase == 7:
                changes = {"scale": rng.choice(domain), "a": -2, "b": 3}
            fields.update(changes)

        before = (tuple(list(items)), changes.copy())
        expected = direct(score, post, fields, k, items)
        result = engine.apply(items, changes)
        assert supplied == initial and (items, changes) == before
        check(result, expected)
        saved.append((result, expected))
        size += len(items)
        last = items
    return size


def main():
    hand()
    rng = Random(47)
    initial = dict(route=0, a=1, b=-2, c=0, d=9, fee=4, scale=5, unused=12)
    scenarios = ((plain, None), (empty_fields, {}), (watched, initial))
    saved = []
    count = 0
    for score, fields in scenarios:
        for post in (band, scaled):
            for k in (None, 1, 3, 9):
                for cap in (0, 1, 5, 13, 40, 1 << 90):
                    count += trial(rng, score, post, fields, k, cap, saved)
    for result, expected in saved:
        check(result, expected)
    assert count < 79000
    print(len(saved), "randomized frames,", count, "items, retained replies verified")
    print("Hand checks passed")


if __name__ == "__main__":
    main()
