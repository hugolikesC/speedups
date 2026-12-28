"""Direct comparisons for all four reply modes and both cache tiers."""

from random import Random

import kernel


def _direct(score, post, fields, k, items):
    if fields is None:
        final = tuple(post(score(x)) for x in items)
    else:
        final = tuple(post(score(x, fields.__getitem__)) for x in items)
    if k is None:
        return final
    order = sorted(range(len(items)), key=lambda i: (-final[i], i))
    return tuple(order[:k])


def _same(answer, expected):
    assert type(answer) is tuple and all(type(x) is int for x in answer)
    assert answer == expected, (answer, expected)


def _bounds(engine, capacity):
    assert len(engine.memo) <= capacity
    if engine.readers is not None:
        assert all(keys.issubset(engine.memo) for keys in engine.readers.values())
    if engine.previous is not None:
        assert len(engine.previous) <= capacity
        assert set(engine.previous) == set(engine.memo)
    else:
        assert engine.reply is None
    stage = engine.post
    assert len(stage.table) <= capacity
    if stage.vector is not None:
        raw, mapped = stage.vector
        assert len(raw) == len(mapped) <= capacity and not stage.table
    if not capacity:
        assert engine.readers is None and engine.previous is None


def _run(score, post, initial, k, cap, frames, saved):
    original = None if initial is None else initial.copy()
    fields = None if initial is None else initial.copy()
    engine = kernel.make(score, post, original, k, cap)
    assert original == initial
    if original:
        # Subsequent changes to the caller's dictionary must be isolated.
        original[next(iter(original))] += 997
    private_check = None if original is None else original.copy()
    history = []
    total = 0
    for items, updates in frames:
        inputs = tuple(list(items)), updates.copy()
        if fields is not None:
            fields.update(updates)
        want = _direct(score, post, fields, k, items)
        reply = engine.apply(items, updates)
        _same(reply, want)
        _bounds(engine, cap)
        assert (items, updates) == inputs and original == private_check
        history.append((items, updates, inputs, reply, want))
        total += len(items)
    saved.extend(history)
    return total


def _hand(saved):
    def score(x, read):
        return x + read("high" if read("switch") else "low")

    def post(x):
        return x // 3

    initial = {"low": 1, "switch": 0, "high": 10}
    items = (4, 1, 4, -1)
    frames = ((items, {}), (items, {"switch": 1, "high": 8}),
              (items, {"low": -2}), (items, {"high": 8}),
              (items, {"switch": 0}), (items, {"low": 5}))
    count = _run(score, post, initial, None, 4, frames, saved)
    assert [r for _, _, _, r, _ in saved[-6:]] == [
        (1, 0, 1, 0), (4, 3, 4, 2), (4, 3, 4, 2),
        (4, 3, 4, 2), (0, -1, 0, -1), (3, 2, 3, 1)]
    count += _run(score, post, initial, 3, 4, frames, saved)
    assert saved[-1][3] == (0, 2, 1)
    return count


def _watch(x, read):
    if x % 5 == 0:
        return x
    if x % 5 == 1:
        return read("left") - read("right") + x
    side = "left" if (read("switch") + x) % 2 else "right"
    chosen = read(side)
    if chosen < 0:
        chosen += read("offset") + read(side)
    return chosen * (x % 11) + read("switch")


def _post(x):
    return (x // 3) % 9 - 4


def _large(x):
    return x * (2**96 + 1) - 2**150


def _phases(saved):
    # Nearly complete replacements, isolated edits, permutations and idle frames.
    a, b, c = (tuple(range(i, i + 96)) for i in (0, 96, 192))
    changed = c[:17] + (-9,) + c[18:]
    shuffled = changed[1::2] + changed[::2]
    repeated = shuffled[:-3] + (changed[0],) * 3
    data = (a, b, c, changed, shuffled, repeated, repeated, repeated, repeated)
    plain = tuple((xs, {}) for xs in data)
    initial = {"left": 5, "right": -4, "switch": 1, "offset": 9, "unused": 7}
    edits = ({}, {"left": -7}, {"offset": 3}, {"switch": 6}, {"right": 1},
             {"offset": -3}, {"unused": 8}, {"unused": 8}, {"left": 25})
    total = 0
    for k in (None, 3):
        for score in (lambda x: x % 4, lambda x: x % 96, _large):
            total += _run(score, _post, None, k, 96, plain, saved)
        total += _run(_watch, _large, initial, k, 96, tuple(zip(data, edits)), saved)
        # Identical keys with a rearranged order of raw scores and a cap
        # smaller than the number of distinct inputs to both stages.
        total += _run(_large, _large, None, k, 13, plain, saved)
    return total


def _random_frames(rng, initial, k):
    fields = None if initial is None else initial.copy()
    items = ()
    for i in range(24):
        if i % 6 in (0, 1, 5):
            n = max(k or 0, rng.choice((0, 1, 3, 9, 16, 24, 25, 35, 50, 71)))
            if i == 0 and k is None:
                n = 0
            source = range(-6, 7) if i % 2 else range(-100, 101)
            items = tuple(rng.choice(source) for _ in range(n))
            if n and i % 3 == 0:
                items = ((-1) ** i * (2**164 + i),) + items[1:]
        elif i % 6 == 4:
            items = items[::-1]
        changes = {}
        if fields and i % 6 != 3:
            names = tuple(fields)
            if i % 6 == 1:
                changes = {key: rng.randint(-8, 8) for key in names}
            elif i % 6 == 2:
                key = rng.choice(names)
                changes[key] = fields[key] + 1
            elif i % 6 == 4:
                key = rng.choice(names)
                changes[key] = fields[key]
            else:
                changes["offset"] = rng.choice((-2**140, -1, 0, 2**141))
            fields.update(changes)
        yield items, changes


def main():
    saved = []
    total = _hand(saved) + _phases(saved)
    initial = {"switch": 0, "left": 0, "right": -4, "offset": 2, "unused": 0}
    modes = ((None, _large, _post), (None, lambda x: x % 7, _large),
             ({}, lambda x, read: x % 13, _post), (initial, _watch, _large))
    for seed in (1, 2):
        rng = Random(seed)
        for fields, score, post in modes:
            for k in (None, 1, 4):
                frames = tuple(_random_frames(rng, fields, k))
                for cap in (0, 1, 7, 64, 128):
                    total += _run(score, post, fields, k, cap, frames, saved)
    for items, changes, inputs, answer, expected in saved:
        assert (items, changes) == inputs
        _same(answer, expected)
    assert total < 80_000
    print("frames", len(saved), "input items", total, "saved replies and bounds passed")


if __name__ == "__main__":
    main()
