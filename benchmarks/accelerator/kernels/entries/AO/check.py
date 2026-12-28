"""Small deterministic comparisons against independent per-position evaluation."""

from random import Random

import kernel


BIG = 1 << 163


def _direct(score, post, state, items, k):
    if state is None:
        values = [post(score(x)) for x in items]
    else:
        values = [post(score(x, state.__getitem__)) for x in items]
    if k is None:
        return tuple(values)
    return tuple(sorted(range(len(values)), key=lambda p: (-values[p], p))[:k])


def _check(score, post, initial, k, capacity, frames, known=None):
    start = None if initial is None else initial.copy()
    state = None if initial is None else initial.copy()
    stream = kernel.make(score, post, start, k, capacity)
    assert start == initial
    if start is not None:
        start.clear()
    saved = []
    count = 0
    for i, (items, changes) in enumerate(frames):
        before = tuple(list(items)), changes.copy()
        if state is not None:
            state.update(changes)
        expected = _direct(score, post, state, items, k)
        if known is not None:
            assert expected == known[i]
        reply = stream.apply(items, changes)
        assert (items, changes) == before
        assert type(reply) is tuple and all(type(x) is int for x in reply)
        assert reply == expected, (k, capacity, i, reply, expected)
        saved.append((reply, expected, items, changes, before))
        count += len(items)
    for reply, expected, items, changes, before in saved:
        assert reply == expected
        assert (items, changes) == before
    return count


def _hand():
    def route(x, read):
        if x != 9:
            return x
        name = "right" if read("route") else "left"
        return (read(name) + read(name)) // 2

    items = (9, -1, 9, 2, -1, 9)
    initial = {"route": 0, "left": 4, "right": 5, "unused": 0}
    updates = [{}, {"route": 1}, {"left": 100}, {"right": 2},
               {"right": -20}, {"route": 0, "left": 0, "right": 230},
               {"left": 0, "unused": BIG}]
    a = (2, -1, 2, 1, -1, 2)
    b = (1, -1, 1, 1, -1, 1)
    c = (-10, -1, -10, 1, -1, -10)
    d = (0, -1, 0, 1, -1, 0)
    first = (0, 2, 5, 3)
    last = (3, 0, 2, 5)
    total = 0
    for k, known in [(None, [a, a, a, b, c, d, d]),
                     (4, [first, first, first, (0, 2, 3, 5),
                          (3, 1, 4, 0), last, last])]:
        for cap in (0, 1, 3, 6):
            total += _check(route, lambda v: v // 2, initial, k, cap,
                            [(items, change) for change in updates], known)
    return total


def _local():
    # Repeated ties, changes entirely below the cutoff, then new leaders.
    rng = Random(428)
    keys = list(range(-12, 13))
    start = {str(x): x for x in keys}
    updates = [{}, {"-12": -13}, {"-11": -12}, {"-12": BIG},
               {"-12": -BIG, "2": BIG}, {name: 0 for name in start}]
    for i in range(26):
        updates.append({str(x): rng.randint(-6, 6)
                        for x in rng.sample(keys, 1 + i % 4)})
    total = 0
    for items in (tuple(keys), tuple([-12, 1, 0] * 4 + keys)):
        for k in (None, 1, 5, 16, len(items)):
            total += _check(lambda x, read: read(str(x)), lambda y: y, start,
                            k, len(items), [(items, u) for u in updates])
    return total


def _watched(x, read):
    if x % 8 == 0:
        return -x
    tag = ("a", "b", "c")[(x + read("r")) % 3]
    first = read(tag)
    branch = "d" if (first + x) % 2 else "e"
    return x * (first + read(tag)) + read(branch) - read("r")


def _post(v):
    return -BIG * v if v % 5 == 0 else v % 13 - 6


def _frames(rng, initial, k):
    pool = (-BIG, -BIG + 1, -2, -1, 0, 1, 2, 3, 7, 8, 10, BIG, BIG + 3)
    state = initial.copy() if initial else {}
    frames = []
    for i in range(20):
        if i % 5 == 0:
            n = rng.randint(k or 0, 19)
            if i == 5 or i == 10:
                n = k or (1 if i == 10 else 0)
            items = tuple(rng.choice(pool) for _ in range(n))
        elif i % 5 == 2:
            items = tuple(list(items))
        elif i % 5 == 3:
            items = tuple(rng.sample(items, len(items)))
        elif i % 5 == 4:
            items += (BIG, -2, -1, BIG)
        change = {}
        if state:
            if i % 5 == 0:
                change = {"r": state["r"]}
            elif i % 5 == 1:
                change = {name: rng.choice(pool) for name in state}
            elif i % 5 == 2:
                change = {"r": state["r"] + 1, "unused": rng.choice(pool)}
            elif i % 5 == 3:
                change = {"unused": rng.choice(pool)}
            else:
                change = {rng.choice(("a", "b", "c", "d", "e")): rng.choice(pool)}
            state.update(change)
        frames.append((items, change))
    return frames


def main():
    total = _hand() + _local()
    initial = dict(r=1, a=2, b=-3, c=4, d=BIG, e=0, unused=2)
    for seed in (17, 519):
        rng = Random(seed)
        for score, start in [(lambda x: x * x - 1, None),
                             (lambda x, read: x - 1, {}), (_watched, initial)]:
            for k in (None, 1, 4, 9):
                frames = _frames(rng, start, k)
                for cap in (0, 1, 5, 15, BIG):
                    total += _check(score, _post, start, k, cap, frames)
    assert total < 80000
    return total


if __name__ == "__main__":
    main()
