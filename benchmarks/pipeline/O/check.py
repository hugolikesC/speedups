"""Check a full graph traversal, the business rules and exact report bytes."""

import json

if __package__:
    from .app import case, direct
else:
    from app import case, direct


def check_layout(initial, nodes, targets, names, frames):
    assert all(type(x) is tuple for x in (initial, nodes, targets, names))
    assert len(initial) == 408 and len(nodes) == 442
    assert len(names) == len(targets) == len(set(names)) == 138
    assert all(type(name) is str for name in names)
    assert type(frames) is list and len(frames) == 112 and frames[0] == {}
    size = len(initial) + len(nodes)
    assert all(type(t) is int and 0 <= t < size for t in targets)
    needed = set(targets)
    for j in reversed(range(len(nodes))):
        index = len(initial) + j
        fn, parents = nodes[j]
        assert callable(fn) and type(parents) is tuple
        assert all(type(p) is int and 0 <= p < index for p in parents)
        assert index in needed
        needed.update(parents)
    assert len(needed) == size
    for edits in frames:
        assert type(edits) is dict and len(edits) <= 3
        assert all(type(k) is int and 0 <= k < len(initial) for k in edits)


def check_plan(stock, out):
    """Prove minimality directly from coverage, without a rounding formula."""
    proposed = ready = 0
    for line in range(8):
        base = 51 * line
        pack, unit_cost, minimum = stock[base:base + 3]
        assert min(pack, unit_cost, minimum) > 0
        orders = out[17 * line:17 * line + 17]
        deficits = 0
        for i, cartons in enumerate(orders[:12]):
            pos = base + 3 + 4 * i
            hand, inbound, demand, buffer = stock[pos:pos + 4]
            assert inbound % pack == 0
            supply = hand + inbound
            covered = supply + pack * cartons
            assert cartons >= 0 and covered >= demand + buffer
            assert cartons == 0 or covered - pack < demand + buffer
            if supply < demand:
                deficits += 1
        count = sum(orders[:12])
        cost = count * pack * unit_cost
        assert orders[12:15] == (count, cost, deficits)
        if count == 0:
            assert orders[15:] == (0, None)
        elif cost < minimum:
            assert orders[15:] == (minimum - cost, "hold")
        else:
            assert orders[15:] == (0, "ready")
            ready += cost
        proposed += cost
    assert out[-2:] == (proposed, ready)


def traverse(stock, nodes, targets):
    assert all(type(x) is int and 0 <= x <= 10**18 for x in stock)
    values = stock.copy()
    for fn, parents in nodes:
        x = fn(*(values[i] for i in parents))
        assert x is None or type(x) is str or (type(x) is int and abs(x) <= 10**18)
        values.append(x)
    out = tuple(values[t] for t in targets)
    check_plan(stock, out)
    return out


def replay(initial, nodes, targets, names, frames):
    planner = direct(initial, names)
    stock = list(initial)
    retained = []
    for frame in frames:
        edits = frame.copy()
        for k, v in edits.items():
            stock[k] = v
        out = traverse(stock, nodes, targets)
        rows = sorted(zip(names, out))
        body = json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
        expected = (body + "\n").encode("ascii")
        actual = planner.apply(edits)
        assert edits == frame and type(actual) is bytes and actual == expected
        retained.append((actual, expected))
        edits.clear()
        yield out
    assert all(actual == expected for actual, expected in retained)


def check_seed(seed):
    fixture = case(seed)
    assert fixture == case(seed)
    check_layout(*fixture)
    reports = list(replay(*fixture))
    changes = [sum(a != b for a, b in zip(old, new))
               for old, new in zip(reports, reports[1:])]
    initial, _, _, _, frames = fixture
    stock = list(initial)
    idle = 0
    for frame, diff in zip(frames[1:], changes):
        if all(stock[k] == v for k, v in frame.items()):
            assert diff == 0
            idle += 1
        for k, v in frame.items():
            stock[k] = v
    assert 0 < idle < changes.count(0) < len(changes)
    print(f"seed {seed} passed {len(reports)} reports, {idle} idle updates, "
          f"{changes.count(0)} unchanged reports, {sum(changes)} changed fields")


def check_boundaries():
    initial, nodes, targets, names, _ = case(1)
    # Replace one line with identical shades just meeting the closing buffer.
    stock = (5, 200, 1000) + (25, 0, 20, 5) * 12 + initial[51:]
    edits = [{}, {3: 20}, {3: 14, 4: 5, 2: 2001}, {3: 19, 4: 0}, {2: 2000}, {}]
    out = list(replay(stock, nodes, targets, names, edits))
    assert out[0][12:17] == (0, 0, 0, 0, None)
    assert out[1][12:17] == (1, 1000, 0, 0, "ready")
    assert out[2][12:17] == (2, 2000, 1, 1, "hold")
    assert out[2] == out[3]  # Receipt moves one carton from inbound to on hand.
    assert out[4][12:17] == (2, 2000, 1, 0, "ready")
    assert out[4] == out[5]


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable checks")
    for seed in (1, 2):
        check_seed(seed)
    check_boundaries()
    print("carton, receipt and minimum boundaries passed")
