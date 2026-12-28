"""Differential tests for first-use composition and stable positional ranking."""

from random import Random

from candidate import run


def reference(score, post, k, payload):
    initial, frames = payload
    state = dict(initial)
    result = []
    for changes, items in frames:
        state.update(changes)
        values = []
        for x in items:
            y = score(x, state.__getitem__) if initial else score(x)
            values.append(post(y))
        if k:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            result.append(tuple(order[:k]))
        else:
            result.append(tuple(values))
    return tuple(result)


def compare(score, post, k, initial, frames, hand=None):
    payload = (initial, frames)
    expected = reference(score, post, k, payload)
    if hand is not None:
        assert expected == hand
    result = run(score, post, k, payload)
    assert type(result) is tuple and len(result) == len(frames)
    for i, (actual, wanted) in enumerate(zip(result, expected)):
        assert type(actual) is tuple and all(type(x) is int for x in actual)
        assert actual == wanted, (i, k, actual, wanted)
    return sum(len(items) for _, items in frames)


def identity(x):
    return x


def broad(x):
    return 5 * x - 8


def small(x):
    return x % 5


def transform(y):
    return 12 - abs(y // 7)


def watched(x, read):
    if x % 7 == 0:
        return x
    if read("mode") % 2:
        value = read("left") if read("pivot") < x else read("right")
        return value + 3 * x - read("mode")
    return read("base") + 2 * x + read("mode")


_FIELDS = (("mode", 0), ("left", -11), ("right", 11), ("base", 2), ("pivot", 1))
_BIG = 1 << 900


def hand_checks():
    count = 0
    for fn, initial in ((identity, ()), (watched, _FIELDS)):
        count += compare(fn, identity, 0, initial, (), ())
        count += compare(fn, identity, 0, initial, (((), ()),), ((),))
        count += compare(fn, identity, 1, initial, (((), (7,)),), ((0,),))
    count += compare(identity, identity, 2, (), (((), (4, 7, 4)),), ((1, 0),))
    count += compare(identity, small, 3, (), (((), (-1, 9, 12, 4)),), ((0, 1, 3),))

    def route(x, read):
        return x + read("a" if read("switch") else "b")

    # Changing the switch keeps the same values at first. Later edits must
    # invalidate the newly read field even if the earlier reply was reused.
    fields = (("switch", 0), ("a", 2), ("b", 2))
    items = (2, -2, 5) * 16
    frames = tuple((changes, items) for changes in (
        (), (("switch", 1),), (("b", 100),), (("a", -3),), (("a", -3),),
        (("switch", 0), ("b", -4)),
    ))
    before = (4, 0, 7) * 16
    expected = (before, before, before, (-1, -5, 2) * 16,
                (-1, -5, 2) * 16, (-2, -6, 1) * 16)
    count += compare(route, identity, 0, fields, frames, expected)
    count += compare(route, identity, 2, fields, frames, ((2, 5),) * len(frames))
    return count


def targeted():
    count = 0
    keys = tuple(range(160))
    misleading = tuple(0 if i % 80 < 16 else i for i in keys)
    frames = (((), keys), ((), keys), ((), keys[1:] + (-3,)),
              ((), keys[::-1]), ((), misleading), ((), (2, 1, 2) * 80),
              ((), (0,) * 159 + (_BIG,)), ((), (_BIG,) * 224),
              ((), (-_BIG, _BIG, 0, _BIG + 1, -1, 0) * 8))
    for k in (0, 1, 4, 48):
        count += compare(broad, identity, k, (), frames)
        count += compare(small, transform, k, (), frames)
    active = tuple(((), keys) if i == 0 else (change, keys[::-1])
                   for i, change in enumerate(((), (), (("mode", 1),),
                                              (("pivot", _BIG),), (("left", 90),),
                                              (("right", -_BIG),), (("mode", 0),))))
    count += compare(watched, transform, 6, _FIELDS, active)
    count += compare(watched, identity, 0, _FIELDS, active + (
        ((("mode", 1), ("pivot", 42)), ()), ((), (3, 3, 2)), ((), keys),
    ))
    return count


def randomized(seed):
    rng = Random(seed)
    total = 0
    extreme = (_BIG, -_BIG, 0, 1, -1, 7, 2, 3)
    for fn, initial in ((broad, ()), (watched, _FIELDS)):
        for k in (0, 1, 3, 19):
            for _ in range(3):
                state = dict(initial)
                frames = []
                for size in (0, 1, 11, 12, 24, 63, 64, 95, 96, 127, 128, 170):
                    n = max(size, k)
                    if rng.randrange(2):
                        xs = [rng.choice(extreme) for _ in range(n)]
                    else:
                        start = -(n // 3)
                        xs = list(range(start, start + n))
                    rng.shuffle(xs)
                    items = tuple(xs)
                    fields = tuple(name for name in state if rng.randrange(3) == 0)
                    changes = tuple((name, rng.randrange(-11, 12)) for name in fields)
                    state.update(changes)
                    frames.append((changes, items))
                    if initial and rng.randrange(2):
                        name = rng.choice(tuple(state))
                        new = rng.choice((state[name], rng.choice(extreme)))
                        frames.append((((name, new),), items))
                        state[name] = new
                total += compare(fn, transform, k, initial, tuple(frames))
    return total


if __name__ == "__main__":
    total = hand_checks() + targeted() + randomized(1) + randomized(2)
    print("PASS", total, "positions, both arities, stable ranks, ties,"
          " empty and changing frames, conditional reads and large integers")
