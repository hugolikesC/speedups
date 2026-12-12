"""Replay both histories, then probe arbitrary pages and boundary conditions."""

from workload import cases, special


def _scalar(v):
    return (v is None or (type(v) is int and abs(v) <= 10**18)
            or (type(v) in (str, bytes) and len(v) <= 2048))


def _compare(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b, (a, b)


def _reference(state, count, compute, requests):
    memo, depths = {}, {}

    def read(i):
        assert type(i) is int and 0 <= i < len(state)
        return state[i]

    def solve(q):
        assert type(q) is int and 0 <= q < count
        if q not in memo:
            depths[q] = 1

            def ask(p):
                assert type(p) is int and 0 <= p < q
                answer = solve(p)
                depths[q] = max(depths[q], 1 + depths[p])
                return answer

            memo[q] = compute(q, read, ask)
            assert _scalar(memo[q]) and depths[q] <= 24
        return memo[q]

    result = tuple(map(solve, requests))
    return result, len(memo), max(depths.values(), default=0)


def _brute_strip(state, day):
    """Enumerate each possible meeting directly, without any bit packing."""
    size, need, length, preview, preferred = state[:5]
    opens, closes = state[45 + 2 * day:47 + 2 * day]
    eligible = [r for r in range(20) if state[5 + 2*r] >= size
                and (state[6 + 2*r] | need) == state[6 + 2*r]]
    choices, counts = [], []
    first, top = None, None
    for t in range(32):
        rooms = []
        if opens <= t and t + length <= closes:
            for r in eligible:
                if all(state[85 + 640*day + 20*u + r] <= preview
                       for u in range(t, t + length)):
                    rooms.append(r)
        best = preferred if preferred in rooms else min(rooms, default=None)
        if rooms and first is None:
            first, top = t, best
        counts.append(len(rooms))
        choices.append(best)
    return (sum(counts), first, top, *counts, *choices)


def _replay(seed):
    data = cases(seed)
    assert type(data) is dict and tuple(data) == ("room-search",)
    assert cases(seed) == data
    initial, count, compute, frames = data["room-search"]
    assert type(initial) is tuple and len(initial) == 12885 and all(map(_scalar, initial))
    assert type(count) is int and count == 16080
    assert type(frames) is list and len(frames) == 100
    engine = special(initial, count, compute)
    untouched = special(initial, count, compute)
    state, seen = list(initial), set()
    answers, expected_pages = [], []
    reached = demand = depth = 0
    for edits, requests in frames:
        assert type(edits) is dict and type(requests) is tuple and len(requests) <= 256
        for i, v in edits.items():
            assert type(i) is int and 0 <= i < len(state) and _scalar(v)
            state[i] = v
        expected, n, height = _reference(state, count, compute, requests)
        reached += n
        demand += len(requests)
        depth = max(depth, height)
        supplied = dict(reversed(edits.items()))
        actual = engine.apply(supplied, requests)
        assert supplied == edits
        supplied.clear()
        _compare(actual, expected)
        answers.append(actual)
        expected_pages.append(expected)
        if requests:
            day = (requests[0] - 20) // 803
            seen.add(day)
            assert all((q - 20) // 803 == day for q in requests)
            _compare(actual[:67], _brute_strip(state, day))
    assert demand == 8550 and reached <= 80000 and depth <= 6 and seen == set(range(20))
    # A hold removes twelve room-starts here. The late preference must take effect.
    for w in range(5):
        a, b = 8 * w, 40 + 12 * w
        held = frames[a + 1][0]
        assert len(held) == 48 and frames[a + 5] == (dict.fromkeys(held, 2), ())
        moved = {i + 3: 2 for i in held}
        assert frames[b + 2][0] == (dict.fromkeys(held, 0) | moved)
        assert answers[a][0] - answers[a + 1][0] == 12
        slot = ((min(held) - 85) % 640) // 20
        pref = frames[b + 11][0][4]
        assert answers[b + 10][35 + slot] < pref == answers[b + 11][35 + slot]

    # Check even dormant questions, interleaving two independent instances.
    for high in range(count, 0, -256):
        page = tuple(reversed(range(max(0, high - 256), high)))
        for obj, values in ((untouched, initial), (engine, state)):
            _compare(obj.apply({}, page), _reference(values, count, compute, page)[0])
    for actual, expected in zip(answers, expected_pages):
        _compare(actual, expected)
    print(f"seed {seed} passed, {demand} requests, {reached} reached pairs, depth {depth}")


def _edges():
    _, count, compute, _ = cases(1)["room-search"]
    state = [4, 1, 1, 0, 0] + [4, 1] * 20 + [0, 32] * 20 + [0] * 12800
    engine = special(tuple(state), count, compute)
    header = (820, 821, 822, *range(756, 820))
    mixed = (16079, 0, 20, 48, 52, 71, 692, 724, 755, 800, 822, 822, 823, 0)

    def step(changes, page=header):
        for i, value in changes.items():
            state[i] = value
        actual = engine.apply(changes, page)
        _compare(actual, _reference(state, count, compute, page)[0])
        if page == header:
            _compare(actual, _brute_strip(state, 0))
        return actual

    step({4: 19}, ())
    boundary = (723, 1495, 15980)
    mask = (1 << 20) - 1
    _compare(step({}, boundary), (mask,) * 3)
    cells = (724, 725, 12884)
    step(dict.fromkeys(cells, 2), ())
    _compare(step({}, boundary), (mask ^ (1 << 19), mask ^ 1, mask ^ (1 << 19)))
    step(dict.fromkeys(cells, 0), ())
    for length in range(1, 33):
        step({2: length})
    step({46: 0}, mixed)
    step({85: 1, 724: 2, 725: 2, 12884: 2}, ())
    step({46: 32, 4: 0})
    step({3: 1})
    step({4: None, 6: 0, 7: 3}, mixed)
    step({2: 3, 45: 29, 46: 32})
    step({i: 2 for i in range(85, 725)})
    step({45: 0, 46: 32, 2: 1}, (822,))
    step({}, mixed)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    _replay(1)
    _replay(2)
    _edges()
    print("Boundary and arbitrary-page checks passed")
