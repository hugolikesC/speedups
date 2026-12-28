"""Small deterministic differential checks of ordered replies and top positions."""

from random import Random

import kernel


BIG = 1 << 245
FIELDS = ("east", "west", "north", "south", "near", "far")


def compare(score, post, initial, frames, k, limit, hand=None):
    state = None if initial is None else initial.copy()
    supplied = None if initial is None else initial.copy()
    stream = kernel.make(score, post, supplied, k, limit)
    assert supplied == initial
    if supplied is not None:
        supplied.clear()  # the stream must own its copy
    snapshot = tuple((tuple(items), changes.copy()) for items, changes in frames)
    saved = []
    count = 0
    for step, (items, changes) in enumerate(frames):
        if state is None:
            values = [post(score(key)) for key in items]
        else:
            state.update(changes)
            values = [post(score(key, state.__getitem__)) for key in items]
        if k is None:
            expected = tuple(values)
        else:
            assert 1 <= k <= len(items)
            positions = sorted(range(len(items)), key=lambda i: (-values[i], i))
            expected = tuple(positions[:k])
        if hand is not None:
            assert expected == hand[step]
        result = stream.apply(items, changes)
        assert type(result) is tuple and all(type(x) is int for x in result)
        assert result == expected, (step, k, limit, expected, result)
        saved.append((result, expected))
        count += len(items)
    assert tuple(frames) == snapshot
    assert all(result == expected for result, expected in saved)
    return count


def hand_check():
    def routed(key, read):
        if key == 0:
            return read("b" if read("side") else "a")
        return read("r") if key == 1 else 5 * key

    def threshold(value):
        return int(value >= 10)

    initial = dict(side=0, a=7, b=8, r=14)
    changes = ({}, {"side": 1}, {"a": 15}, {"b": 10}, {"r": 9},
               {"a": 8, "side": 0, "b": 9})
    frames = tuple(((0, 1, 2, 0, -1, 1), change) for change in changes)
    first = (0, 1, 1, 0, 0, 1)
    full = (first, first, first, (1, 1, 1, 1, 0, 1),
            (1, 0, 1, 1, 0, 0), (0, 0, 1, 0, 0, 0))
    top = ((1, 2), (1, 2), (1, 2), (0, 1), (0, 2), (2, 0))
    count = 0
    for limit in (0, 1, 4, 6, 30):
        count += compare(routed, threshold, initial, frames, None, limit, full)
        count += compare(routed, threshold, initial, frames, 2, limit, top)

    # Moving below the floor preserves the winners. Matching it can break
    # the position tie and must trigger a fresh comparison.
    initial = dict(zip(FIELDS, (100, 130, 30, 20, 110, 18)))
    batches = ({}, {"north": 60}, {"near": 111}, {"north": 110},
               {"near": 120}, {"west": -BIG}, {"near": -BIG, "west": BIG})
    frames = tuple((tuple(range(6)), change) for change in batches)
    winners = ((1, 4), (1, 4), (1, 4), (1, 2), (1, 4), (4, 2), (1, 2))
    return count + compare(lambda i, read: read(FIELDS[i]), lambda x: x // 10,
                           initial, frames, 2, 6, winners)


def watched(x, read):
    if x % 9 == 0:
        return -x
    index = (x + read("route")) % len(FIELDS)
    name = FIELDS[index]
    first = read(name)
    if first % 3:
        return x + first + read(name) + read(FIELDS[index - 1])
    return read("scale") * x - first


def plain(x):
    return x * x - 3 * x if x % 4 else x % 17


def no_fields(x, read):
    return plain(x)


def quantize(x):
    if abs(x) >= BIG // 2:
        return x // 3
    return (x + 12) // 17


def random_frames(rng, initial, k):
    state = None if initial is None else initial.copy()
    pool = list(range(-16, 18)) + [-BIG, BIG, BIG + 1, -2, -1]
    sizes = (0, 23, 23, 23, 5, 101, 12, 60, 16, 1, 55, 55,
             55, 55, 80, 13, 12, 103, 0, 20, 30, 4, 18, 35)
    frames = []
    for step, size in enumerate(sizes):
        size = max(size, k or 0)
        if step in (2, 3, 11, 13):
            items = frames[-1][0]
        elif step == 12:
            items = frames[-1][0][::-1]
        elif step in (4, 5, 6, 7, 16, 17):
            items = tuple(rng.sample(range(-2000, 2000), size))
        elif step in (1, 10, 14, 23):
            items = tuple(rng.choice(pool[:6]) for _ in range(size))
        else:
            items = tuple(rng.choice(pool) for _ in range(size))
        changes = {}
        if state:
            if step in (2, 8, 15, 19):
                changes["route"] = state["route"]
            elif step in (5, 9, 12, 13, 18):
                changes = {name: rng.choice(pool) for name in state}
            elif step == 3:
                changes["route"] = state["route"] + 1
            elif step % 3:
                changes[rng.choice(tuple(state))] = rng.choice(pool)
            state.update(changes)
        frames.append((items, changes))
    return tuple(frames)


def main():
    total = hand_check()
    rng = Random(13079)
    fields = dict(zip(FIELDS, range(-2, 4)), route=0, scale=BIG)
    for score, initial in ((plain, None), (no_fields, {}), (watched, fields)):
        for k in (None, 1, 5):
            for limit in (0, 1, 9, 47, 192):
                frames = random_frames(rng, initial, k)
                total += compare(score, quantize, initial, frames, k, limit)

    # Long runs change from disjoint keys to repeated scores to hot keys.
    # Check ties at the maximum, an isolated maximum, and negative values.
    frames = tuple((tuple(range(i * 300, (i + 1) * 300)), {}) for i in range(8))
    frames += ((tuple(range(-150, 150)), {}), ((-BIG,) * 300, {}),
               (tuple(range(4)) * 75, {}), (tuple(range(3, -1, -1)) * 75, {}))
    for limit in (0, 17, 300):
        for post in (lambda x: -x, lambda x: int(x >= 4)):
            total += compare(lambda x: x, post, None, frames, 4, limit)
    assert 40000 < total < 80000


if __name__ == "__main__":
    main()
