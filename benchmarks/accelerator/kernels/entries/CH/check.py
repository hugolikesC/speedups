"""Small deterministic checks against fresh evaluation at every position."""

from random import Random
import kernel


def plain(x):
    if x % 5:
        return (x * x - 19) % 17 - 8
    return x * 31 - 2**131


def empty_watch(x, read):
    return -plain(x)


def watched(x, read):
    if x % 5 == 0:
        return x
    if (x + read("mode")) % 3 == 0:
        return x * read("a") + read("a")
    value = read("b")
    if value < 0:
        return read("c") + (x % 6)
    return value - x % 4


def post(y):
    return (y % 11) - 7 if y % 7 else 2**170 - y * y


def reference(score, end, fields, k, items):
    if fields is None:
        values = [end(score(x)) for x in items]
    else:
        values = [end(score(x, fields.__getitem__)) for x in items]
    if k is None:
        return tuple(values)
    order = sorted(range(len(items)), key=lambda i: (-values[i], i))
    return tuple(order[:k])


def inspect_storage(stream, capacity, fields):
    for store in (stream, stream.finish):
        assert len(store.table) <= capacity
        assert store.cold <= store.table.keys()
    assert stream.fields == fields
    if fields is None:
        assert not stream.reads and not stream.users
        return
    assert stream.reads.keys() == stream.table.keys()
    readers = {}
    for key, deps in stream.reads.items():
        assert len(deps) == len(set(deps))
        for field in deps:
            assert field in fields
            readers.setdefault(field, set()).add(key)
    assert stream.users == readers


def exercise(score, end, initial, k, capacity, frames, anchors=()):
    original = None if initial is None else list(initial.items())
    fields = None if initial is None else initial.copy()
    saved = []
    stream = kernel.make(score, end, initial, k, capacity)
    count = 0
    for number, (items, changes) in enumerate(frames):
        if fields is not None:
            fields.update(changes)
        expected = reference(score, end, fields, k, items)
        before = list(changes.items())
        answer = stream.apply(items, changes)
        assert type(answer) is tuple and all(type(x) is int for x in answer)
        assert answer == expected, (number, k, capacity, items, changes, expected, answer)
        saved.append((answer, expected, changes, before))
        inspect_storage(stream, capacity, fields)
        if anchors:
            assert set(anchors) <= stream.finish.table.keys()
            assert stream.finish.cold.isdisjoint(anchors)
        count += len(items)
    if initial is not None:
        assert list(initial.items()) == original
    for answer, expected, changes, before in saved:
        assert answer == expected and list(changes.items()) == before
    return count


def hand():
    def score(key, read):
        if key == 0:
            return -2
        return key + read("right" if read("flip") else "left")

    def square(y):
        return y * y - 3

    settings = {"left": 2, "right": -4, "flip": 0}
    items = (0, 1, 1, -2, 0)
    full = kernel.make(score, square, settings, None, 4)
    top = kernel.make(score, square, settings, 3, 4)
    before = full.apply(items, {})
    assert before == (1, 6, 6, -3, 1)
    assert top.apply(items, {}) == (1, 2, 0)
    assert full.apply(items, {"flip": 1}) == (1, 6, 6, 33, 1)
    assert top.apply(items, {"flip": 1, "left": 2}) == (3, 1, 2)
    assert full.apply((), {"right": 0}) == ()
    assert full.apply(items, {}) == (1, -2, -2, 1, 1)
    assert before == (1, 6, 6, -3, 1)
    assert settings == {"left": 2, "right": -4, "flip": 0}
    return 25


def randomized(seed, initial, k):
    rng = Random(seed)
    state = {} if initial is None else initial.copy()
    keys = list(range(-9, 10)) + [2**163, -(2**159), 2**61 - 1]
    previous = ()
    for i in range(24):
        changes = {}
        if state:
            field = rng.choice(tuple(state))
            if i % 5 == 1:
                changes[field] = state[field]
            elif i % 5 == 2:
                changes = {name: rng.choice(keys) for name in state}
            elif i % 5 == 3:
                changes[field] = rng.choice(keys)
            elif i % 5 == 4:
                changes["mode"] = state["mode"] + 1
            state.update(changes)
        if i % 6 == 1:
            items = tuple(reversed(previous))
        elif i % 6 == 2:
            items = (rng.choice(keys),) * (k or 1)
        elif i % 6 == 3:
            items = tuple(rng.sample(range(-1000, 1000), 41))
        elif i % 6 == 4:
            items = previous[1:] + previous[:1]
        elif i % 6 == 5:
            items = tuple(rng.choices(keys, k=k or 0))
        else:
            items = tuple(rng.choices(keys, k=rng.randint(k or 0, 37)))
        yield items, changes
        previous = items


def sweeps(anchors):
    # No two source keys agree. The low digits are the post inputs.
    yield anchors, {}
    for i in range(1, 21):
        row = list(range(100 * i, 100 * i + 49))
        if i % 3 == 0:
            row[-1] = row[-2]
        yield tuple((100 * i + j) * 100000 + x for j, x in enumerate(row)), {}
    yield tuple(100000 + x for x in reversed(anchors)), {}


def changing_density():
    for i in range(20):
        if i in (0, 1, 10, 11):
            row = list(range(67))
        elif i % 3:
            row = [400 + j % 5 for j in range(67)]
        else:
            row = list(range(i * 100, i * 100 + 67))
        yield tuple((1000 * i + j) * 100000 + x for j, x in enumerate(row)), {}


def main():
    count = hand()
    setup = {"mode": 0, "a": 2**130, "b": 1, "c": -7}
    for score, initial in ((plain, None), (empty_watch, {}), (watched, setup)):
        for k in (None, 1, 3, 6):
            for capacity in (0, 1, 3, 8, 33, 2**100):
                frames = randomized(17 + capacity + (k or 0), initial, k)
                count += exercise(score, post, initial, k, capacity, frames)
    anchors = (7, 13, 19)

    def decode(x):
        return x % 100000

    for k in (None, 3):
        for capacity in (8, 17):
            count += exercise(decode, post, None, k, capacity, sweeps(anchors), anchors)
        for capacity in (0, 1, 9, 100):
            count += exercise(decode, post, None, k, capacity, changing_density())
    assert count < 80000
    return count


if __name__ == "__main__":
    main()
