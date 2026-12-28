"""Complete frame comparisons for the book reprint planner."""

from fractions import Fraction
from math import ceil
import re

import workload


_FIELDS = (
    ("orders", 20, 0, 1000000), ("stock", 20, 0, 1000000),
    ("weekly", 20, 0, 1000000), ("eta", 20, 0, 365),
    ("incoming", 20, 0, 1000000), ("mode", 8, 0, 2),
    ("days", 8, 1, 90), ("lift", 8, 1, 300),
)


def integer(x):
    assert type(x) is int and abs(x) < 2**63


def fits(obj):
    assert len(repr(obj).encode("ascii")) <= 1024 * 1024


def fields(pairs, bounds):
    assert type(pairs) is tuple
    names = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        name, value = pair
        assert type(name) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", name)
        assert name not in names
        names.add(name)
        integer(value)
        key, index = name.split("_")
        count, low, high = bounds[key]
        assert str(int(index)) == index and 0 <= int(index) < count
        assert low <= value <= high
    return names


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    fits(payload)
    initial, frames = payload
    bounds = {key: (count, lo, hi) for key, count, lo, hi in _FIELDS}
    names = fields(initial, bounds)
    assert 1 <= len(names) <= 128
    assert names == {f"{key}_{i}" for key, n, _, _ in _FIELDS for i in range(n)}
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    count = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert fields(changes, bounds) <= names
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert 1 <= workload.k() <= min(256, len(items))
        for item in items:
            integer(item)
            assert 0 <= item < 160
        count += len(items)
    assert 1024 <= count <= 24000
    return count


def independent(code, state):
    # Use rational demand and compare dates independently of the production
    # scorer and its early exits.
    book = str(code % 20)
    plan = str(code // 20)
    mode = state["mode_" + plan]
    horizon = state["days_" + plan]
    demand = state["orders_" + book]
    supply = state["stock_" + book]
    if mode == 2:
        rate = Fraction(state["weekly_" + book], 7)
        adjustment = Fraction(state["lift_" + plan], 100)
        demand += ceil(rate * adjustment * horizon)
    if horizon >= state["eta_" + book]:
        supply += state["incoming_" + book]
    short = max(0, demand - supply) if mode else 0
    lots, partial = divmod(short, 50)
    return short, min(32, lots + int(partial != 0))


def fresh(payload):
    initial, frames = payload
    current = dict(initial)
    answers = []
    for changes, items in frames:
        current.update(changes)
        values = []
        for item in items:
            raw = workload.score(item, current.__getitem__)
            integer(raw)
            grade = workload.post(raw)
            integer(grade)
            assert (raw, grade) == independent(item, current)
            values.append(grade)
        order = sorted(range(len(items)), key=lambda pos: (-values[pos], pos))
        answers.append(tuple(order[:workload.k()]))
    return tuple(answers)


def compare(actual, expected):
    fits(actual)
    assert type(actual) is tuple and len(actual) == len(expected)
    for i, (found, wanted) in enumerate(zip(actual, expected)):
        assert type(found) is tuple and len(found) == workload.k()
        for position in found:
            integer(position)
        assert found == wanted, (i, found, wanted)


def check(payload):
    size = validate(payload)
    expected = fresh(payload)
    saved = workload.special(payload)
    compare(saved, expected)
    initial, frames = payload
    compare(workload.special((initial[::-1], frames[:8])), expected[:8])
    compare(workload.special((initial, frames)), expected)
    compare(saved, expected)
    return size, saved, expected


def fixture():
    return {f"{key}_{i}": low for key, n, low, _ in _FIELDS for i in range(n)}


def hand_case():
    state = fixture()
    state.update(mode_0=1, days_0=7, lift_0=100)
    for i, n in enumerate((51, 99, 50, 1601, 1650, 0, 101, 1, 150, 700)):
        state[f"orders_{i}"] = n
    items = (0, 1, 0, 2, 3, 4, 5, 6, 7, 8, 9) + (159,) * 117
    frames = (
        ((("stock_9", 700),), items),
        ((("mode_0", 0),), items),
        ((("orders_0", 250), ("weekly_0", 100)), items),
        ((("mode_0", 2), ("incoming_0", 300), ("eta_0", 7)), items),
        ((("weekly_0", 101),), items),
        ((("eta_0", 8),), items[3:] + items[:3]),
        ((), items[::-1]),
        ((("mode_0", 1), ("lift_0", 100)), items),
    )
    _, results, _ = check((tuple(state.items()), frames))
    # Lots for the first eleven positions are 2,2,2,1,32,32,0,3,1,3,0.
    assert results[0] == (4, 5, 7, 9, 0, 1, 2, 3)
    assert results[1] == results[2] == tuple(range(8))
    # In reverse order the two full slots come first. The duplicate
    # proposal for 351 copies follows them. The earlier one-lot tie wins.
    assert results[6] == (122, 123, 125, 127, 118, 120, 126, 119)


def boundaries():
    state = fixture()
    for book in range(20):
        state[f"weekly_{book}"] = (0, 1, 49, 50, 51, 699, 700, 701, 1000000, 9)[book % 10]
        state[f"orders_{book}"] = (0, 1, 1599, 1600, 1601)[book % 5]
        state[f"stock_{book}"] = book * 10
        state[f"eta_{book}"] = book
        state[f"incoming_{book}"] = 75
    frames = []
    for i in range(12):
        edits = []
        for p in range(8):
            edits.extend(((f"mode_{p}", (p + i) % 3),
                          (f"days_{p}", (1, 7, 8, 90)[(p + i) % 4]),
                          (f"lift_{p}", (1, 75, 100, 300)[(p + i) % 4])))
        items = tuple(range(160)) * 2
        frames.append((tuple(edits), items[i:] + items[:i]))
    check((tuple(state.items()), tuple(frames)))
    assert tuple(map(workload.post, (0, 1, 50, 51, 1550, 1551, 1601))) == (0, 1, 1, 2, 31, 32, 32)

    # The grade and item code fit one byte. A winning position need not.
    state = fixture()
    state.update(orders_19=1000000, mode_7=1)
    long_board = (0,) * 2040 + (159,) * 8
    short_board = (159, 0) * 4
    frames = (((), long_board),) + (((), short_board),) * 7
    _, results, _ = check((tuple(state.items()), frames))
    assert results[0] == tuple(range(2040, 2048))
    assert results[1] == (0, 2, 4, 6, 1, 3, 5, 7)


def main():
    name = workload.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    integer(workload.k())
    assert workload.k() == 8
    previous = None
    saved = []
    for seed in (1, 2):
        jobs = workload.cases(seed)
        again = workload.cases(seed)
        assert type(jobs) is type(again) is dict
        assert tuple(jobs) == tuple(again) == ("ordinary", "adverse")
        assert jobs == again and workload.label() == name
        for case, payload in jobs.items():
            if previous is not None:
                assert previous[case] != payload
            total, actual, reference = check(payload)
            assert total == validate(again[case])
            saved.append((actual, reference))
            print(seed, case, len(payload[1]), "frames,", total, "items")
        previous = jobs
    hand_case()
    boundaries()
    for actual, expected in saved:
        compare(actual, expected)
    print("All checks passed")


if __name__ == "__main__":
    main()
