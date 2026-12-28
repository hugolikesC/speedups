"""Full application checks against fresh per-position evaluation."""

import workload


_NAMES = ("heat", "water", "range", "laundry", "charger", "tools",
          "fridge", "fans", "office", "media", "lights", "network")
_FIELDS = tuple(channel + suffix for channel in _NAMES for suffix in ("_wh", "_ref"))


def integer(x):
    return type(x) is int and abs(x) < 2**63


def check_fields(pairs):
    assert type(pairs) is tuple
    seen = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        field, value = pair
        assert type(field) is str and field.isascii() and 1 <= len(field) <= 32
        assert all(c.isalnum() or c == "_" for c in field)
        assert field in _FIELDS and field not in seen
        seen.add(field)
        assert integer(value) and -1 <= value <= 10000
        if field.endswith("_ref"):
            assert value >= 0
    return seen


def reference(mask, current):
    used = planned = 0
    for index, name in enumerate(_NAMES):
        if mask & (1 << index):
            actual, normal = current[name + "_wh"], current[name + "_ref"]
            planned += normal
            used += normal if actual == -1 else actual
    raw = used - planned
    units, rem = divmod(max(raw, 0), 10)
    return raw, units + (1 if rem >= 5 else 0)


def fresh(payload):
    initial, frames = payload
    current = dict(initial)
    answers = []
    for changes, items in frames:
        current.update(changes)
        points = []
        for item in items:
            raw = workload.score(item, current.__getitem__)
            assert integer(raw)
            value = workload.post(raw)
            assert integer(value)
            assert (raw, value) == reference(item, current), (item, raw, value)
            points.append(value)
        order = sorted(range(len(items)), key=lambda i: (-points[i], i))
        answers.append(tuple(order[:workload.k()]))
    return tuple(answers)


def check(payload, hand=None):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert 1 <= len(initial) <= 128 and check_fields(initial) == set(_FIELDS)
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    k = workload.k()
    assert integer(k) and 1 <= k <= 256
    count = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert check_fields(changes) <= set(_FIELDS)
        assert type(items) is tuple and max(8, k) <= len(items) <= 2048
        assert all(integer(item) and 0 <= item < 4096 for item in items)
        count += len(items)
    assert 1024 <= count <= 24000
    before = repr(payload).encode("ascii")
    assert len(before) <= 1 << 20

    expected = fresh(payload)
    if hand is not None:
        assert expected == hand, (expected, hand)
    got = workload.special(payload)
    assert type(got) is tuple and len(got) == len(frames)
    for f, (answer, want) in enumerate(zip(got, expected)):
        assert type(answer) is tuple and len(answer) == k
        assert all(integer(p) and 0 <= p < len(frames[f][1]) for p in answer)
        assert len(set(answer)) == k and answer == want, (f, answer, want)
    assert len(repr(got).encode("ascii")) <= 1 << 20
    assert repr(payload).encode("ascii") == before
    return got, expected


def hand_case():
    # The oven starts offline. The first reported heat excess of 14 Wh
    # rounds to the same displayed unit as the 5 Wh laundry excess.
    fields = dict.fromkeys(_FIELDS, 0)
    fields.update(heat_wh=24, heat_ref=10, water_wh=5, water_ref=10,
                  range_wh=-1, range_ref=5, laundry_wh=5)
    masks = (1, 2, 3, 4, 1, 8, 0, 5, 6, 7)
    changes = ((), (("heat_wh", 25),), (("range_ref", 3),),
               (("range_wh", 18),),
               (("range_ref", 8), ("water_wh", 20), ("heat_wh", -1)),
               (), (("network_wh", 0),), ())
    requests = (masks,) * 5 + (masks[::-1], (0,) * 8, (64, 128, 256, 512, 1024, 2048, 0, 4032))
    # Later zero scores cannot displace the first eight winners.
    frames = tuple((delta, items + (0,) * (128 - len(items)))
                   for delta, items in zip(changes, requests))
    hand = ((0, 2, 4, 5, 7, 9, 1, 3),
            (0, 4, 7, 2, 5, 9, 1, 3),
            (0, 4, 7, 2, 5, 9, 1, 3),
            (7, 9, 0, 3, 4, 2, 5, 8),
            (8, 9, 1, 2, 3, 5, 7, 0),
            (0, 1, 2, 4, 6, 7, 8, 3),
            tuple(range(8)), tuple(range(8)))
    return check((tuple(fields.items()), frames), hand)


def all_subsets():
    initial = tuple((name, (i * 127) % 271) for i, name in enumerate(reversed(_FIELDS)))
    deltas = ((), (), (("lights_wh", -1),), (("lights_ref", 10000),),
              (("lights_wh", 10000), ("media_ref", 5)), (),
              (("water_ref", 0), ("heat_wh", 10000)), (("tools_wh", -1),))
    halves = tuple(range(2048)), tuple(range(2048, 4096))
    frames = tuple((change, halves[i % 2]) for i, change in enumerate(deltas))
    return check((initial, frames))


def main():
    name = workload.label()
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert all(c.isalnum() or c in " -" for c in name)
    assert type(workload.k()) is int and workload.k() == 8
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = workload.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == workload.cases(seed)
        for kind, payload in jobs.items():
            if previous is not None:
                assert payload != previous[kind]
            got, want = check(payload)
            saved.append((got, want))
            frames = payload[1]
            count = sum(len(items) for _, items in frames)
            assert 3000 <= count <= 8000
            assert any(len(set(items)) < len(items) for _, items in frames)
            assert any(a != b for a, b in zip(got, got[1:]))
            assert workload.special((payload[0], frames[:12])) == got[:12]
        previous = jobs
    saved.append(hand_case())
    saved.append(all_subsets())
    assert all(got == want for got, want in saved)


if __name__ == "__main__":
    main()
