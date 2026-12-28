"""Small direct comparisons with assertions on retained stream state."""

from random import Random

import kernel


def verify(score, post, initial, k, capacity, frames, expected=None):
    state = None if initial is None else initial.copy()
    supplied = None if state is None else state.copy()
    stream = kernel.make(score, post, supplied, k, capacity)
    assert supplied == state
    if supplied is not None:
        supplied.clear()  # Exercise ownership of the initial dictionary.

    history = []
    count = 0
    for step, (items, changes) in enumerate(frames):
        original = (tuple(list(items)), changes.copy())
        if state is None:
            values = tuple(post(score(x)) for x in items)
        else:
            state.update(changes)
            values = tuple(post(score(x, state.__getitem__)) for x in items)
        answer = values
        if k is not None:
            order = sorted(range(len(items)), key=lambda i: (-values[i], i))
            answer = tuple(order[:k])
        if expected is not None:
            assert expected[step] == answer
        got = stream.apply(items, changes)
        assert type(got) is tuple and all(type(v) is int for v in got)
        assert got == answer, (step, k, capacity, items, changes, got, answer)
        assert (items, changes) == original
        history.append((got, answer, items, changes, original))
        count += len(items)

        source = stream.sources
        assert source.fields == state
        assert len(source) <= capacity and len(source.post) <= capacity
        if capacity and len(items) <= capacity:
            assert stream.items == items and stream.reply == answer
            assert all(source.get(x) == v for x, v in zip(items, values))
        else:
            assert stream.items is stream.reply is stream.front is stream.places is None
        assert (stream.front is not None) == (stream.items is not None and k is not None)
        if stream.front is not None:
            front = stream.front
            ranked = [i - len(items) * values[i] for i in order]
            if front.cut is not None:
                ranked = [p for p in ranked if p <= front.cut]
            assert k <= len(front.keys) <= front.keep
            assert ranked == front.keys
        groups = {}
        users = {}
        for x, value in source.items():
            touched = set()

            def read(name):
                touched.add(name)
                return state[name]

            raw = score(x) if state is None else score(x, read)
            assert post(raw) == value
            if touched:
                deps = frozenset(touched)
                groups.setdefault(deps, set()).add(x)
                for name in touched:
                    users.setdefault(name, set()).add(deps)
        assert source.groups == groups and source.users == users
        assert all(post(raw) == value for raw, value in source.post.items())
    for got, answer, items, changes, original in history:
        assert got == answer and (items, changes) == original
    return count


def hand():
    def score(x, read):
        if x < 0:
            return 5
        route = read("choose")
        value = read("a" if route == 0 else "b")
        return x + value + read("choose") - route

    initial = {"choose": 0, "a": 4, "b": 8, "idle": 0}
    changes = ({}, {"b": -4, "idle": 7}, {"choose": 1}, {"a": 50}, {"b": 4})
    frames = [((2, 2, 5, -1, 0), change) for change in changes]
    count = 0
    for k, first, second in ((None, (3, 3, 4, 2, 2), (-1, -1, 0, 2, -2)),
                             (3, (2, 0, 1), (3, 2, 0))):
        count += verify(score, lambda z: z // 2, initial, k, 5, frames,
                        [first, first, second, second, first])
    frames = [((), {}), ((8,), {}), ((8, 8, 1), {}), ((), {})]
    count += verify(lambda x, read: -x, abs, {}, None, 1, frames)
    return count


def boundaries():
    def score(x, read):
        name = "p" + str(x)
        if x == 0 and read("switch"):
            name = "other"
        return read(name) + read(name)

    initial = {"p" + str(x): -x for x in range(128)}
    initial.update(switch=0, other=0, idle=0)
    items = tuple(range(128))
    frames = [(items, {}), (items, {"idle": 1}), (items, {"switch": 1}),
              (items, {"p0": 1 << 220}), (items, {"other": -(1 << 260)})]
    # Lose leaders one at a time until the reserve is exhausted.
    frames.extend((items, {"p" + str(x): -1000}) for x in range(1, 17))
    frames.extend((items, {"p" + str(x): -18}) for x in range(120, 128))
    # Insert, drop and swap tied positions, then change many positions at once.
    frames.extend([(items, {"switch": 0}), ((127,) + items[1:], {}),
                   ((1, 0) + items[2:], {}), (items[::-1], {})])
    repeated = (8,) * 73 + items[73:]
    frames.extend([(repeated, {}), (repeated, {"p8": 10}),
                   (repeated, {"p8": -1000}), (repeated, {"p8": -900}),
                   (repeated, {"p8": 0}), (repeated, initial.copy())])
    # A moved position can enter or leave a group invalidated in this edit.
    frames.extend([(items, initial.copy()),
                   ((0, 0) + items[2:], {"p0": -7, "p1": 11}),
                   ((1, 0) + items[2:], {"p0": 4, "p1": 10}),
                   (items, {"p0": -2, "p1": -2}),
                   (items[::-1], {"p0": 4, "p1": 10})])
    return sum(verify(score, lambda z: z, initial, k, 128, frames)
               for k in (1, 11, 128))


def plain(x):
    return x * (x % 5 - 2)


def watched(x, read):
    if x % 7 == 0:
        return plain(x)
    lane = str(x % 4)
    route = read("r" + lane)
    bank = "a" if route % 2 else "b"
    if route < 0 and read("shared") > x:
        lane = str((x + 1) % 4)
    return plain(x) + 2 * read(bank + lane) - read(bank + lane) + read("r" + str(x % 4))


def random_frames(seed, initial, k):
    rng = Random(seed)
    pool = tuple(range(-9, 10)) + (1 << 255, -(1 << 200), 1 << 155)
    state = {} if initial is None else initial.copy()
    items = ()
    for step in range(36):
        phase = step % 12
        if phase in (0, 6, 9):
            n = rng.randint(k or 0, 30) if phase != 9 else k or 0
            items = tuple(rng.choices(pool, k=n))
        elif phase in (3, 10) and items:
            i = rng.randrange(len(items))
            items = items[:i] + (rng.choice(pool),) + items[i + 1:]
        elif phase == 5:
            items = items[::-1]
        elif phase == 7:
            items = tuple(list(items))
        elif phase == 8:
            items = (rng.choice(pool),) * max(9, len(items))

        changes = {}
        if state:
            if phase in (0, 7, 9):
                changes = {f: rng.choice(pool) for f in state}
            elif phase in (1, 4, 11):
                changes["r" + str(rng.randrange(4))] = rng.choice(pool)
                changes["idle"] = step
            elif phase == 2:
                changes["idle"] = -step
                changes["shared"] = state["shared"]
            elif phase == 5:
                changes[rng.choice(tuple(state))] = rng.choice(pool)
            elif phase == 6:
                changes = state.copy()
            state.update(changes)
        yield items, changes


def main():
    count = hand() + boundaries()
    fields = {kind + str(i): i for kind in "rab" for i in range(4)}
    fields.update(idle=0, shared=-2)
    for seed in (19, 263):
        for score, initial in ((plain, None), (watched, fields)):
            for k in (None, 1, 6):
                for capacity in (0, 1, 9, 32, 1 << 140):
                    frames = random_frames(seed, initial, k)
                    count += verify(score, lambda z: z // 4, initial, k, capacity, frames)
    assert count < 80000
    return count


if __name__ == "__main__":
    main()
