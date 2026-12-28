"""Small deterministic checks against fresh scoring and full position sorting."""

from random import Random

import kernel


_BIG = 1 << 173


def _exercise(score, post, initial, k, capacity, frames, hand=None):
    fields = None if initial is None else initial.copy()
    owned = None if initial is None else initial.copy()
    stream = kernel.make(score, post, owned, k, capacity)
    assert owned == fields
    if owned:
        owned.clear()  # Private state must survive changes to the caller's dict.
    saved = []
    count = 0
    for step, (items, changes) in enumerate(frames):
        before = tuple(changes.items())
        keys = tuple(list(items))
        if fields is None:
            projected = tuple(post(score(x)) for x in keys)
        else:
            fields.update(changes)
            projected = tuple(post(score(x, fields.__getitem__)) for x in keys)
        if k is None:
            wanted = projected
        else:
            order = sorted(range(len(keys)), key=lambda i: (-projected[i], i))
            wanted = tuple(order[:k])
        if hand is not None:
            assert wanted == hand[step]

        actual = stream.apply(items, changes)
        assert type(actual) is tuple and all(type(x) is int for x in actual)
        assert actual == wanted, (step, k, capacity, actual, wanted)
        assert tuple(changes.items()) == before and items == keys
        saved.append((actual, wanted, changes, before))
        count += len(items)

        # Also check the spare positions beyond k and the private cache bounds.
        assert len(stream._values) <= capacity and len(stream._memo) <= capacity
        if fields is not None:
            assert stream._values.keys() == stream._reads.keys()
            for name, users in stream._users.items():
                assert users == {x for x, deps in stream._reads.items() if name in deps}
        if stream._items is not None:
            assert 0 < capacity and len(stream._items) <= capacity
            assert stream._items == keys and stream._groups.keys() <= stream._values.keys()
        else:
            assert stream._answer is stream._groups is stream._prefix is None
        prefix = stream._prefix
        if prefix is not None:
            assert k <= len(prefix) <= stream._width
            assert prefix == [(-projected[i], i) for i in order[:len(prefix)]]
    assert all(a == w and tuple(c.items()) == b for a, w, c, b in saved)
    return count


def _hand():
    def score(x, read):
        if x == 0:
            return read("right") if read("route") else read("left")
        if x == 1:
            return read("half") + read("half")
        return 20

    def post(raw):
        return int(raw >= 20)

    initial = dict(route=0, left=19, right=18, half=10)
    items = (0, 1, 2, 0, 1)
    edits = ({}, {"route": 1}, {"left": 50, "right": 19},
             {"right": 20, "half": 9}, {"right": 19}, {"route": 0})
    frames = [(items, change) for change in edits]
    maps = ((0, 1, 1, 0, 1),) * 3 + ((1, 0, 1, 1, 0), (0, 0, 1, 0, 0),
                                     (1, 0, 1, 1, 0))
    ranks = ((1, 2, 4),) * 3 + ((0, 2, 3), (2, 0, 1), (0, 2, 3))
    return (_exercise(score, post, initial, None, 5, frames, maps) +
            _exercise(score, post, initial, 3, 5, frames, ranks))


def _boundaries():
    def score(x, read):
        return read(str(x))

    def post(v):
        return v // 16

    initial = {str(i): 16 * (48 - i) for i in range(48)}
    rows = tuple(range(48))
    frames = [(rows, {})]
    # Many changed raw scores, all in their old tiers. Then demote five
    # leaders one by one to exhaust four spares and force a fresh selection.
    for bump in (1, 6, 15):
        frames.append((rows, {j: v + bump for j, v in initial.items()}))
    for i in range(5):
        frames.append((rows, {str(i): -_BIG}))
    frames.extend((rows, edit) for edit in (
        {"47": _BIG}, {"3": _BIG}, {"3": -1}, {"12": 1},
        {str(i): 0 for i in range(48)}, {"13": 16}, {"13": 1}))
    ties = tuple(i % 15 for i in range(60))
    frames.extend((ties, edit) for edit in (
        {}, {"9": 16}, {"0": 32}, {"0": 0, "9": 0}, {"1": -1},
        {"1": 0, "2": 48}, {"2": -1, "3": -1, "4": -1, "5": -1},
        {"1": 32, "9": 32, "10": 32, "11": 32, "12": 32}))
    many = tuple(i % 48 for i in range(350))
    heap_frames = [(many, edit) for edit in ({}, {"18": _BIG}, {"18": 1})]
    return (_exercise(score, post, initial, 4, 60, frames) +
            _exercise(score, post, initial, 1, 350, heap_frames))


def _plain(x):
    return 3 * x - (x % 5)


def _watch(x, read):
    if x % 7 == 0:
        return x
    field = "s" + str(x % 11)
    if (read("gate") + x) % 3 == 0:
        return read(field) * 2 + read(field) + read("bias")
    if read("selector") < x % 4:
        return x - read("bias")
    return read(field) + x


def _project(v):
    return (v + 17) // 32


def _random_frames(rng, initial, k):
    pool = tuple(range(-18, 18)) + (_BIG, -_BIG, _BIG + 1)
    state = None if initial is None else initial.copy()
    rows = ()
    frames = []
    minimum = k or 0
    for j in range(36):
        if j % 6 == 0:
            n = (minimum, 49, 16, 37, 48, rng.randint(minimum, 46))[j // 6]
            rows = tuple(rng.choice(pool) for _ in range(n))
        elif j % 6 == 2:
            rows = tuple(list(rows))  # new object, same position sequence
        elif j % 6 == 5:
            shuffled = list(rows)
            rng.shuffle(shuffled)
            rows = tuple(shuffled)
        edit = {}
        if state is not None:
            field = "s" + str(rng.randrange(11))
            if j % 9 == 0:
                edit = {f: rng.randint(-80, 80) for f in state}
            elif j % 9 == 1:
                edit = {field: state[field], "gate": state["gate"]}
            elif j % 9 in (2, 4, 6):
                edit = {field: state[field] + rng.choice((1, 2, 55, -90))}
            elif j % 9 == 3:
                edit = {"gate": state["gate"] + 1, "bias": rng.choice((_BIG, -_BIG))}
            elif j % 9 == 5:
                edit = {"selector": rng.randrange(5), "bias": rng.randrange(-50, 50)}
            state.update(edit)
        frames.append((rows, edit))
    return frames


def _sparse(rng):
    def watch(x, read):
        return read(str(x))

    total = 0
    for n, keys, k in ((34, 34, 1), (53, 17, 6), (70, 52, 19)):
        initial = {str(i): rng.randrange(100) for i in range(keys)}
        rows = list(range(keys)) + [rng.randrange(keys) for _ in range(n - keys)]
        rng.shuffle(rows)
        rows = tuple(rows)
        frames = []
        for _ in range(56):
            change = {str(rng.randrange(keys)): rng.randrange(-25, 150)
                      for _ in range(rng.choice((1, 1, 2, 4)))}
            frames.append((rows, change))
        total += _exercise(watch, _project, initial, k, n, frames)
    return total


def main():
    rng = Random(4172)
    count = _hand() + _boundaries() + _sparse(rng)
    fields = {f"s{i}": i * 5 for i in range(11)}
    fields.update(gate=0, bias=1, selector=2)
    for score, initial in ((_plain, None), (_watch, fields)):
        for k in (None, 1, 5, 13):
            frames = _random_frames(rng, initial, k)
            for cap in (0, 1, 16, 48, _BIG):
                count += _exercise(score, _project, initial, k, cap, frames)
    no_fields = [((), {}), ((1, 0, 1, 3, 2), {}), ((), {})]
    count += _exercise(lambda x, read: -x, _project, {}, None, 3, no_fields)
    assert count < 80000
    return count


if __name__ == "__main__":
    main()
