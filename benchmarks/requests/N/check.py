"""Compare nested questions with two independent full planning calculations."""

from workload import cases


def _round_up(n, d):
    return -(-n // d)


def _menu(x):
    lots = [x[i:i + 3] for i in range(0, 144, 3)]
    capacity = [(grams or 0) * usable // 1000 for grams, usable, _ in lots]
    batches, needs, choices, costs, quotes, labels = [], [], [], [], [], []
    for r in range(32):
        portions, size = x[144 + 2 * r:146 + 2 * r]
        runs = _round_up(portions, size)
        batches.append(runs)
        label = "listed"
        for i in range(208 + 8 * r, 216 + 8 * r, 2):
            first, grams = x[i:i + 2]
            needs.append(grams * runs)
            # Test raw stock directly, without consulting the capacity table.
            for candidate in (first, first + 1):
                raw, usable, price = lots[candidate]
                gross = _round_up(1000 * grams * runs, usable)
                if raw is not None and raw >= gross:
                    choices.append(candidate)
                    costs.append(_round_up(gross * price, 1000))
                    if candidate != first:
                        label = "substitute"
                    break
            else:
                choices.append(None)
                costs.append(None)
        blocked = None in costs[-4:]
        quotes.append(None if blocked else sum(costs[-4:]))
        labels.append("blocked" if blocked else label)
    return capacity + batches + needs + choices + costs + quotes + labels


def _plant(x):
    bottles, fills, runs, sources, doses = [], [], [], [], []
    draw = [0] * 13
    for b in range(24):
        cases_needed = 0
        for s, units in enumerate((24, 12, 6)):
            i = 6 * b + 2 * s
            cases_for_sku = max(0, _round_up(x[i] - x[i + 1], units))
            cases_needed += cases_for_sku
            bottles.append(cases_for_sku * units)
        # All three case formats hold six litres.
        fill = cases_needed * 6000
        fills.append(fill)
        tank, net_yield, variant, dose_a, dose_b = x[144 + 5 * b:149 + 5 * b]
        n = max(0, _round_up(fill - tank, net_yield))
        runs.append(n)
        material = 2 * (b // 4) + variant
        rate = (dose_a, dose_b)[variant]
        sources.append(material if n else None)
        doses.append(n * rate)
        draw[material] += n * rate
        draw[-1] += n * (60000 - rate)
    assert sum(draw) == 60000 * sum(runs)
    buys, left = [], []
    for m, total in enumerate(draw):
        stock, pack = x[264 + 2 * m:266 + 2 * m]
        quantity = max(0, _round_up(total - stock, pack))
        buys.append(quantity)
        left.append(stock + quantity * pack - total)
        assert left[-1] >= 0 and (quantity == 0 or left[-1] < pack)
    return bottles + fills + runs + sources + doses + draw + buys + left


def _scalar(v):
    if type(v) in (str, bytes):
        return len(v) <= 2048
    return v is None or (type(v) is int and abs(v) <= 10**18)


def _verify(x, compute, requests, expected):
    memo = {}
    depth = {}

    def read(i):
        assert type(i) is int and 0 <= i < len(x)
        return x[i]

    def visit(q):
        assert type(q) is int and 0 <= q < len(expected)
        if q not in memo:
            depth[q] = 1

            def child(p):
                assert type(p) is int and 0 <= p < q
                value = visit(p)
                depth[q] = max(depth[q], depth[p] + 1)
                return value

            result = compute(q, read, child)
            assert _scalar(result) and type(result) is type(expected[q])
            assert result == expected[q], (q, result, expected[q])
            memo[q] = result
        return memo[q]

    actual = tuple(visit(q) for q in requests)
    assert actual == tuple(expected[q] for q in requests)
    reached = len(memo)
    for q in range(len(expected)):
        visit(q)  # check dormant questions separately from demand counts
    assert max(depth.values()) <= 24
    return reached


def _replay(sample, reference):
    assert type(sample) is tuple
    initial, count, compute, frames = sample
    assert type(initial) is tuple and 60 <= len(initial) <= 800 and all(map(_scalar, initial))
    assert type(count) is int and 150 <= count <= 2000
    assert type(frames) is list and 60 <= len(frames) <= 160
    assert any(edits and not req for edits, req in frames)
    assert any(len(req) > len(set(req)) for _, req in frames)
    x = list(initial)
    previous = None
    requests = reached = input_changes = answer_changes = 0
    for frame in frames:
        assert type(frame) is tuple
        edits, req = frame
        assert type(edits) is dict and type(req) is tuple and len(req) <= 200
        for i, v in edits.items():
            assert type(i) is int and 0 <= i < len(x) and _scalar(v)
            if previous is not None:
                input_changes += x[i] != v
            x[i] = v
        expected = reference(x)
        assert len(expected) == count
        requests += len(req)
        reached += _verify(x, compute, req, expected)
        if previous is not None:
            answer_changes += sum(a != b for a, b in zip(previous, expected))
        previous = expected
    assert 2000 <= requests <= 20000 and 12000 <= reached <= 120000
    print(f"{requests} requests, {reached} reached pairs, "
          f"{input_changes} input changes, {answer_changes} changes across all questions")


def _dependencies(compute, q, x, answers):
    """Record just the immediate edges, using known child values."""
    reads, children = set(), set()

    def read(i):
        reads.add(i)
        return x[i]

    def ask(p):
        children.add(p)
        return answers[p]

    assert compute(q, read, ask) == answers[q]
    return reads, children


def _switches(menu, plant):
    # Lot zero and its alternate initially give the same price.
    initial, _, compute, _ = menu
    x = list(initial)
    x[:6] = [100, 1000, 1000, 100, 1000, 1000]
    x[144:146] = [12, 12]
    x[208:210] = [0, 100]
    for slot, v, lot, cents in ((0, 100, 0, 100), (0, 99, 1, 100), (5, 1001, 1, 101),
                               (2, 900, 1, 101), (3, None, None, None), (0, 100, 0, 90)):
        x[slot] = v
        answers = _menu(x)
        assert (answers[208], answers[336]) == (lot, cents)
        _verify(x, compute, (336, 208, 336), answers)
        reads, _ = _dependencies(compute, 336, x, answers)
        assert reads == (set() if lot is None else {3 * lot + 1, 3 * lot + 2})
        _, children = _dependencies(compute, 208, x, answers)
        assert children == ({80, 0} if lot == 0 else {80, 0, 1})

    # One case, an exactly sufficient tank, then a one-millilitre shortfall.
    initial, _, compute, _ = plant
    x = list(initial)
    x[:144] = [0] * 144
    x[0] = 1
    x[144:149] = [6000, 55000, 0, 5000, 6000]
    x[264:268] = [0, 5000, 0, 5000]
    for tank, variant, a, b in ((6000, 0, 0, 0), (5999, 0, 1, 0), (5999, 1, 0, 2)):
        x[144], x[146] = tank, variant
        answers = _plant(x)
        assert answers[181:183] == [a, b]
        _verify(x, compute, (182, 181, 182), answers)
        reads, _ = _dependencies(compute, 144, x, answers)
        assert reads == (set() if tank == 6000 else {147 + variant})
        for material, packs in enumerate((a, b)):
            _, children = _dependencies(compute, 168 + material, x, answers)
            assert (144 in children) == (packs > 0)


def main():
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    for seed in (1, 2):
        samples = cases(seed)
        assert type(samples) is dict and samples == cases(seed)
        assert set(samples) == {"kitchen-quotes", "bottling-orders"}
        for name, reference in (("kitchen-quotes", _menu), ("bottling-orders", _plant)):
            print(f"seed {seed} {name}", end="  ")
            _replay(samples[name], reference)
        _switches(samples["kitchen-quotes"], samples["bottling-orders"])


if __name__ == "__main__":
    main()
