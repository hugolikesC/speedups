"""Standalone validation for the clothing catalogue."""

import re

import workload as app


def _defaults():
    data = {"orders": 1, "packing": 30}
    for name, count, value in (("stock", 96, 0), ("fabric", 8, 0),
                               ("line", 6, 0), ("work", 12, 60)):
        data.update((f"{name}_{i}", value) for i in range(count))
    return data


def _integer(n):
    assert type(n) is int and abs(n) < 2**63


def _pairs(pairs):
    assert type(pairs) is tuple and len(pairs) <= 128
    seen = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        field, value = pair
        assert type(field) is str and re.fullmatch(r"[a-zA-Z0-9_]{1,32}", field)
        assert field not in seen
        seen.add(field)
        _integer(value)
        low, high = {"stock": (0, 255), "fabric": (-1, 10080),
                     "line": (-1, 10080), "work": (1, 480),
                     "orders": (0, 1), "packing": (1, 1440)}[field.split("_")[0]]
        assert low <= value <= high
    return seen


def _reference(item, data):
    # Decode directly into the three dimensions and test the size by division.
    style, variant = divmod(item, 64)
    colour, size = divmod(variant, 8)
    wait = data["packing"]
    if data[f"stock_{style * 8 + colour}"] // (2**size) % 2 == 0:
        roll = data[f"fabric_{colour}"]
        machine = data[f"line_{style // 2}"]
        if data["orders"] == 0 or min(roll, machine) == -1:
            return -1, 0
        wait += data[f"work_{style}"] + max(machine, roll)
    return wait, min(7, 1 + (wait - 1) // 480)


def _verify(payload):
    assert type(payload) is tuple and len(payload) == 2
    snapshot = repr(payload).encode("ascii")
    assert len(snapshot) <= 2**20
    initial, frames = payload
    keys = _pairs(initial)
    assert keys == _defaults().keys()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    state = dict(initial)
    expected = []
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert _pairs(changes) <= keys
        state.update(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total += len(items)
        row = []
        for item in items:
            _integer(item)
            assert 0 <= item < 768
            value = app.score(item, state.__getitem__)
            _integer(value)
            badge = app.post(value)
            _integer(badge)
            assert (value, badge) == _reference(item, state)
            row.append(badge)
        expected.append(tuple(row))
    assert 1024 <= total <= 24000
    for _ in range(2):
        answer = app.special(payload)
        assert type(answer) is tuple and answer == tuple(expected)
        for row in answer:
            assert type(row) is tuple
            for badge in row:
                _integer(badge)
        assert len(repr(answer).encode("ascii")) <= 2**20
        assert repr(payload).encode("ascii") == snapshot
    return answer


def _hand_example():
    state = _defaults()
    state.update(stock_0=17, fabric_0=420, fabric_1=-1, fabric_2=390, line_1=-1)
    items = (0, 1, 4, 8, 0, 64, 128, 16)
    reordered = (1, 0, 8, 16, 64, 4, 128, 128)
    edits = (
        (),
        (("stock_0", 2), ("stock_1", 1)),
        (("orders", 0), ("fabric_0", -1)),
        (("fabric_0", 391), ("line_1", 0)),
        (("orders", 1),),
        (("fabric_0", 390), ("packing", 30)),
        (("packing", 481), ("fabric_0", 3500)),
        (),
    )
    expected = (
        (1, 2, 1, 0, 1, 2, 0, 1),
        (2, 1, 2, 1, 2, 2, 0, 1),
        (0, 1, 0, 1, 0, 0, 0, 0),
        (0, 1, 0, 1, 0, 0, 0, 0),
        (2, 1, 2, 1, 2, 2, 2, 1),
        (1, 1, 1, 1, 1, 1, 1, 1),
        (7, 2, 7, 2, 7, 7, 7, 2),
        (2, 7, 2, 2, 7, 7, 7, 7),
    )
    # Repeat each eight-position example to meet the minimum total payload.
    frames = tuple((changes, (reordered if i == 7 else items) * 16)
                   for i, changes in enumerate(edits))
    assert _verify((tuple(state.items()), frames)) == tuple(row * 16 for row in expected)


def _edges():
    # Missing irrelevant fields would raise on any accidental extra read.
    assert app.score(767, {"stock_95": 128, "packing": 1}.__getitem__) == 1
    assert app.score(0, {"stock_0": 0, "orders": 0}.__getitem__) == -1
    assert app.score(0, {"stock_0": 0, "orders": 1, "fabric_0": -1}.__getitem__) == -1
    assert app.score(0, {"stock_0": 0, "orders": 1, "fabric_0": 0,
                         "line_0": -1}.__getitem__) == -1
    state = _defaults()
    state.update(packing=1, work_11=1)
    items = tuple(range(767, -1, -1))
    frames = []
    for j in range(3):
        masks = tuple((f"stock_{f}", (96 * j + f) % 256) for f in range(96))
        # First collapse all badges, then expose every mask with production off.
        frames.append(((("orders", 1),) + masks, items))
        frames.append(((("orders", 0),), items))
    frames.append(((("orders", 1), ("line_5", 10080), ("work_0", 480),
                    ("packing", 1440), ("fabric_7", 10080)), items))
    frames.append(((("fabric_7", -1), ("line_5", 0)), (767,) * 2048))
    frames.append(((), items))
    _verify((tuple(reversed(tuple(state.items()))), tuple(frames)))


def _family_visits(initial, frames):
    """Count potential invalidations from the schema, independent of bitsets."""
    state = dict(initial)
    dependencies = [
        {"packing", "orders", f"stock_{f}", f"work_{f // 8}",
         f"line_{f // 16}", f"fabric_{f % 8}"}
        for f in range(96)
    ]
    visits = 0
    for index, (changes, _) in enumerate(frames):
        edits = {key for key, value in changes if state[key] != value}
        visits += sum(index == 0 or not deps.isdisjoint(edits) for deps in dependencies)
        state.update(changes)
    return visits


def main():
    name = app.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    assert app.label() == name
    _hand_example()
    _edges()
    first = None
    for seed in (1, 2):
        samples = app.cases(seed)
        assert type(samples) is dict and tuple(samples) == ("ordinary", "adverse")
        assert all(type(key) is str for key in samples)
        assert samples == app.cases(seed)
        for kind, payload in samples.items():
            initial, frames = payload
            if first is not None:
                assert initial != first[kind][0] and frames != first[kind][1]
            answers = _verify(payload)
            changed = sum(a != b for (_, prev), (_, now) in zip(frames, frames[1:])
                          for a, b in zip(prev[:192], now[:192]))
            print(seed, kind, sum(map(len, answers)), "requests,", changed,
                  "changed grid positions of", 192 * (len(frames) - 1),
                  "and", _family_visits(initial, frames), "family visits of", 96 * len(frames))
        if seed == 1:
            first = samples
    assert app.cases(1) == first
    print("All checks passed")


if __name__ == "__main__":
    main()
