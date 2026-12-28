"""Small direct comparisons for the online kernel."""

from itertools import product
from random import Random

import kernel


def compare(score, post, initial, k, capacity, frames, hand=None):
    supplied = None if initial is None else initial.copy()
    fields = None if initial is None else initial.copy()
    stream = kernel.make(score, post, supplied, k, capacity)
    assert supplied == initial
    # A stream must own the starting values even after its caller edits them.
    if supplied:
        supplied[next(iter(supplied))] += 12345
    snapshot = None if supplied is None else supplied.copy()
    saved = []
    total = 0
    for j, (items, changes) in enumerate(frames):
        total += len(items)
        item_copy = tuple(list(items))
        patch = changes.copy()
        if fields is None:
            values = tuple(post(score(i)) for i in items)
        else:
            fields.update(changes)
            values = tuple(post(score(i, fields.__getitem__)) for i in items)
        if k is None:
            want = values
        else:
            assert len(items) >= k
            want = tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])
        if hand is not None:
            assert want == hand[j]
        got = stream.apply(items, patch)
        assert supplied == snapshot and patch == changes and items == item_copy
        assert type(got) is tuple and all(type(i) is int for i in got)
        assert got == want, (j, k, capacity, items, changes, got, want)
        saved.append((got, want, patch, changes))
    assert all(got == want and patch == changes for got, want, patch, changes in saved)
    return total


def hand_checks():
    # Earlier ties enter the prefix, later ties miss, then two winners fall.
    row = [32, 39, 14, 32, 31, -1, 22, 0]
    frames = [(tuple(row), {})]
    for i, x in ((2, 35), (6, 39), (1, -10), (3, 29), (7, 65)):
        row[i] = x
        frames.append((tuple(row), {}))
    frames.append(frames[-1])
    expected = ((0, 1, 3), (0, 1, 2), (0, 1, 2), (0, 2, 3),
                (0, 2, 4), (7, 0, 2), (7, 0, 2))
    total = compare(lambda x: x, lambda x: x // 10, None, 3, 8, frames, expected)

    # A branch switch changes the dependency even when the byte stays equal.
    def choose(x, read):
        if x:
            return x
        return read("b" if read("branch") else "a")

    initial = {"a": 4, "b": 5, "branch": 0}
    items = (0, 6, 0, -1)
    frames = [(items, patch) for patch in
              ({}, {"branch": 1}, {"a": 100}, {"b": 8}, {"b": 8}, {"branch": 0})]
    expected = ((2, 3, 2, -1),) * 3 + ((4, 3, 4, -1),) * 2 + ((50, 3, 50, -1),)
    total += compare(choose, lambda x: x // 2, initial, None, 4, frames, expected)
    total += compare(choose, lambda x: x // 2, initial, 2, 4, frames,
                     ((1, 0),) * 3 + ((0, 2),) * 3)
    return total


def plain(x):
    return x * (x - 3) if x % 5 else -x


def watched(x, read):
    if x % 13 == 0:
        return -x
    group = x % 7
    route = read(f"flag{group}") + read("flip")
    column = "left" if route & 1 else "right"
    value = read(f"{column}{group}")
    if not value:
        return 0
    if value < 0:
        return x + value + read("bias") - read("flip")
    return plain(x) * value + read("bias") + read("bias")


def project(x):
    return x // 11 if x % 4 else 0


def generated(rng, initial, k):
    pool = tuple(range(-10, 13)) + (1 << 200, -(1 << 203))
    names = tuple(initial or ())
    frames = []
    items = ()
    for j in range(40):
        phase = j % 10
        if phase == 0:
            n = (0, 1, 8, 33)[j // 10]
            items = tuple(rng.choice(pool) for _ in range(max(n, k or 0)))
        elif phase in (1, 2, 3):
            items = tuple(rng.choice(pool) for _ in range(rng.randrange(9, 33)))
        elif phase == 4:
            items = tuple(reversed(items))
        elif phase in (6, 7):
            row = list(items)
            row[rng.randrange(len(row))] = rng.choice(pool)
            items = tuple(row)
        elif phase == 9:
            items = tuple(list(items))
        if not names or phase in (3, 8, 9):
            patch = {}
        elif phase in (1, 5):
            patch = {name: rng.choice(pool) for name in names}
        else:
            patch = {rng.choice(names): rng.choice(pool)}
        frames.append((items, patch))
    return frames


def randomized():
    rng = Random(1)
    initial = {"flip": 0, "bias": 3}
    for i in range(7):
        initial.update({f"flag{i}": i, f"left{i}": -i, f"right{i}": i + 1})
    total = 0
    for score, fields in ((plain, None), (lambda x, read: plain(x), {}), (watched, initial)):
        for k in (None, 1, 4, 8):
            frames = generated(rng, fields, k)
            for capacity in (0, 1, 7, 32, 48):
                total += compare(score, project, fields, k, capacity, frames)
    return total


def phases():
    rng = Random(2)
    initial = {str(i): rng.randrange(-10, 11) for i in range(112)}

    def score(x, read):
        return read(str(x))

    def post(v):
        return v // 3

    frames = []
    for _ in range(6):
        row = rng.sample(range(112), 96)
        frames.append((tuple(row), {str(i): rng.randrange(-20, 20) for i in row}))
    for j in range(21):
        if j % 3 == 0:
            i, t = rng.sample(range(96), 2)
            row[i], row[t] = row[t], row[i]
        if j % 3 == 1:
            row[j] = row[j - 1]
        keys = rng.sample(row, 1 + j % 4)
        patch = {str(i): rng.choice((-999, 0, 12, 999)) for i in keys}
        frames.append((tuple(row), patch))
    frames.extend([(frames[-1][0], {})] * 4)
    frames.append((tuple(row), {name: 0 for name in initial}))
    return sum(compare(score, post, initial, k, 96, frames)
               for k in (None, 1, 4, 24, 96))


def cutoff_changes():
    # Grow the prefix past its bound, then consume the reserve repeatedly.
    row = [0] * 12
    frames = [(tuple(row), {})]
    for i in range(12):
        row[i] = i + 1
        frames.append((tuple(row), {}))
    for i in range(11, -1, -1):
        row[i] = -1
        frames.append((tuple(row), {}))
    return sum(compare(lambda x: x, lambda x: x, None, k, 12, frames)
               for k in (1, 3, 7, 12))


def main():
    hand = hand_checks()
    small = [(items, {}) for items in product((-1, 0, 1), repeat=4)]
    ties = sum(compare(lambda x: x, lambda x: x, None, k, 4, small)
               for k in range(1, 5))
    random_items = randomized()
    mixed = phases()
    cutoffs = cutoff_changes()
    total = hand + ties + random_items + mixed + cutoffs
    assert total < 80000
    print("PASS", total, "items including", hand, "hand,", ties, "tie-grid,",
          random_items, "randomized,", mixed, "phase and", cutoffs, "cutoff items")


if __name__ == "__main__":
    main()
