"""Full graph replay, independent energy accounting and exact byte checks."""
import json

if __package__:
    from .app import case, direct
else:
    from app import case, direct


def _validate(data):
    assert type(data) is tuple and len(data) == 5
    initial, nodes, targets, names, frames = data
    assert type(initial) is type(nodes) is type(targets) is type(names) is tuple
    assert type(frames) is list and 70 <= len(frames) <= 160 and frames[0] == {}
    m, n = len(initial), len(nodes)
    assert 30 <= m <= 1200 and 150 <= n <= 2600 and 20_000 <= n * len(frames) <= 160_000
    assert len(names) == len(targets) == 96
    assert all(type(name) is str for name in names) and len(set(names)) == len(names)
    assert all(type(t) is int and 0 <= t < m + n for t in targets)
    assert all(type(x) is int and 0 <= x <= 10**18 for x in initial)
    reachable = set(targets)
    for j in reversed(range(n)):
        assert type(nodes[j]) is tuple and len(nodes[j]) == 2
        fn, parents = nodes[j]
        assert callable(fn) and type(parents) is tuple
        assert all(type(p) is int and 0 <= p < m + j for p in parents)
        if m + j in reachable:
            reachable.update(parents)
    assert len(reachable) == m + n
    for edits in frames:
        assert type(edits) is dict
        for k, v in edits.items():
            assert type(k) is int and 0 <= k < m
            assert type(v) is int and 0 <= v <= 10**18


def _traverse(inputs, nodes, targets):
    values = list(inputs)
    for fn, parents in nodes:
        value = fn(*(values[p] for p in parents))
        assert type(value) is int and abs(value) <= 10**18
        values.append(value)
    return tuple(values[i] for i in targets)


def _accounting(data, report):
    """Use cumulative service and energy balance to check all named fields."""
    combined = [0] * 24
    for d in range(8):
        base = 24 + 77 * d
        arrivals, limit, bank, prior, rate = data[base:base + 5]
        loads = data[base + 5:base + 29]
        solar = data[base + 29:base + 53]
        requests = data[base + 53:base + 77]
        delivered, grid = 0, []
        for hour in range(24):
            arrivals += requests[hour]
            # Generated building loads always fit the feeder.
            capacity = min(bank, limit + solar[hour] - loads[hour])
            assert capacity >= 0
            total = min(arrivals, delivered + capacity)
            used = loads[hour] + total - delivered
            purchase = used - min(used, solar[hour])
            assert 0 <= purchase <= limit
            grid.append(purchase)
            combined[hour] += purchase
            delivered = total
        spill = sum(solar) + sum(grid) - sum(loads) - delivered
        assert spill >= 0
        energy = sum(data[h] * grid[h] for h in range(24))
        demand = (max(prior, *grid) - prior) * rate
        fields = {
            "charged_kwh": delivered, "pending_kwh": arrivals - delivered,
            "import_kwh": sum(grid), "spill_kwh": spill, "peak_kw": max(grid),
            "energy_cents": energy, "demand_cents": demand, "total_cents": energy + demand,
        }
        for key, value in fields.items():
            assert report[f"depot/{d + 1:02d}/{key}"] == value

    for hour, value in enumerate(combined):
        assert report[f"fleet/hour/{hour:02d}/import_kwh"] == value
    for key in fields:
        if key == "peak_kw":
            expected = max(combined)
        else:
            expected = sum(report[f"depot/{d:02d}/{key}"] for d in range(1, 9))
        assert report[f"fleet/{key}"] == expected
    assert report["fleet/energy_cents"] == sum(data[h] * combined[h] for h in range(24))
    assert report["fleet/total_cents"] == report["fleet/energy_cents"] + report["fleet/demand_cents"]


def _wire(names, output):
    rows = sorted(zip(names, output))
    return (json.dumps(rows, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
            + "\n").encode("ascii")


def _boundaries(data, aliases, engine):
    # Separate depot peaks in time, curtail midday solar, then disable all banks.
    initial, nodes, targets, names, _ = data
    inputs = list(initial)
    for disabled in (False, True):
        probe = list(initial)
        for d in range(8):
            start = 24 + 77 * d
            probe[start] = probe[start + 3] = 0
            probe[start + 5:start + 77] = [0] * 72
            probe[start + 29 + 12] = 100
            probe[start + 53 + d] = min(probe[start + 1], probe[start + 2])
            if disabled:
                probe[start + 2] = 0
        changes = {i: x for i, x in enumerate(probe) if x != inputs[i]}
        output = _traverse(probe, nodes, targets)
        _accounting(probe, dict(zip(names, output)))
        assert engine.apply(changes) == _wire(aliases, output)
        inputs = probe
    reset = {i: v for i, v in enumerate(initial) if v != inputs[i]}
    assert engine.apply(reset) == _wire(aliases, _traverse(initial, nodes, targets))


def _check(seed):
    data = case(seed)
    _validate(data)
    initial, nodes, targets, names, frames = data
    assert data == case(seed)
    inputs = list(initial)
    engine = direct(initial, names)
    # A second, interleaved instance checks sorting before escaping.
    prefixes = ("é/", "a\n", '"', "\\", "\U0001f50b", "\ud800")
    aliases = tuple(prefixes[i % len(prefixes)] + name for i, name in enumerate(names))
    other = direct(initial, aliases)
    origin = _wire(aliases, _traverse(initial, nodes, targets))
    retained = []
    sizes, unchanged = [], 0
    for edits in frames:
        for k, v in edits.items():
            assert inputs[k] != v
            inputs[k] = v
        outputs = _traverse(inputs, nodes, targets)
        _accounting(inputs, dict(zip(names, outputs)))
        expected = _wire(names, outputs)
        message = edits.copy()
        result = engine.apply(message)
        assert list(message.items()) == list(edits.items())
        message.clear()
        assert type(result) is bytes and result == expected
        assert other.apply({}) == origin
        if retained:
            sizes.append(len(edits))
            unchanged += result == retained[-1][0]
        retained.append((result, expected))

    assert min(sizes) <= 2 and max(sizes) > 400
    _boundaries(data, aliases, other)
    assert engine.apply({}) == retained[-1][1]
    assert all(got == want for got, want in retained)
    print(f"seed {seed}  {len(frames)} frames  {sum(len(r) for r, _ in retained)} bytes  "
          f"{sum(1 <= n <= 2 for n in sizes)} local  {sum(n > 400 for n in sizes)} broad  "
          f"{unchanged} unchanged responses")


def check():
    if not __debug__:
        raise RuntimeError("Run without -O so the assertions are active")
    for seed in (1, 2):
        _check(seed)


if __name__ == "__main__":
    check()
