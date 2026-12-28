"""Run the independent route walk, ranking oracle and shape checks."""

import re
from bisect import insort
from itertools import product

import workload as w


def _int(value):
    return type(value) is int and abs(value) < 2**63


def _small(data):
    text = repr(data)
    assert text.isascii() and len(text) <= 2**20


def _pairs(pairs, bounds):
    assert type(pairs) is tuple
    seen = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        key, value = pair
        assert type(key) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", key)
        assert key in bounds and key not in seen
        seen.add(key)
        low, high = bounds[key]
        assert _int(value) and low <= value <= high


def _shape(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and 1 <= len(initial) <= 128
    n = dict(initial)["stops"]
    assert _int(n) and 3 <= n <= 31
    bounds = {"stops": (n, n)}
    for i in range(n):
        bounds[f"limit_{i}"] = (0, 4)
        bounds[f"run_{i}"] = (1, 12)
        bounds[f"wait_{i}"] = (0, 36)
        bounds[f"dock_{i}"] = (0, 60)
    _pairs(initial, bounds)
    assert len(initial) == len(bounds)
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    tickets = []
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        _pairs(changes, bounds)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert w.k() <= len(items)
        for item in items:
            assert _int(item) and 0 <= item < 2**21
            assert (item & 31) < n and ((item >> 5) & 31) < n
        tickets.extend(items)
    assert 1024 <= len(tickets) <= 24000
    _small(payload)
    return len(tickets), len(set(tickets)), len({item % 4096 for item in tickets})


def _walk(item, state):
    """Walk both directions from the origin without pruning or prefix sums."""
    budget, code = divmod(item, 4096)
    profile, remainder = divmod(code, 1024)
    origin, target = divmod(remainder, 32)
    cars = profile + 1
    possible = []
    for step in (1, -1):
        here = origin
        elapsed = 0
        while here != target:
            there = (here + step) % state["stops"]
            i = here if step > 0 else there
            if state[f"limit_{i}"] < cars:
                break
            elapsed += max(1, profile) * state[f"run_{i}"] + state[f"wait_{i}"]
            here = there
        else:
            possible.append(elapsed)
    if not possible:
        return -2298
    return budget - state[f"dock_{target}"] - min(possible)


def _budget_bound(items, grades):
    """Count provable rejections using all earlier directly computed grades."""
    leaders = []
    rejected = 0
    for item, grade in zip(items, grades):
        ceiling = (item // 4096) // 5
        assert grade <= ceiling
        if len(leaders) == w.k() and ceiling <= leaders[0]:
            rejected += 1
        insort(leaders, grade)
        if len(leaders) > w.k():
            leaders.pop(0)
    return rejected


def _verify(payload, hand=None):
    before = repr(payload)
    initial, frames = payload
    state = dict(initial)
    expected = []
    rejected = 0
    for t, (changes, items) in enumerate(frames):
        state.update(changes)
        grades = []
        for pos, item in enumerate(items):
            raw = w.score(item, state.__getitem__)
            assert _int(raw) and raw == _walk(item, state), (t, pos, item, raw)
            if hand is not None:
                assert raw == hand[t][pos]
            band = w.post(raw)
            assert _int(band) and band == raw // 5
            grades.append(band)
        order = sorted(range(len(items)), key=lambda i: (-grades[i], i))
        expected.append(tuple(order[:w.k()]))
        rejected += _budget_bound(items, grades)

    for _ in range(2):
        got = w.special(payload)
        assert type(got) is tuple and len(got) == len(frames)
        for t, positions in enumerate(got):
            assert type(positions) is tuple and len(positions) == w.k()
            assert all(_int(i) and 0 <= i < len(frames[t][1]) for i in positions)
            assert positions == expected[t], (t, positions, expected[t])
        _small(got)
    assert repr(payload) == before
    return tuple(expected), rejected


def _ticket(origin, target, profile, budget):
    return 4096 * budget + 1024 * profile + 32 * origin + target


def _hand():
    initial = [("stops", 4)]
    for i in range(4):
        initial.extend(((f"run_{i}", 2), (f"wait_{i}", 0),
                        (f"limit_{i}", 1 if i == 3 else 4),
                        (f"dock_{i}", 3 if i == 2 else 0)))
    items = tuple(_ticket(*args) for args in (
        (1, 2, 0, 16), (0, 1, 1, 6), (2, 3, 3, 15), (1, 2, 0, 16),
        (0, 2, 1, 21), (3, 0, 0, 11), (2, 3, 2, 3), (1, 0, 0, 12),
        (2, 1, 2, 14), (1, 2, 0, 8),
    ))
    shut = tuple((f"limit_{i}", 0) for i in range(4))
    frames = (((("limit_1", 0),), items), ((("wait_1", 7),), items),
              ((("limit_1", 4),), items), (shut, items))
    # The wait changes behind a closure. Upon reopening, a one-car train
    # still takes the long way round, while two more options become feasible.
    closed = (7, 4, 9, 7, -2298, 9, -1, 10, -2298, -1)
    opened = (7, 4, 9, 7, 7, 9, -1, 10, 3, -1)
    order, _ = _verify((tuple(initial), frames), (closed, closed, opened, (-2298,) * 10))
    assert order == ((7, 0, 2, 3, 5, 1, 6, 9), (7, 0, 2, 3, 5, 1, 6, 9),
                     (7, 0, 2, 3, 4, 5, 1, 8), tuple(range(8)))


def _capacities():
    # Exercise all capacity triples, both directions, stationary requests,
    # a changing queue and ties straddling the last winning position.
    initial = [("stops", 3)]
    for i in range(3):
        initial.extend(((f"run_{i}", 1 + 5 * i), (f"wait_{i}", 18 * i),
                        (f"limit_{i}", 4), (f"dock_{i}", 30 * i)))
    frames = []
    for j, limits in enumerate(product(range(5), repeat=3)):
        edits = tuple((f"limit_{i}", v) for i, v in enumerate(limits))
        edits += (("dock_0", j % 61),)
        items = tuple(_ticket(a, b, p, (j + 3 * a + b + p) % 6)
                      for a, b, p in product(range(3), range(3), range(4)))
        frames.append((edits, items + items[::4]))
    for start in range(0, len(frames), 25):
        payload = (tuple(initial), tuple(frames[start:start + 25]))
        _shape(payload)
        _verify(payload)


def _boundaries():
    initial = [("stops", 31)]
    for i in range(31):
        initial.extend(((f"run_{i}", 12), (f"wait_{i}", 36),
                        (f"limit_{i}", 4), (f"dock_{i}", 60)))
    long_way = (_ticket(0, 1, 3, 0),) * 8
    shut = tuple((f"limit_{i}", 0) for i in range(31))
    ties = tuple(_ticket(0, 0, 0, b) for b in (4,) * 9 + (5, 9, 0, 511))
    classes = tuple(_ticket(0, 1, p, 84 + 5 * p) for p in range(4)) * 3
    frames = (
        ((("limit_0", 0),), long_way),
        ((("limit_1", 0),), long_way + (_ticket(0, 0, 3, 0),)),
        ((("limit_1", 4),), long_way + (_ticket(0, 1, 3, 511),)),
        (shut, long_way * 256),
        ((("dock_0", 0),), ties),
        ((("limit_0", 4), ("wait_0", 0)), classes),
        ((("run_0", 1), ("wait_0", 11)), classes),
        ((), classes[::-1]),
    )
    payload = (tuple(reversed(initial)), frames)
    _shape(payload)
    order, _ = _verify(payload)
    assert order[1][0] == order[2][0] == 8
    assert order[3] == tuple(range(8))
    assert order[4] == (12, 9, 10, 0, 1, 2, 3, 4)
    assert order[5] != order[6]


def main():
    name = w.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    assert type(w.k()) is int and 1 <= w.k() <= 256
    _hand()
    _capacities()
    _boundaries()
    previous = {}
    for seed in (1, 2):
        streams = w.cases(seed)
        assert type(streams) is dict and tuple(streams) == ("ordinary", "adverse")
        assert streams == w.cases(seed)
        assert streams["ordinary"] != streams["adverse"]
        for mode, payload in streams.items():
            assert previous.get(mode) != payload
            count, distinct, routes = _shape(payload)
            _, rejected = _verify(payload)
            print(seed, mode, count, "requests,", distinct, "distinct,",
                  routes, "route and class combinations,", rejected, "budget rejections")
        previous = streams
    print("Passed hand example, all three-stop capacities, bounds and four streams.")


if __name__ == "__main__":
    main()
