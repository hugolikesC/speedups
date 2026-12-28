"""Small, deterministic checks against rescoring every position."""

from itertools import product
from random import Random

import kernel


def _run(score, post, initial, k, capacity, frames, hand=None):
    state = None if initial is None else initial.copy()
    supplied = None if initial is None else initial.copy()
    engine = kernel.make(score, post, supplied, k, capacity)
    assert supplied == state
    if supplied:
        supplied.clear()  # Keeping the caller's dictionary would now fail.
    saved = []
    count = 0
    for step, (items, changes) in enumerate(frames):
        count += len(items)
        original = tuple(list(items))
        edits = changes.copy()
        if state is not None:
            state.update(edits)

        # This oracle executes both callbacks for every occurrence.
        traces = {}
        log = []

        def read(name):
            log.append(name)
            return state[name]

        scores = []
        for key in original:
            raw = score(key) if state is None else score(key, read)
            scores.append(post(raw))
            if log:
                traces[key] = set(log)
                log.clear()
        order = sorted(range(len(scores)), key=lambda i: (-scores[i], i))
        expected = tuple(scores) if k is None else tuple(order[:k])
        if hand is not None:
            assert expected == hand[step]
        got = engine.apply(items, changes)
        assert type(got) is tuple and all(type(i) is int for i in got)
        assert got == expected, (step, k, capacity, got, expected)
        assert items == original and changes == edits
        saved.append((items, original, changes, edits, got, expected))

        # Audit the metadata separately. Extra reverse edges are also errors.
        retained = set(list(dict.fromkeys(items))[:capacity])
        assert engine.fields == state and not engine.seen
        assert engine.values.keys() == retained
        assert len(engine.posts) <= capacity
        assert all(post(x) == y for x, y in engine.posts.items())
        deps = {x: names for x, names in traces.items() if x in retained}
        assert engine.dependencies == deps
        reverse = {}
        for x, names in deps.items():
            for name in names:
                reverse.setdefault(name, set()).add(x)
        assert engine.users == reverse
        if not capacity or len(items) > capacity:
            assert engine.frame is engine.answer is engine.places is None
            assert not engine.head
        else:
            assert engine.frame == items and engine.answer == expected
            if engine.head:
                size = len(engine.head)
                assert k <= size <= min(len(items), engine.width)
                assert engine.head == [(-scores[i], i) for i in order[:size]]
            if engine.places is not None:
                positions = {}
                for i, key in enumerate(items):
                    positions.setdefault(key, []).append(i)
                assert {x: list(p) for x, p in engine.places.items()} == positions

    for items, original, changes, edits, got, expected in saved:
        assert items == original and changes == edits and got == expected
    return count


def _hand():
    def score(x, read):
        if x == 2:
            mode = read("mode")
            return read(("a", "b")[mode]) + read("mode") - mode
        if x == -1:
            return read("c")
        return 14 if x == 5 else x

    items = (2, 5, -1, 2, 5, 0, -1, 2, 1, 3, 4, 2, 5, 6, 7, 8)
    state = {"mode": 0, "a": 14, "b": 14, "c": 14}
    edits = [{}, {"mode": 1}, {"a": 1000}, {"b": 13}, {"c": 12},
             {"b": 16}, {"b": 15, "c": 15}, {"b": 14}, {"b": 14}]
    top = [(0, 1, 2)] * 3 + [(1, 2, 4), (1, 4, 12), (0, 3, 7)] + [(0, 1, 2)] * 3
    frames = [(items, d) for d in edits]
    def post(x):
        return x // 2
    return (_run(score, post, state, 3, 16, frames, top)
            + _run(score, post, state, None, 16, frames))


def _switches():
    # Two first-read buckets can each add or drop the other while rescoring.
    def score(x, read):
        a, b = ("a", "b") if x % 2 else ("b", "a")
        return read(b) if read(a) else read("rest")

    initial = {"a": 0, "b": 0, "rest": 1, "idle": 1}
    items = tuple(range(22))
    changes = [{}, {"a": 1, "idle": 7}, {"b": 1}, {"a": 0, "b": 0},
               {"b": 2, "a": 2}, {"a": 0, "b": 0, "rest": 2}, {"rest": 3}]
    frames = [(items, d) for d in changes]
    frames += [(items[::-1], {"a": 2}), (items[1:], {"b": 1}),
               (items + (99, 99), {"a": 0}), (items, {"a": 2})]
    return sum(_run(score, abs, initial, k, cap, frames)
               for k in (3, None) for cap in (1, 22, 30))


def _boundaries():
    def score(key, read):
        return read(str(key))

    def identity(x):
        return x

    # Consume the entire reserve one position at a time, then replenish it.
    keys = tuple(range(144))
    state = {str(i): 0 for i in keys}
    frames = [(keys, {})]
    frames.extend((keys, {str(i): -1}) for i in range(16))
    frames.extend((keys, {str(i): 0}) for i in reversed(range(16)))
    frames += [(keys, {"0": 3}), (keys, {"0": 2}), (keys, {"99": 3}),
               (keys, {str(i): i % 5 for i in keys})]
    count = _run(score, identity, state, 3, len(keys), frames)

    # Equal values at the cutoff, interleaved occurrences and simultaneous edits.
    keys = (1, 2, 1, 0, 3, 1, 0, 1, 3, 3, 2, 1, 3, 2, 1, 0, 1)
    state = dict.fromkeys("0123", 0)
    frames = [(keys, dict(zip(state, vals))) for vals in product((-1, 0, 1), repeat=4)]
    for k in (1, 4):
        count += _run(score, identity, state, k, len(keys), frames)

    # The first occurrence alone can rule out a long run of losing ties.
    keys = (2,) * 32 + (0,) * 32 + (1,) * 32
    frames = [(keys, delta) for delta in
              ({}, {"1": -1}, {"1": 0}, {"2": -1}, {"2": 0}, {"1": 2, "0": 2})]
    count += _run(score, identity, state, 2, len(keys), frames)
    frames = [((), {}), ((4, -8, 4), {}), ((), {})]
    count += _run(lambda x, read: -x, identity, {}, None, 10**80, frames)
    return count


_BIG = 2**269 + 1


def _watched(key, read):
    if key % 7 == 0:
        return -key
    mode = "gate" + str(key % 3)
    if read(mode) % 2:
        v = read("lane" + str(key % 5))
        if v % 3:
            return v + key % 4 - read(mode)
        return read("price") * key
    return read("offset") + (key % 9) * read(mode)


def _plain(key):
    return key * (1 - key % 6)


def _post(raw):
    return raw // 3 if raw % 5 == 0 else raw % 7 - 3


def _random_frames(rng, initial, k):
    state = None if initial is None else initial.copy()
    pool = (*range(-8, 14), -_BIG, _BIG, 0, 0, 2)
    for size in (0, 5, 23, 31, 42, 17):
        items = tuple(rng.choices(pool, k=max(k or 0, size)))
        for phase in range(7):
            if phase == 2:
                items = tuple(list(items))
            elif phase == 3:
                items = tuple(rng.sample(items, len(items)))
            elif phase == 4:
                i = rng.randrange(len(items) + 1)
                items = items[:i] + (rng.choice(pool),) + items[i:]
            elif phase == 5:
                i = rng.randrange(len(items))
                items = items[:i] + items[i + 1:]
            delta = {}
            if state:
                name = rng.choice(tuple(state))
                if phase == 2:
                    delta[name] = state[name]
                elif phase == 6:
                    delta = {n: rng.choice(pool) for n in state}
                elif phase in (1, 3, 5):
                    delta[name] = rng.choice(pool)
                elif phase == 4:
                    delta["gate0"] = 1 - state["gate0"]
                state.update(delta)
            yield items, delta


def check():
    count = _hand() + _boundaries() + _switches()
    rng = Random(81011)
    fields = {"offset": -_BIG, "price": _BIG, "unused": -1}
    fields.update({f"gate{i}": i for i in range(3)})
    fields.update({f"lane{i}": 1 - i for i in range(5)})
    for score, initial in ((_watched, fields), (_plain, None)):
        for capacity in (0, 1, 7, 24, 64):
            for k in (None, 1, 4, 15):
                frames = _random_frames(rng, initial, k)
                count += _run(score, _post, initial, k, capacity, frames)
    assert count == 45_787


if __name__ == "__main__":
    check()
