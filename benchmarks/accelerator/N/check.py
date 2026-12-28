"""Independent allocation checks. Run with python3 -B check.py."""

from itertools import permutations
from random import Random
import re

import workload


def integer(x):
    assert type(x) is int and abs(x) < 2**63


def fields(pairs):
    assert type(pairs) is tuple
    result = {}
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        key, value = pair
        assert type(key) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", key)
        assert key not in result
        integer(value)
        result[key] = value
    return result


def cartons(units):
    q, r = divmod(max(0, units), 6)
    return q + int(r != 0)


def reference(state, p):
    """Assign intervals of carton numbers, then clip to available stock."""
    missing = [max(0, state[f"need_{p}_{s}"]) for s in range(8)]
    request = list(map(cartons, missing))
    stock = max(0, state[f"stock_{p}"])
    first = state[f"first_{p}"]
    order = sorted(range(8), key=lambda s: (-request[s], (s - first) % 8))
    offset = 0
    plan = [None] * 8
    for s in order:
        stop = offset + request[s]
        sent = min(stock, stop) - min(stock, offset)
        plan[s] = min(missing[s], 6 * sent), sent
        offset = stop
    assert sum(sent for _, sent in plan) == min(offset, stock)
    return plan


def check(payload, name=""):
    assert type(payload) is tuple and len(payload) == 2
    before = repr(payload)
    assert before.isascii() and len(before) <= 2**20
    initial, frames = payload
    state = fields(initial)
    assert 1 <= len(state) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    products = sorted(int(key[6:]) for key in state if key.startswith("stock_"))
    schema = {field for p in products for field in
              (f"stock_{p}", f"first_{p}", *(f"need_{p}_{s}" for s in range(8)))}
    assert schema == state.keys()
    direct, last_winners = [], {}
    rows = edits = same_bucket = winner_changes = ties = 0
    plan_bound = len(products)
    for turn, frame in enumerate(frames):
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        delta = fields(changes)
        assert delta.keys() <= state.keys()
        assert type(items) is tuple and 8 <= len(items) <= 2048
        rows += len(items)
        touched = set()
        for key, new in delta.items():
            kind, number, *_ = key.split("_")
            old = state[key]
            if kind == "need":
                edits += new != old
                same_bucket += (new != old and cartons(old) == cartons(new))
                changed = cartons(old) != cartons(new)
            elif kind == "stock":
                changed = max(0, old) != max(0, new)
            else:
                changed = old % 8 != new % 8
            if changed:
                touched.add(int(number))
        if turn:
            plan_bound += len(touched)
        state.update(delta)
        plans = {p: reference(state, p) for p in products}
        for p, plan in plans.items():
            winners = tuple(s for s, (_, sent) in enumerate(plan) if sent)
            if turn and last_winners[p] != winners:
                winner_changes += 1
            last_winners[p] = winners
            requested = [cartons(state[f"need_{p}_{s}"]) for s in range(8)]
            funded = {requested[s] for s in winners}
            waiting = {requested[s] for s in range(8) if s not in winners}
            ties += bool(funded & waiting)
        result = []
        for item in items:
            integer(item)
            p, stop = divmod(item, 8)
            assert p in plans
            raw = workload.score(item, state.__getitem__)
            final = workload.post(raw)
            integer(raw)
            integer(final)
            assert (raw, final) == plans[p][stop], (name, turn, item)
            result.append(final)
        direct.append(tuple(result))
    assert 1024 <= rows <= 24000
    expected = tuple(direct)
    actual = workload.special(payload)
    assert type(actual) is tuple and actual == expected
    for reply in actual:
        assert type(reply) is tuple
        for value in reply:
            integer(value)
    assert repr(actual).isascii() and len(repr(actual)) <= 2**20
    flipped = initial[::-1], tuple((edits[::-1], items) for edits, items in frames)
    assert workload.special(flipped) == expected
    assert repr(payload) == before and actual == expected
    if name:
        print(f"{name} rows={rows} equal-carton edits={same_bucket}/{edits} "
              f"plan upper bound={plan_bound}/{len(frames) * len(products)} "
              f"winner changes={winner_changes} split ties={ties}")
    return actual


def hand_example():
    needs = (12, 8, 0, 7, 3, -2, 6, 1)
    initial = (("stock_4", 3), ("first_4", 1)) + tuple(
        (f"need_4_{s}", v) for s, v in enumerate(needs))
    changes = ((), (("need_4_1", 11),), (("need_4_6", 8),), (("stock_4", 4),),
               (("first_4", 6),), (("need_4_4", 13), ("stock_4", 3)),
               (("stock_4", 0), ("need_4_0", 25)), (("stock_4", 20), ("first_4", 2)))
    items = tuple(range(32, 40)) * 16
    answers = check((initial, tuple((c, items) for c in changes)))
    a = (0, 2, 0, 1, 0, 0, 0, 0)
    expected = (a, a, a, (0, 2, 0, 2, 0, 0, 0, 0), (2, 0, 0, 0, 0, 0, 2, 0),
                (0, 0, 0, 0, 3, 0, 0, 0), (0,) * 8, (5, 2, 0, 2, 3, 0, 2, 1))
    assert answers == tuple(v * 16 for v in expected)

    # A stock adjustment, a still-losing tie, an overtaking request and
    # a rotation arrive together. Reopen the same initial state each time.
    wave = (("stock_4", 4), ("need_4_6", 8), ("need_4_0", 13), ("first_4", 6))
    original = dict(initial)
    reset = tuple((key, original[key]) for key, _ in wave)
    frames = tuple((changes, items[:24]) for order in permutations(wave)
                   for changes in (order, reset))
    answers = check((initial, frames))
    assert all(x == answers[0] for x in answers[::2])
    assert all(x == a * 3 for x in answers[1::2])


def extremes():
    rng = Random(2)
    limit = 2**63 - 1
    products = (0, 23, limit // 8)
    values = (-limit, -1, 0, 1, 6, 7, 12, 13, limit - 1, limit)
    keys = tuple(key for p in products for key in
                 (f"first_{p}", f"stock_{p}", *(f"need_{p}_{s}" for s in range(8))))
    initial = tuple((key, rng.choice(values)) for key in keys)
    frames = []
    for i in range(16):
        changed = rng.sample(keys, rng.randrange(1, 12))
        edits = tuple((key, rng.choice(values)) for key in changed)
        items = tuple(8 * rng.choice(products) + rng.randrange(8) for _ in range(64))
        frames.append((edits, (limit,) * 64 if not i else items))
    check((initial, tuple(frames)))


if __name__ == "__main__":
    title = workload.label()
    assert type(title) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", title)
    hand_example()
    extremes()
    previous = None
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed)
        for name, payload in cases.items():
            if previous is not None:
                assert payload != previous[name]
            check(payload, f"{seed} {name}")
        previous = cases
    print("Passed all allocation, type, ordering and input checks")
