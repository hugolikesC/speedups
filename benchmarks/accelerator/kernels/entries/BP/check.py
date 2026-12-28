"""Small differential checks for full results and ranked positions."""

from random import Random

import kernel


HUGE = 2**301 + 37


def same(answer, wanted):
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == wanted, (answer, wanted)


def check(score, post, initial, k, capacity, frames):
    original = None if initial is None else initial.copy()
    state = None if initial is None else initial.copy()
    stream = kernel.make(score, post, initial, k, capacity)
    saved = []
    size = 0
    for items, changes in frames:
        before = changes.copy()
        size += len(items)
        if state is None:
            values = tuple(post(score(x)) for x in items)
        else:
            state.update(changes)
            values = tuple(post(score(x, state.__getitem__)) for x in items)
        if k is None:
            expected = values
        else:
            positions = sorted(range(len(items)), key=lambda j: (-values[j], j))
            expected = tuple(positions[:k])
        answer = stream.apply(items, changes)
        same(answer, expected)
        saved.append((answer, expected))
        assert initial == original and before == changes

        # Retained entries and the two directions of the dependency index.
        cache = stream._cache
        assert len(cache) <= capacity and len(cache._outputs) <= capacity
        if stream._keys is not None:
            assert capacity and len(stream._keys) <= capacity
            assert all(x in cache for x in stream._keys)
        for x, path in cache._paths.items():
            assert x in cache and all(x in cache._users[f] for f in path)
        for f, users in cache._users.items():
            assert all(f in cache._paths[x] for x in users)
    for answer, wanted in saved:
        same(answer, wanted)
    return size


def hand():
    def choose(x, read):
        if x < 0:
            return -1
        if x == 0:
            return 7
        return x + read("new" if read("switch") else "old")

    fields = {"old": 18, "new": 0, "switch": 0}
    full = kernel.make(choose, lambda x: x//10, fields, None, 6)
    top = kernel.make(choose, lambda x: x//10, fields, 4, 6)
    # A later change to the caller's original dictionary must be invisible.
    fields["old"] = -90
    items = (2, 1, 2, 0, -1, 4)
    saved = []
    for changes, expected, ranked in (
        ({}, (2, 1, 2, 0, -1, 2), (0, 2, 5, 1)),
        ({"new": 27}, (2, 1, 2, 0, -1, 2), (0, 2, 5, 1)),
        ({"switch": 1, "old": 0, "new": 9}, (1, 1, 1, 0, -1, 1), (0, 1, 2, 5)),
        ({"old": 77}, (1, 1, 1, 0, -1, 1), (0, 1, 2, 5)),
        ({"new": -12}, (-1, -2, -1, 0, -1, -1), (3, 0, 2, 4)),
    ):
        saved.extend(((full.apply(items, changes), expected), (top.apply(items, changes), ranked)))
    for answer, expected in saved:
        same(answer, expected)
    return len(saved) * len(items)


def watched(x, read):
    if x % 7 == 0:
        return x
    branch = ("left", "right", "middle")[(x + read("mode")) % 3]
    v = read(branch)
    if v % 2:
        v += read("bonus")
    if x & 1:
        v -= read(branch)
    return x + v


def plain(x):
    return x * (x-3)


def project(x):
    return (x//5) % 13 - 6


def random_cases(seed):
    rng = Random(seed)
    initial = {"mode": 0, "left": 4, "right": -5, "middle": HUGE, "bonus": -HUGE}
    pool = tuple(range(-17, 19)) + (-HUGE, HUGE, 0, 0, 1)
    total = 0
    for k in (None, 1, 3, 37):
        frames = []
        state = initial.copy()
        for i, n in enumerate((0, 11, 11, 11, 7, 31, 63, 17, 4, 0, 52, 16, 7, 1)):
            if i == 2:
                items = frames[-1][0]
            elif i == 3:
                items = frames[-1][0][::-1]
            else:
                items = tuple(rng.choice(pool) for _ in range(max(n, k or 0)))
            if i in (0, 4, 12):
                changes = {}
            elif i in (1, 8):
                changes = {"mode": state["mode"]}
            elif i in (5, 10):
                changes = {name: rng.choice(pool) for name in state}
            elif i in (2, 9):
                changes = {"mode": state["mode"]+1}
            else:
                changes = {rng.choice(tuple(state)): rng.choice(pool)}
            state.update(changes)
            frames.append((items, changes))
        bare = [(items, {}) for items, _ in frames]
        for cap in (0, 1, 13, 128):
            total += check(watched, project, initial, k, cap, frames)
            total += check(plain, project, None, k, cap, bare)
    return total


def sparse_scores():
    # Winners and losers on both sides of the cutoff, including a tie for first.
    rng = Random(2)
    rows = []
    for count in range(9):
        values = [0] * 128
        for j, position in enumerate(rng.sample(range(128), count)):
            values[position] = (HUGE, -1, HUGE, -HUGE, 5)[j % 5]
        rows.append((tuple(values), {}))
    rows.extend((((HUGE,) + (0,)*126 + (-HUGE,), {}),
                 ((HUGE,)*8 + (0,)*120, {}),
                 ((0,)*120 + (-HUGE,)*8, {})))
    total = 0
    for k in (2, 65, 119, 126, 128):
        total += check(int, int, None, k, 128, rows)

    # Sparse changes, a raw change hidden by projection, and a broad change.
    def level(key, read):
        if key == 18:
            return read("a")
        if key == 90:
            return read("b")
        return read("base")

    items = tuple(range(128))
    fields = {"a": HUGE, "b": -1, "base": 0}
    active = [(items, {}), (items, {"a": HUGE-1}), (items, {"b": HUGE+2}),
              (items, {"a": 0, "b": 0}), (items, {"base": 4}),
              (items[::-1], {}), (items, {"a": -HUGE, "b": HUGE, "base": -8})]
    for cap in (0, 1, 128):
        total += check(level, lambda x: x//2, fields, 119, cap, active)
    return total


def main():
    total = hand() + random_cases(1) + random_cases(2) + sparse_scores()
    empty_fields = (((1, -1, 1), {}), ((), {}), ((0, 9, 0, -8), {}))
    total += check(lambda x, read: x, project, {}, None, 1, empty_fields)
    assert total == 30627


if __name__ == "__main__":
    main()
