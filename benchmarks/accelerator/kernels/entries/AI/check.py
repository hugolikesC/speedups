"""Bounded differential checks for the online integer pipeline."""

from random import Random

from kernel import make


def fresh(score, post, state, k, items, changes):
    if state is None:
        values = tuple(post(score(x)) for x in items)
    else:
        state.update(changes)
        values = tuple(post(score(x, state.__getitem__)) for x in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def check_storage(stream, capacity):
    cache = stream.cache
    assert len(cache) <= capacity and len(cache.posts) <= capacity
    if stream.previous is not None:
        items, _, values, result = stream.previous
        assert len(items) == len(values) <= capacity
        assert len(result) <= capacity and all(x in cache for x in items)
    keys = set()
    for names, route in cache.routes.items():
        assert route.names == names and len(names) == len(set(names))
        assert route.keys and all(route in cache.watch[name] for name in names)
        for key in route.keys:
            assert key in cache and key not in keys
            keys.add(key)
    for name, routes in cache.watch.items():
        for route in routes:
            assert name in route.names and cache.routes[route.names] == route


def exercise(score, post, initial, k, capacity, frames, hand=None):
    state = None if initial is None else initial.copy()
    given = None if initial is None else initial.copy()
    stream = make(score, post, given, k, capacity)
    assert given == state
    if given:
        # A caller is free to reuse the original mapping after make.
        given.clear()
    saved = []
    requests = 0
    for t, (items, changes) in enumerate(frames):
        requests += len(items)
        before = (tuple(list(items)), changes.copy())
        expected = fresh(score, post, state, k, items, changes)
        if hand is not None:
            assert expected == hand[t]
        answer = stream.apply(items, changes)
        assert type(answer) is tuple and all(type(v) is int for v in answer)
        assert answer == expected, (t, k, capacity, items, changes, expected, answer)
        assert (items, changes) == before
        assert given is None or not given
        check_storage(stream, capacity)
        saved.append((answer, expected, items, changes, before))
    for answer, expected, items, changes, before in saved:
        assert answer == expected and (items, changes) == before
    return requests


def routed(x, read):
    if x < 0:
        return -9
    name = "west" if read("gate") else "east"
    return x + read(name) + read(name)


def half(value):
    return value // 2


def hand_check():
    initial = {"gate": 0, "east": 3, "west": 9, "spare": 0}
    items = (2, -1, 2, 0, 1)
    frames = ((items, {}), (items, {"west": 1, "spare": 10}),
              (items, {"gate": 1}), (items, {"east": 40, "gate": 1}),
              (items, {"west": -10}), (items, {"gate": 0, "east": 2}))
    a = (4, -5, 4, 3, 3)
    b = (2, -5, 2, 1, 1)
    c = (-9, -5, -9, -10, -10)
    d = (3, -5, 3, 2, 2)
    ranked = (0, 2, 3)
    positions = (ranked, ranked, ranked, ranked, (1, 0, 2), ranked)
    count = exercise(routed, half, initial, None, 5, frames, (a, a, b, b, c, d))
    count += exercise(routed, half, initial, 3, 5, frames, positions)
    count += exercise(routed, half, initial, None, 1, (
        ((1,), {}), ((), {"gate": 1}), ((1,), {}), ((1, 1), {"west": 2}),
        ((), {"west": 4}), ((1,), {})), ((3,), (), (9,), (2, 2), (), (4,)))
    return count


def plain(x):
    return x if x < -4 else x % 13 - 7


def constant_fields(x, read):
    return plain(x)


def branch(x, read):
    if x % 7 == 0:
        return x
    selector = ("left", "right", "middle")[(x + read("gate")) % 3]
    code = read(selector)
    target = ("red", "blue", "green", "gold")[(x + code) % 4]
    value = read(target) - read(selector) + read(target)
    return value + read("bias") if read("gate") < 0 else value - x % 17


def bucket(value):
    return (value - 3) // 7


def frames_for(seed, state, k):
    draw = Random(seed).random
    big = 10**60 + 17
    pool = (-big, big, -1, 0, 1, 2, 2, 9, 17, 33, -2, 31, 11)
    lengths = (0, 1, 2, 8, 8, 12, 12, 12, 25, 3, 0, 9, 17, 133, 7, 8, 5, 30)
    current = {} if state is None else state.copy()
    prior = ()
    for t, size in enumerate(lengths):
        size = max(size, k or 0)
        changes = {}
        if current:
            if t in (3, 11):
                changes = {"idle": t}
            elif t in (4, 6):
                changes = {"idle": -t, "gate": current["gate"]}
            elif t in (5, 7, 10, 14):
                changes = {"gate": 1 - t, "left": t + 1, "gold": -big}
            elif t % 3 == 0:
                changes = {name: int(draw() * 21) - 10 for name in current}
            else:
                changes = {("red", "blue", "green", "bias")[int(draw() * 4)]: t}
            current.update(changes)
        if t in (4, 6, 7):
            items = tuple(list(prior))
        elif t == 13:
            items = tuple(int(draw() * 61) - 30 for _ in range(size))
        elif t == 12:
            items = (-big,) * size
        elif t == 16:
            items = prior[::-1]
        else:
            items = tuple(pool[int(draw() * len(pool))] for _ in range(size))
        prior = items
        yield items, changes


def main():
    state = {"gate": 0, "left": -1, "right": 2, "middle": 0, "red": 1,
             "blue": 2, "green": 0, "gold": -9, "bias": 2**201, "idle": 0}
    count = hand_check()
    for seed in (1, 2):
        for score, fields in ((plain, None), (branch, state), (constant_fields, {})):
            for k in (None, 1, 3, 10):
                for capacity in (0, 1, 5, 16, 256):
                    count += exercise(score, bucket, fields, k, capacity,
                                      frames_for(seed, fields, k))

    # Every entry ties. The original position alone decides the winners.
    for k in (1, 3, 16):
        count += exercise(plain, lambda x: 0, None, k, 2**100,
                          ((tuple(range(16)), {}), (tuple(range(128, 0, -1)), {})),
                          (tuple(range(k)), tuple(range(k))))
    assert count < 80_000


if __name__ == "__main__":
    main()
