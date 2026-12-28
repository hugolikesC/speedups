"""Check pantry yield, the observable tray counts and their dependency changes."""

import re

import workload


def integer(x):
    return type(x) is int and abs(x) < 2**63


def checked_fields(pairs):
    assert type(pairs) is tuple
    names = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        key, value = pair
        assert type(key) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", key)
        assert key not in names and integer(value)
        names.add(key)
    return names


def inventory_names():
    names = set()
    assert len(workload._LAYERS) == 4
    for layer in workload._LAYERS:
        assert len(layer) == 8
        private, shared = set(), set()
        for ready, main, grams, common, extra in layer:
            assert grams > 0 and extra > 0
            private.update((ready, main))
            shared.add(common)
        assert len(private) == 16 and private.isdisjoint(shared)
        assert names.isdisjoint(private | shared)
        names.update(private | shared)
    return names


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    keys = checked_fields(initial)
    assert 1 <= len(keys) <= 128 and keys == inventory_names()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert checked_fields(changes) <= keys
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert all(integer(i) and 0 <= i < 65536 for i in items)
        total += len(items)
    assert 1024 <= total <= 24_000
    assert len(repr(payload).encode("ascii")) <= 2**20


def available(recipe, stock):
    ready, main, grams, common, extra = recipe
    prepared = max(0, stock[ready])
    raw = max(0, stock[main]) // grams
    companion = max(0, stock[common]) // extra
    return prepared + min(raw, companion)


def direct(payload):
    initial, frames = payload
    stock = dict(initial)
    output = []
    for changes, items in frames:
        stock.update(changes)
        amounts = [[available(recipe, stock) for recipe in layer]
                   for layer in workload._LAYERS]
        row = []
        for item in items:
            value = workload.score(item, stock.__getitem__)
            assert integer(value) and 0 <= value <= 96
            # Decode in base eight and check every layer without short cuts.
            code = item
            counts = []
            for layer in amounts:
                code, index = divmod(code, 8)
                counts.append(layer[index])
            assert value == min((code + 1) * 6, *counts)
            result = workload.post(value)
            assert integer(result) and result == value // 6
            row.append(result)
        output.append(tuple(row))
    return tuple(output)


def verify(payload):
    validate(payload)
    expected = direct(payload)
    actual = workload.special(payload)
    assert type(actual) is tuple and len(actual) == len(payload[1])
    for group, (_, items) in zip(actual, payload[1]):
        assert type(group) is tuple and len(group) == len(items)
        assert all(integer(x) for x in group)
    assert actual == expected
    assert len(repr(actual).encode("ascii")) <= 2**20
    return actual


def hand_case():
    stock = {k: (96 if k.startswith("ready_") else 0)
             for k in sorted(inventory_names())}
    stock.update(ready_oat=2, oats_g=300, butter_g=48,
                 ready_biscuit=5, biscuits_g=220)
    cards = (0, 4096, 8192, 61440, 61441, 65535, 8192, 0)
    changes = (
        (),
        (("butter_g", 36),),
        (("ready_oat", 18), ("butter_g", 0)),
        (("oats_g", 0),),
        (("ready_oat", 0), ("butter_g", 50)),
        (("oats_g", 225), ("ready_vanilla", 11)),
        (("ready_vanilla", 96), ("ready_almond", 6), ("ready_citrus", 17)),
        (("ready_almond", 0), ("ready_citrus", 96)),
    )
    expected = (
        (1, 2, 2, 2, 2, 16, 2, 1),
        (1, 1, 1, 1, 2, 16, 1, 1),
        (1, 2, 3, 3, 0, 16, 3, 1),
        (1, 2, 3, 3, 0, 16, 3, 1),
        (0, 0, 0, 0, 2, 16, 0, 0),
        (1, 1, 1, 1, 1, 16, 1, 1),
        (1, 1, 1, 1, 1, 2, 1, 1),
        (0, 0, 0, 0, 0, 16, 0, 0),
    )
    # Repeat the small example to meet the total request budget.
    payload = tuple(stock.items()), tuple((c, cards * 16) for c in changes)
    assert verify(payload) == tuple(row * 16 for row in expected)
    assert workload.score(0, {"ready_oat": 0, "oats_g": 0}.__getitem__) == 0
    prepared = dict.fromkeys(("ready_oat", "ready_vanilla",
                              "ready_berry", "ready_almond"), 6)
    assert workload.score(0, prepared.__getitem__) == 6


def limits():
    # Cover all size and upper-layer codes in each frame and every low pair.
    high = 2**63 - 1
    initial = tuple((key, high) for key in sorted(inventory_names()))
    frames = []
    for j in range(8):
        amount = (high, 5, 6, 7, 12, -high, 0, 95)[j]
        changes = (("ready_oat", amount), ("oats_g", -high))
        items = tuple(i * 64 + (i + j) % 64 for i in range(1024))
        frames.append((changes, items))
    verify((initial, tuple(frames)))


def component_counts(payload):
    """Count affected recipes and changed tray capacities, including setup."""
    initial, frames = payload
    stock = dict(initial)
    previous = {}
    affected = revised = 0
    for changes, _ in frames:
        changed = {key for key, x in changes if max(x, 0) != max(stock[key], 0)}
        stock.update(changes)
        for layer in workload._LAYERS:
            for recipe in layer:
                ready, main, _, common, _ = recipe
                capacity = min(16, available(recipe, stock) // 6)
                rebuild = ready not in previous or not changed.isdisjoint(
                    (ready, main, common))
                different = previous.get(ready) != capacity
                assert rebuild or not different
                affected += rebuild
                revised += different
                previous[ready] = capacity
    return affected, revised


def main():
    hand_case()
    limits()
    label = workload.label()
    assert type(label) is str and 1 <= len(label) <= 60
    assert re.fullmatch(r"[A-Za-z0-9 -]+", label)
    saved = {}
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed)
        for profile, payload in cases.items():
            answers = verify(payload)
            initial, frames = payload
            cards = [i for _, items in frames for i in items]
            distinct = len(set(cards))
            assert distinct * 2 > len(cards)
            assert answers == workload.special(payload)
            assert answers[:12] == workload.special((initial, frames[:12]))
            if profile in saved:
                old, reply = saved[profile]
                assert old[0] != initial and old[1] != frames
                assert reply != answers and reply == direct(old)
            saved[profile] = payload, answers
            affected, revised = component_counts(payload)
            print(seed, profile, "fields", len(initial), "frames", len(frames),
                  "changes", sum(len(c) for c, _ in frames), "cards", len(cards),
                  "distinct", distinct, "component checks", affected,
                  "new capacities", revised)
        assert workload.label() == label and cases == workload.cases(seed)
    print("All checks passed")


if __name__ == "__main__":
    main()
