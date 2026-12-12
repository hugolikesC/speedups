"""Check the two inventory journals with the complete canonical JSON bytes."""

import json

if __package__:
    from .workload import cases
else:
    from workload import cases


def compact(value):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"),
                      allow_nan=False).encode("ascii")


def claim(container, owners):
    # All snapshots and both builds remain alive. Identity checks only detect
    # shared mutable containers. Version consistency is checked with full bytes.
    assert id(container) not in owners
    owners.add(id(container))


def payload(value, owners, depth=0):
    assert depth <= 32
    if type(value) in (dict, list):
        claim(value, owners)
        if type(value) is dict:
            assert all(type(k) is str for k in value)
            value = value.values()
        for child in value:
            payload(child, owners, depth + 1)
    elif type(value) is int:
        assert abs(value) <= 10**18
    else:
        assert value is None or type(value) in (str, bool)


def inspect(frames, owners):
    assert type(frames) is list and 12 <= len(frames) <= 36
    claim(frames, owners)
    history, previous, outputs = {}, set(), []
    returns = changes = 0
    old = {}
    for pair in frames:
        assert type(pair) is tuple and len(pair) == 2
        table, values = pair
        assert type(table) is type(values) is dict and 30 <= len(table) <= 300
        claim(table, owners)
        claim(values, owners)
        assert all(type(k) is str and type(v) is int and v >= 0 for k, v in table.items())
        active = set(values)
        assert active == set(table.values())
        returns += len((active - previous) & history.keys())
        for version, value in values.items():
            assert type(version) is int
            payload(value, owners)
            raw = compact(value)
            assert history.setdefault(version, raw) == raw
        names = sorted(table)
        direct = compact([[name, values[table[name]]] for name in names]) + b"\n"
        pairs = (b"[" + compact(name) + b"," + history[table[name]] + b"]" for name in names)
        assert direct == b"[" + b",".join(pairs) + b"]\n"
        assert direct.count(b"\n") == 1 and direct.isascii()
        outputs.append(direct)
        changes += sum(table[name] != old[name] for name in table.keys() & old.keys())
        previous, old = active, table
    assert returns > 0
    assert 60 * 1024 <= sum(map(len, outputs)) <= 14 * 1024 * 1024 // 10
    return outputs, changes, returns


def assortments(frames):
    assert len(frames) == 21
    baseline = {v["sku"]: v["price"]["cents"] for v in frames[0][1].values()}
    for table, values in frames:
        assert len(table) == 120 and len(values) <= 22
        shops = {}
        for name, version in table.items():
            shop, code = name.split("/")
            shops[shop] = shops.get(shop, 0) + 1
            label = values[version]
            assert label["sku"] == code and type(label["special"]) is bool
            assert label["pack"]["quantity"] > 0 and label["pack"]["per_carton"] > 0
            if label["special"]:
                assert label["price"]["cents"] == 85 * baseline[code] // 100
        assert len(shops) == 8 and set(shops.values()) == {15}
    base = frames[0][0]["Central/ST101"]
    assert all(base not in values for _, values in frames[4:9])
    assert frames[9][0]["Central/ST101"] == base
    pairs = [(a, b) for (a, _), (b, _) in zip(frames, frames[1:])]
    assert sum(len(a.keys() - b.keys()) for a, b in pairs) == 5
    assert sum(a == b and tuple(a) != tuple(b) for a, b in pairs) == 7


def balances(frames):
    assert len(frames) == 24
    prior = {}
    for table, values in frames:
        assert len(table) == len(values) == 80
        assert table.keys() == frames[0][0].keys()
        state = {name: values[version] for name, version in table.items()}
        shifts = {}
        for name, row in state.items():
            total, held = row["on_hand"], row["reserved"]
            assert 0 <= held <= total and row["available"] == total - held
            if prior:
                moved = total - prior[name]["on_hand"]
                booked = held - prior[name]["reserved"]
                assert abs(moved) <= 9 and abs(booked) <= 8 and not (moved and booked)
                shifts.setdefault(name.split("/")[0], []).append((moved, booked))
        for group in shifts.values():
            assert len(group) == 4 and sum(change for change, _ in group) == 0
            assert sum(change != 0 for change, _ in group) in (0, 2)
            assert sum(change != 0 for _, change in group) <= 1
        prior = state
    for name in ("ST101/B1", "ST101/B2"):
        original = frames[0][0][name]
        assert original not in frames[1][1] and frames[2][0][name] == original


def check(seed):
    first, second = cases(seed), cases(seed)
    owners = set()
    assert type(first) is type(second) is dict
    assert list(first) == list(second) == ["o-shop-assortments", "o-bin-balances"]
    for name, verify in zip(first, (assortments, balances)):
        frames = first[name]
        outputs, changes, returns = inspect(frames, owners)
        assert (outputs, changes, returns) == inspect(second[name], owners)
        assert frames == second[name]
        for (table, values), (again, rebuilt) in zip(frames, second[name]):
            assert tuple(table) == tuple(again) and tuple(values) == tuple(rebuilt)
        verify(frames)
        print(seed, name, len(frames), "snapshots,", sum(map(len, outputs)),
              "bytes,", changes, "changed bindings,", returns, "ID returns")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    for seed in (1, 2):
        check(seed)
