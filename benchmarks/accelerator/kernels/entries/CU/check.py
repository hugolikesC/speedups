"""Small differential checks of ordered maps and stable position rankings."""

from itertools import product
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


def check(score, post, initial, k, capacity, frames, hand=None):
    fields = None if initial is None else initial.copy()
    supplied = None if initial is None else initial.copy()
    engine = kernel.make(score, post, supplied, k, capacity)
    assert supplied == initial
    # A caller can edit its dictionary once construction has finished.
    if supplied is not None:
        supplied.clear()
    saved = []
    total = 0
    for step, (items, changes) in enumerate(frames):
        original = tuple(list(items)), changes.copy()
        if fields is not None:
            fields.update(changes)
        want = direct(score, post, fields, k, items)
        if hand is not None:
            assert want == hand[step]
        got = engine.apply(items, changes)
        assert (items, changes) == original
        assert type(got) is tuple and all(type(v) is int for v in got)
        if got != want:
            raise AssertionError((step, k, capacity, items, changes, got, want))
        saved.append((got, want))
        total += len(items)
    assert all(got == want for got, want in saved)
    return total


def band(value):
    return value // 10


def demo(x, read):
    if x == 0:
        return read("b") if read("switch") else read("a")
    if x == 1:
        return read("c")
    if x == 2:
        return read("d")
    if x == 3:
        return read("e")
    return x


def hand_checks():
    fields = dict(switch=0, a=103, b=109, c=121, d=70, e=56)
    items = (0, 1, 2, 3, 0, -10)
    edits = ({}, {"switch": 1}, {"a": -100, "e": 63},
             {"b": 120, "c": 129}, {"e": 79}, {"e": 88}, {"b": -3, "e": 100})
    frames = tuple((items, delta) for delta in edits)
    ranks = ((1, 0, 4, 2), (1, 0, 4, 2), (1, 0, 4, 2), (0, 1, 4, 2),
             (0, 1, 4, 2), (0, 1, 4, 3), (1, 3, 2, 0))
    total = 0
    for cap in (0, 1, 5, 6, 10):
        total += check(demo, band, fields, 4, cap, frames, ranks)
        total += check(demo, band, fields, None, cap, frames)
    plain = (((), {}), ((-1, 0, 3, 3), {}), ((), {}))
    total += check(abs, band, None, None, 4, plain, ((), (0, 0, 0, 0), ()))
    return total


def swap(x, read):
    lane = "left" if (x + read("switch")) % 2 else "right"
    return read(lane) + read(lane) + x


def migrations():
    # Swap two live read sets on a frame whose scores stay equal, then
    # separate the branches. Compare equal ordered values at different keys.
    fields = {"switch": 0, "left": 7, "right": 7}
    rows = (1, 2, 1, 3, 7, 6)
    frames = [(rows, {}), (rows, {"switch": 1}), (rows, {"right": 15}),
              (tuple(reversed(rows)), {"left": 15, "switch": 0}),
              (rows, {"switch": 1, "right": 5, "left": 10}), (rows, {})]
    total = 0
    for k in (None, 1, 3, 6):
        total += check(swap, band, fields, k, 9, frames)
        equal = [((3, 0, 2, 1, 3, 2), {}), ((0, 1, 3, 2, 2, 3), {}),
                 ((0, 1, 3, 2, 2, 3), {"left": 999})]
        total += check(swap, band, fields, k, 8, equal)
    return total


def item_edits():
    # Every possible middle triple with fixed endpoints. Changing 0 to 9
    # affects the input but leaves the final band unchanged.
    frames = [((0, a, b, c, -10), {})
              for a, b, c in product((-11, -10, 0, 9, 11), repeat=3)]
    return sum(check(lambda x: x, band, None, k, 5, frames)
               for k in (1, 2, 3, 4, 5))


def watched(x, read):
    if not x % 7:
        return -x
    name = "v" + str(x % 9)
    a = read(name)
    if (x ^ a) & 1:
        return x * read("v71") + read(name)
    return a - x + read("v" + str((x + a) % 72))


def plain(x):
    return (x * x - x) // 7


def no_fields(x, read):
    return x - 3


def project(value):
    return value // 13 if value % 5 else -value


def generated(rng, names, k):
    big = 1 << 521
    keys = (-big, 3, -2, big + 1, 1, 0) + tuple(range(-10, 10))
    current = {name: rng.randrange(-4, 5) for name in names}
    initial = current.copy()
    frames = []
    for step in range(32):
        mode = step % 8
        if not mode or mode == 5:
            length = rng.randrange(k or 0, 35)
            items = tuple(rng.choice(keys) for _ in range(length))
        elif mode == 3:
            items = tuple(reversed(items))
        elif mode == 4:
            items = () if k is None else (rng.choice(keys),) * k
        elif mode == 7:
            items = tuple(list(items))
        if not names or mode in (0, 7):
            changes = {}
        elif mode == 1:
            name = rng.choice(names)
            changes = {name: current[name]}
        elif mode == 5:
            changes = {n: rng.randrange(-10, 11) for n in names}
        else:
            changes = {rng.choice(names[:9]): rng.choice(keys), names[-1]: rng.choice(keys)}
        current.update(changes)
        frames.append((items, changes))
    return initial, frames


def randomized():
    total = 0
    names = tuple("v" + str(i) for i in range(72))
    for seed in (1, 2):
        rng = Random(seed)
        for score in (plain, no_fields, watched):
            for k in (None, 1, 3, 8):
                initial, frames = generated(rng, names if score is watched else (), k)
                if score is plain:
                    initial = None
                for cap in (0, 1, 7, 16, 40):
                    total += check(score, project, initial, k, cap, frames)
    return total


def grouped(x, read):
    return 100 * x + read(str(x % 16))


def phases():
    fields = {str(i): 0 for i in range(16)}
    frames = [(tuple(range(128 * j, 128 * (j + 1))) * 2, {}) for j in reversed(range(6))]
    items = frames[-1][0]
    for change in ({"0": 1}, {"0": 10}, {"15": -100}, {"0": 2200}):
        frames.append((items, change))
    for i in range(8):
        frames.append((items if i % 2 else tuple(list(items)), {} if i % 2 else {"0": 2200}))
    return sum(check(grouped, band, fields, k, 256, frames) for k in (None, 8))


if __name__ == "__main__":
    counts = hand_checks(), migrations(), item_edits(), randomized(), phases()
    assert sum(counts) < 80000
    print("items in hand, migration, edit, random and phase tests", counts)
    print("PASS", sum(counts), "items")
