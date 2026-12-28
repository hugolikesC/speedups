"""Compare every release with fresh scoring and stable full ranking."""

import re

import workload


def integer(x):
    return type(x) is int and abs(x) < 2**63


def pairs(entries):
    assert type(entries) is tuple
    values = {}
    for pair in entries:
        assert type(pair) is tuple and len(pair) == 2
        field, value = pair
        assert type(field) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", field)
        assert field not in values and integer(value)
        assert 0 <= value <= (32 if field.startswith("limit") else 86_400)
        values[field] = value
    return values


def bounded(value):
    raw = repr(value)
    assert raw.isascii() and len(raw) <= 1_048_576


def costs(value, state):
    rest, lane = divmod(value, 4)
    rest, zone = divmod(rest, 16)
    rest, extra = divmod(rest, 32)
    deadline, depth = divmod(rest, 64)
    assert 0 <= deadline <= 172_799
    pieces = extra + 1
    pick = state[f"wait{zone}"] + depth * 2 + state[f"unit{zone}"] * pieces
    common = state["now"] + pick + state[f"pack{lane}"] - deadline
    cart = common + state[f"walk{zone}"] + state[f"cart{lane}"]
    if pieces > state[f"limit{zone}"]:
        return deadline, cart, cart
    conveyor = common + state[f"feed{zone}"] + state["belt"] + state[f"exit{lane}"]
    return deadline, cart, min(cart, conveyor)


def exact(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is tuple and all(integer(v) for v in got)
        assert got == want, (got, want)


def verify(name, payload):
    assert type(payload) is tuple and len(payload) == 2
    bounded(payload)
    initial, frames = payload
    state = pairs(initial)
    assert 1 <= len(state) <= 128 and state.keys() == example_fields().keys()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    k = workload.k()
    assert type(k) is int and 1 <= k <= 256
    expected = []
    distinct = set()
    total = routes = first_gate = second_gate = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        new = pairs(changes)
        assert new.keys() <= state.keys()
        state.update(new)
        assert type(items) is tuple and max(k, 8) <= len(items) <= 2048
        total += len(items)
        grades = []

        # Count rejection opportunities independently using direct scores.
        upper = (state["now"] + 126 +
                 max(state[f"wait{z}"] + state[f"walk{z}"] + 32 * state[f"unit{z}"]
                     for z in range(16)) +
                 max(state[f"pack{p}"] + state[f"cart{p}"] for p in range(4)))
        high = []
        for item in items:
            assert integer(item) and item >= 0
            raw = workload.score(item, state.__getitem__)
            grade = workload.post(raw)
            assert integer(raw) and integer(grade)
            due, by_cart, earliest = costs(item, state)
            assert raw == earliest and grade == -((-earliest) // 30)
            if len(high) == k:
                cut = high[-1] * 30
                if upper - due <= cut:
                    first_gate += 1
                    assert grade <= high[-1]
                elif by_cart <= cut:
                    second_gate += 1
                    assert grade <= high[-1]
            high = sorted(high + [grade], reverse=True)[:k]
            grades.append(grade)

        ordered = sorted(range(len(items)), key=lambda pos: (-grades[pos], pos))
        expected.append(tuple(ordered[:k]))
        distinct.update(items)
        routes += len({item % 64 for item in items})

    assert 1024 <= total <= 24_000
    actual = workload.special(payload)
    bounded(actual)
    exact(actual, expected)
    exact(workload.special((initial, frames[:8])), expected[:8])
    print(name, len(frames), "releases,", total, "requests,", len(distinct), "distinct,",
          routes, "zone and lane pairs across releases,", first_gate, "deadline rejects,",
          second_gate, "additional cart rejects")
    return actual, tuple(expected)


def example_fields():
    fields = {"now": 300, "belt": 10}
    for z in range(16):
        fields.update({f"wait{z}": 10, f"unit{z}": 3, f"walk{z}": 40,
                       f"limit{z}": 2, f"feed{z}": 10})
    for p in range(4):
        fields.update({f"pack{p}": 20, f"cart{p}": 30, f"exit{p}": 5})
    return fields


def edges():
    def line(due, pieces=1, depth=0, zone=0, lane=0):
        return ((((due * 64 + depth) * 32 + pieces - 1) * 16 + zone) * 4 + lane)

    # One-piece finish is 358 by belt or 403 by cart. Three pieces at
    # depth two finish at 413 by cart. Positions 3 and 8 are identical.
    hand = (line(358), line(357), line(328), line(327), line(388), line(387),
            line(383, 3, 2), line(382, 3, 2), line(327), line(388), line(358), line(297))
    mixed = tuple(line(due, units, depth, z, p)
                  for z in range(16) for p in range(4)
                  for units in (1, 32) for depth in (0, 63)
                  for due in (0, 172_799))
    fields = example_fields()
    maximum = tuple((name, 32 if name.startswith("limit") else 86_400) for name in fields)
    zeros = tuple((name, 0) for name in fields)
    frames = (((), hand), ((("limit0", 0),), hand),
              ((("now", 0), ("belt", 86_400)), (line(0),) * 8),
              (maximum, mixed), (zeros, mixed[::-1]), ((), (line(1),) * 2048),
              ((("unit15", 1), ("wait0", 10), ("now", 30)), mixed),
              (tuple(fields.items()), hand[::-1]))
    result, expected = verify("edges", (tuple(sorted(fields.items())), frames))
    assert result[0] == (11, 3, 7, 8, 1, 2, 6, 0)
    assert result[1] == (11, 2, 3, 8, 0, 1, 7, 10)
    assert result[2] == result[5] == tuple(range(8))
    return result, expected


def main():
    name = workload.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    assert workload.k() == 8
    prior = None
    retained = []
    for seed in (1, 2):
        data = workload.cases(seed)
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data == workload.cases(seed)
        assert workload.label() == name and workload.k() == 8
        for kind, payload in data.items():
            if prior is not None:
                assert prior[kind][0] != payload[0] and prior[kind][1] != payload[1]
            retained.append(verify(str(seed) + " " + kind, payload))
        prior = data
    retained.append(edges())
    for actual, expected in retained:
        exact(actual, expected)
    print("PASS exact ordered positions, hand example, prefixes and retained replies")


if __name__ == "__main__":
    main()
