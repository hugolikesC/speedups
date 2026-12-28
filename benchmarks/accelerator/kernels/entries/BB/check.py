"""Small direct differential tests of the online processor."""

from random import Random

import kernel


def direct(score, post, fields, k, items, changes):
    if fields is None:
        values = [post(score(x)) for x in items]
    else:
        fields.update(changes)
        values = [post(score(x, fields.__getitem__)) for x in items]
    if k is None:
        return tuple(values)
    pairs = sorted((-v, i) for i, v in enumerate(values))
    return tuple(i for _, i in pairs[:k])


def check_job(score, post, initial, k, capacity, frames, hand=None):
    source = None if initial is None else initial.copy()
    reference = None if initial is None else initial.copy()
    engine = kernel.make(score, post, source, k, capacity)
    assert source == initial
    if source is not None:
        source.clear()  # The engine owns its copy.
    saved = []
    total = 0
    for number, (items, changes) in enumerate(frames):
        before = changes.copy()
        original = tuple(list(items))
        expected = direct(score, post, reference, k, items, changes)
        if hand is not None:
            assert expected == hand[number]
        got = engine.apply(items, changes)
        assert type(got) is tuple and all(type(x) is int for x in got)
        assert got == expected, (number, k, capacity, got, expected)
        assert items == original and changes == before
        saved.append((got, expected, items, original, changes, before))
        total += len(items)
    for got, expected, items, original, changes, before in saved:
        assert got == expected and items == original and changes == before
    return total


def hand_checks():
    def branch(x, read):
        if x == 8:
            return 10
        side = "right" if read("switch") and x % 2 else "left"
        return x + read(side)

    def post(raw):
        return raw // 2

    fields = {"left": 8, "right": 8, "switch": 0}
    row = (3, 2, 3, 8, 0)
    frames = [
        (row, {}),
        (row, {"switch": 1}),  # Same result, now two distinct read sets.
        (row, {"right": 12}),
        (row, {"left": 9}),
        (row, {"left": 10}),
        (row, {"left": 12}),  # Tie at rank two, won by earlier position.
        (row, {"switch": 0, "left": 2, "right": -8}),
        ((8, 3, 2, 3, 0, 8), {"right": -7}),
    ]
    full = [(5, 5, 5, 5, 4), (5, 5, 5, 5, 4), (7, 5, 7, 5, 4),
            (7, 5, 7, 5, 4), (7, 6, 7, 5, 5), (7, 7, 7, 5, 6),
            (2, 2, 2, 5, 1), (5, 2, 2, 2, 1, 5)]
    top = [(0, 1), (0, 1), (0, 2), (0, 2), (0, 2), (0, 1), (3, 0), (0, 5)]
    total = 0
    for cap in (0, 1, 4, 5, 8):
        total += check_job(branch, post, fields, None, cap, frames, full)
        total += check_job(branch, post, fields, 2, cap, frames, top)
    return total


def plain(x):
    return (x // 3) * (1 - 2 * (x & 1))


def projection_checks():
    def split(x, read):
        if x < 0:
            return read("fixed")
        if read("route"):
            return read("even" if x % 2 == 0 else "odd") + x
        return read("base") + x

    # All nonnegative keys initially read the same two fields. Split them
    # without changing a score, then perturb a single newly visible field.
    fields = dict(fixed=99, base=4, even=4, odd=4, route=0)
    row = tuple(range(24)) + (23, 2, 23, -1, -1, -1)
    mixed = row[:18] + tuple(range(32, 43))
    frames = [
        (row, {}),
        (row, {"base": 5}),
        (row, {"base": 4, "fixed": 100}),
        (row, {"route": 1}),
        (row, {"base": -300}),
        (row, {"odd": 200}),
        (row, {"even": 200, "odd": 200}),
        (row, {"route": 0}),
        (row, {"route": 1}),
        (row[5:], {"odd": 7}),
        (row[5:], {"even": 3}),
        (row, {"route": 0, "base": 10}),
        (row, {"route": 1}),
        (mixed, {}),  # Force eviction while the split is still pending.
        (mixed, {"odd": 75}),
        (mixed, {"even": 87}),
    ]
    return sum(check_job(split, rounded, fields, k, cap, frames)
               for k in (None, 1, 3, 11) for cap in (25, 30, 32))


def no_reads(x, read):
    return plain(x)


def watched(x, read):
    if x % 13 == 0:
        return plain(x)
    lane = x % 4
    if lane == 0:
        return read("bias") + x - read("bias") // 4
    branch = read("gate")
    first, second = ("a", "b") if x % 5 else ("b", "a")
    if branch & 1:
        value = read(first) + read(second)
    else:
        value = read("bias")
    if (branch + value + x) % 3 == 0:
        value += read("f" + str(lane))
    return value + x // 2


def rounded(value):
    return (value + 3) // 7


def generate(rng, initial, shortest):
    big = 1 << 277
    keys = tuple(range(-11, 19)) + (big, big + 1, -big, 0, 0, 1, 2)
    state = dict(initial or {})
    names = tuple(state)
    prior = ()
    frames = []
    for step in range(32):
        stage = step % 8
        if stage == 0:
            row = tuple(rng.choices(keys, k=rng.randint(max(12, shortest), 38)))
        elif stage == 1:
            row = tuple(list(prior))
        elif stage == 2:
            row = tuple(reversed(prior))
        elif stage == 4:
            row = tuple(rng.choices(keys, k=shortest))
        elif stage == 6:
            row = (rng.choice(keys),) * rng.randint(max(shortest, 8), 18)
        else:
            row = prior
        delta = {}
        if names:
            if step % 5 == 1:
                name = rng.choice(names)
                delta[name] = state[name]
            elif step % 5 == 2:
                delta["gate"] = state["gate"] + 1
            elif step % 5 == 3:
                delta = {name: rng.randint(-15, 15) for name in names}
                delta["bias"] += big if step % 2 else -big
            elif step % 5 == 4:
                for name in rng.sample(names, 2):
                    delta[name] = rng.randint(-10, 10)
        state.update(delta)
        frames.append((row, delta))
        prior = row
    return frames


def main():
    total = hand_checks() + projection_checks()
    fields = dict(gate=0, bias=-5, a=12, b=4, f1=2, f2=-1, f3=9, spare=42)
    jobs = 0
    for seed in (1, 2):
        rng = Random(seed)
        for score, initial in ((plain, None), (no_reads, {}), (watched, fields)):
            for k in (None, 1, 2, 6):
                frames = generate(rng, initial, k or 0)
                for cap in (0, 1, 7, 19, 48):
                    total += check_job(score, rounded, initial, k, cap, frames)
                    jobs += 1
    assert jobs == 120 and total < 80000


if __name__ == "__main__":
    main()
