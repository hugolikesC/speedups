"""Independent counter arithmetic, field traces and complete frame checks."""

import re

import workload


def integer(value):
    assert type(value) is int and abs(value) < 1 << 63


def validate_fields(pairs):
    assert type(pairs) is tuple
    seen = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        field, value = pair
        assert type(field) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", field)
        assert field not in seen
        seen.add(field)
        kind, suffix = field.split("_")
        assert kind in ("plan", "reserve", "rate", "minutes", "traffic")
        assert suffix == str(int(suffix)) and 0 <= int(suffix) < 32
        integer(value)
        assert (-1 if kind == "plan" else 0) <= value <= 65535
    return seen


def unpack(item):
    high, sold = divmod(item, 65536)
    key, supplied = divmod(high, 65536)
    route, product = divmod(key, 32)
    assert 0 <= route < 32 and sold <= supplied
    return str(route), str(product), supplied - sold


def reference(item, state):
    zone, sku, stock = unpack(item)
    fixed = state["plan_" + sku]
    if fixed:
        target = max(0, fixed)
    else:
        product = state["rate_" + sku] * state["minutes_" + zone] * state["traffic_" + zone]
        full, fraction = divmod(product, 24 * 60 * 100)
        target = state["reserve_" + sku] + full + int(fraction != 0)
    shortage = target - stock
    packs, singles = divmod(max(0, shortage), 12)
    return shortage, packs + int(singles != 0)


def exact(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is tuple and len(got) == len(want)
        for value in got:
            integer(value)
        assert got == want


def check(payload):
    assert type(payload) is tuple and len(payload) == 2
    assert len(repr(payload).encode("ascii")) <= 1 << 20
    initial, frames = payload
    names = validate_fields(initial)
    assert 1 <= len(names) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    state = dict(initial)
    direct, all_items = [], []
    calls = set()
    total_changes = headers = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert validate_fields(changes) <= names
        state.update(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total_changes += len(changes)
        all_items.extend(items)
        headers += len({item >> 32 for item in items})
        replies = []
        for item in items:
            integer(item)
            zone, sku, _ = unpack(item)
            assert all(f + sku in names for f in ("plan_", "reserve_", "rate_"))
            assert all(f + zone in names for f in ("minutes_", "traffic_"))
            log = []

            def read(field):
                assert type(field) is str and field in names
                log.append(field)
                return state[field]

            raw = workload.score(item, read)
            integer(raw)
            value = workload.post(raw)
            integer(value)
            assert (raw, value) == reference(item, state)
            calls.add(len(log))
            replies.append(value)
        direct.append(tuple(replies))
    assert 1024 <= len(all_items) <= 24000
    expected = tuple(direct)
    saved = workload.special(payload)
    exact(saved, expected)
    assert len(repr(saved).encode("ascii")) <= 1 << 20

    # The order of distinct replacements is immaterial. The order of
    # requests, including repeated reports, must be reflected in the output.
    flipped = initial[::-1], tuple((c[::-1], items[::-1]) for c, items in frames)
    exact(workload.special(flipped), tuple(row[::-1] for row in expected))
    exact(saved, expected)
    stats = (len(initial), len(frames), total_changes, len(all_items),
             len(set(all_items)), headers, tuple(sorted(calls)))
    return saved, expected, stats


def hand_case():
    # Eight hand-computed reports, repeated at different counter offsets.
    initial = (("rate_31", 120), ("traffic_31", 100), ("reserve_31", 5),
               ("minutes_31", 120), ("plan_31", 0))
    stocks = (15, 14, 3, 2, 0, 16, 3, 12)
    reports = tuple((1023 * 65536 + received) * 65536 + received - stock
                    for received in range(65535, 65519, -1) for stock in stocks)
    updates = (
        (),
        (("plan_31", 13),),
        (("reserve_31", 6), ("rate_31", 144), ("traffic_31", 150), ("minutes_31", 60)),
        (("plan_31", -1),),
        (("plan_31", 0), ("minutes_31", 0)),
        (("minutes_31", 60),),
        (("traffic_31", 151),),
        (("rate_31", 0), ("traffic_31", 65535), ("minutes_31", 65535)),
    )
    payload = initial, tuple((update, reports) for update in updates)
    # Targets are 15, 13, 13, 0, 6, 15, 16 and 6 units respectively.
    at15 = (0, 1, 1, 2, 2, 0, 1, 1)
    at13 = (0, 0, 1, 1, 2, 0, 1, 1)
    at6 = (0, 0, 1, 1, 1, 0, 1, 0)
    at16 = (1, 1, 2, 2, 2, 0, 2, 1)
    hand = (at15, at13, at13, (0,)*8, at6, at15, at16, at6)
    result, _, stats = check(payload)
    exact(result, tuple(row * 16 for row in hand))
    assert stats[-1] == (1, 3, 4, 5)


def full_schema():
    # Every product slot and nonconsecutive routes. Rotate across routes,
    # revisit them, and replace all fields together at the end.
    fields = []
    for p in range(32):
        fields.extend(((f"rate_{p}", 65535), (f"reserve_{p}", p), (f"plan_{p}", 0)))
    for r in range(1, 32, 2):
        fields.extend(((f"minutes_{r}", 65535), (f"traffic_{r}", 65535)))
    frames = []
    for i in range(8):
        items = tuple(((2 * (4 * (i % 4) + j) + 1) << 37) | (p << 32)
                      for j in range(4) for p in range(32))
        updates = ((f"plan_{i}", 0 if i % 2 else 1),)
        if i == 7:
            updates = tuple((name, 0) for name, _ in fields)
        frames.append((updates, items))
    saved, _, _ = check((tuple(fields), tuple(frames)))
    exact(saved[-1:], ((0,) * 128,))


def main():
    hand_case()
    full_schema()
    name = workload.label()
    assert type(name) is str and re.fullmatch(r"[a-zA-Z0-9 -]{1,60}", name)
    previous, stats, results = {}, [], []
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed) and workload.label() == name
        for title, payload in cases.items():
            saved, expected, values = check(payload)
            if title in previous:
                assert payload != previous[title][0] and expected != previous[title][1]
            previous[title] = payload, expected
            stats.append((seed, title, values))
            results.append((saved, expected))
    for saved, expected in results:
        exact(saved, expected)
    return tuple(stats)


if __name__ == "__main__":
    main()
