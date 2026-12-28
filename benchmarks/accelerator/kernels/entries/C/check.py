"""Small differential checks and cache invariants for kernel.make."""

from random import Random

from kernel import make


def _reference(score, post, state, items, k):
    if state is None:
        values = tuple(post(score(x)) for x in items)
    else:
        values = tuple(post(score(x, state.__getitem__)) for x in items)
    if k is None:
        return values
    return tuple(sorted(range(len(items)), key=lambda i: (-values[i], i))[:k])


def _bounds(stream, capacity):
    assert len(stream.live) <= capacity and len(stream.posts) <= capacity
    if stream.order is not None:
        assert len(stream.order) <= capacity
        assert set(stream.order).issubset(stream.live)
    if stream.first is not None:
        assert set(stream.first) == set(stream.order)
    if not capacity:
        assert stream.order is None


def _graph(stream, score, post, state):
    """Reconstruct the complete read set independently for each cached key."""
    graph = stream.watch
    assert all(post(raw) == result for raw, result in stream.posts.items())
    assert graph.state == state
    assert set(graph.links).issubset(stream.live)
    reverse = {field: set() for field in state}
    for key, answer in stream.live.items():
        names = set()

        def read(name):
            names.add(name)
            return state[name]

        assert answer == post(score(key, read))
        trail = graph.links.get(key, ())
        assert len(trail) == len(names)
        for name in names:
            reverse[name].add(key)
            assert graph.cells[name] in trail
    for name, cell in graph.cells.items():
        assert not cell.marked and cell.value == state[name]
        assert cell.users == reverse[name]


def _run(score, post, initial, frames, k, capacity, inspect_edges=False):
    state = None if initial is None else initial.copy()
    original = None if initial is None else initial.copy()
    stream = make(score, post, initial, k, capacity)
    pending = []
    total = 0
    for j, (items, changes) in enumerate(frames):
        snapshot = tuple(list(items)), changes.copy()
        if state is not None:
            state.update(changes)
        expected = _reference(score, post, state, items, k)
        answer = stream.apply(items, changes)
        assert type(answer) is tuple and all(type(x) is int for x in answer)
        assert answer == expected, (j, k, capacity, answer[:20], expected[:20])
        _bounds(stream, capacity)
        if inspect_edges:
            _graph(stream, score, post, state)
        assert initial == original and (items, changes) == snapshot
        pending.append((answer, expected, items, changes, snapshot))
        total += len(items)
    for answer, expected, items, changes, snapshot in pending:
        assert answer == expected and (items, changes) == snapshot
    return total


def _choose(x, read):
    if not x:
        return 5
    name = "b" if read("which") else "a"
    return x + read(name) + read(name)


def _hand():
    items = (1, 0, 1, 3, 2)
    fields = {"a": 4, "b": 4, "which": 0}
    for k, before, after in ((None, (4, 2, 4, 5, 5), (0, 2, 0, 1, 1)),
                             (3, (3, 4, 0), (1, 3, 4))):
        initial = fields.copy()
        processor = make(_choose, lambda x: x // 2, initial, k, 5)
        initial["a"] = -90
        saved = processor.apply(items, {})
        assert saved == before
        # Same answers, different dependencies. The old branch must detach.
        assert processor.apply(items, {"which": 1}) == before
        assert not processor.watch.cells["a"].users
        assert processor.watch.cells["b"].users == {1, 2, 3}
        assert processor.apply(items, {"a": 99}) == before
        assert processor.apply(items, {"b": 0}) == after
        assert saved == before
        _bounds(processor, 5)

    # A tie after the last winner is harmless. An earlier one displaces it.
    order = (0, 1, 2, 1, 3, 4, 0)
    initial = dict(zip("01234", (0, 7, 9, 2, 2)))
    rank = make(lambda x, read: read(str(x)), int, initial, 3, 7)
    assert rank.apply(order, {}) == (2, 1, 3)
    assert rank.apply(order, {"3": 7}) == (2, 1, 3)
    assert rank.apply(order, {"0": 7}) == (2, 0, 1)
    assert rank.apply(order, {"1": 1, "0": 1}) == (2, 4, 5)
    assert make(int, int, None, 4, 0).apply((5, -2, 5, 0), {}) == (0, 2, 3, 1)
    return 72


class _Branch:
    __hash__ = None

    def __call__(self, x, read):
        if x % 5 == 0:
            return x
        name = "left" if (x + read("selector")) % 2 else "right"
        y = x + read(name) + read(name)
        if y < read("limit"):
            y -= read("offset")
        return y + read("p" + str(x % 4))


def _plain(x):
    return (x + 9) // 3


def _post(x):
    return x // 7 if x % 3 else -x


def _fields():
    return {"left": 2, "right": -1, "selector": 0, "limit": 3, "offset": -5,
            "p0": 3, "p1": 1, "p2": 0, "p3": 4}


def _random_frames(rng, initial, minimum):
    names = tuple(initial) if initial else ()
    state = dict(initial or {})
    frames = []
    big = 1 << 173
    for j, length in enumerate((9, 9, 0, 23, 23, 16, 9, 13, 31, 9, 9)):
        length = max(length, minimum)
        if j in (1, 4, 10):
            items = frames[-1][0]
        elif j == 6:
            items = frames[0][0][::-1]
        elif j == 3:
            items = tuple(rng.choice((-big, 0, 7, big + 1)) for _ in range(length))
        else:
            items = tuple(rng.randrange(-25, 26) for _ in range(length))
        if j in (2, 4, 7):
            changes = {name: rng.randrange(-15, 16) for name in names}
        elif names and j:
            name = rng.choice(names)
            value = state[name] if j % 3 == 0 else rng.choice((-big, big, 0, 1, 2))
            changes = {name: value}
        else:
            changes = {}
        state.update(changes)
        frames.append((items, changes))
    return frames


def _alternating():
    tiny = (9, -3, 9, 8, 0, 1, 9, 3)
    return ((tiny, {}),
            (tuple(range(1000, 2200)), {}),
            (tiny, {"left": 12}),
            ((3, 2, 0, -7) * 325, {"right": 11}),
            (tiny, {"selector": 1}),
            (tuple(range(-210, 0)) + (-3, -3, 6, 6), {"offset": 144}),
            (tuple(range(24)) * 7, {"limit": 18}),
            (tiny, {"selector": 0, "offset": 0}),
            (tiny, {"p3": 17}))


def _scan_protection():
    fields = {"a": 1, "b": -2, "which": 0}
    fields.update({f"other{i}": 0 for i in range(40)})
    tiny = (1, 2, 1, 3)
    scan = tuple(range(100, 228)) + (102,)
    processor = make(_choose, int, fields, None, 4)
    prior = processor.apply(tiny, {})
    assert prior == (3, 4, 3, 5)
    assert processor.apply(scan, {}) == _reference(_choose, int, fields, scan, None)
    assert set(processor.live) == {1, 2, 3}
    _graph(processor, _choose, int, fields)
    # All subscriptions change at once. Also change the newly read field.
    changes = dict.fromkeys(fields, -4)
    changes["which"] = 1
    fields.update(changes)
    assert processor.apply(tiny, changes) == (-7, -6, -7, -5)
    _graph(processor, _choose, int, fields)
    assert prior == (3, 4, 3, 5)
    return 2 * len(tiny) + len(scan)


def _ties():
    items = (2, 12, 4, 17, 5, 11, -1, 8) * 12
    frames = ((items, {}), (items[::-1], {}), ((42,) * len(items), {}))
    total = 0
    for k in (1, 19, 31, 58, len(items)):
        for capacity in (0, 1, 5):
            total += _run(int, lambda x: x % 5, None, frames, k, capacity)
    # The top seven distinct keys truncate a tied score band. All three
    # higher positions are required even when they arrive at the end.
    many = tuple(range(80)) + tuple(range(12, 80)) * 5
    frames = ((many, {}), (many[::-1], {}))
    for capacity in (0, 1, 97, 512):
        total += _run(int, lambda x: 5 if x < 3 else 3 if x < 20 else -7,
                      None, frames, 7, capacity)
    return total


def main():
    total = _hand() + _scan_protection() + _ties()
    for seed in (1, 2):
        rng = Random(seed)
        for score, initial in ((_plain, None), (lambda x, read: _plain(x), {}),
                               (_Branch(), _fields())):
            for k in (None, 1, 4, 9):
                for capacity in (0, 1, 5, 17, 64):
                    frames = _random_frames(rng, initial, k or 0)
                    total += _run(score, _post, initial, frames, k, capacity,
                                  inspect_edges=bool(initial) and capacity == 5)

    for k in (None, 7):
        total += _run(_Branch(), _post, _fields(), _alternating(), k, 12, True)
        plain = [(items, {}) for items, _ in _alternating()]
        total += _run(_plain, _post, None, plain, k, 1)
    assert total < 40000


if __name__ == "__main__":
    main()
