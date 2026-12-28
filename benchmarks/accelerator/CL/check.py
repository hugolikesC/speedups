"""Direct frame evaluation and independent checks for the catalogue preview."""

import re

import workload


def bounds():
    spec = {"sizes": (0, 63), "retiring": (0, 255), "clearance": (0, 10000)}
    for style in range(12):
        spec[f"price_{style}"] = (1, 100000)
        spec[f"rate_{style}"] = (0, 10000)
    for i in range(96):
        spec[f"stock_{i}"] = (0, 63)
    return spec


def integer(x):
    return type(x) is int and abs(x) < 2**63


def check_payload(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    spec = bounds()

    def fields(entries):
        assert type(entries) is tuple
        seen = set()
        for pair in entries:
            assert type(pair) is tuple and len(pair) == 2
            name, value = pair
            assert type(name) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", name)
            assert name in spec and name not in seen
            low, high = spec[name]
            assert integer(value) and low <= value <= high
            seen.add(name)
        return seen

    assert fields(initial) == set(spec) and 1 <= len(initial) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    count = workload.k()
    assert integer(count) and 1 <= count <= 256
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        fields(changes)
        assert type(items) is tuple and max(8, count) <= len(items) <= 2048
        assert all(integer(i) and 0 <= i < 96 for i in items)
        total += len(items)
    assert 1024 <= total <= 24000
    assert len(repr(payload).encode("ascii")) <= 2**20


def rule(i, state):
    # Check money and tier boundaries with quotient and remainder.
    if state[f"stock_{i}"] & state["sizes"] == 0:
        return -1, 0
    style = i // 8
    outlet = (state["retiring"] >> (i % 8)) & 1
    rate = state["clearance"] if outlet else state[f"rate_{style}"]
    cents, fraction = divmod(state[f"price_{style}"] * rate, 10000)
    if fraction >= 5000:
        cents += 1
    return cents, 1 + sum(cents >= cut for cut in range(500, 10001, 500))


def fresh(payload):
    initial, frames = payload
    state = dict(initial)
    answers = []
    prev = None
    equal_tiers = certified = changed = reads = 0

    def read(name):
        nonlocal reads
        assert type(name) is str and name in state
        reads += 1
        return state[name]

    for changes, items in frames:
        state.update(changes)
        tiers = []
        for item in items:
            score = workload.score(item, read)
            tier = workload.post(score)
            assert integer(score) and integer(tier)
            assert (score, tier) == rule(item, state)
            tiers.append(tier)
        answer = tuple(sorted(range(len(items)), key=lambda p: (-tiers[p], p))[:workload.k()])
        if prev is not None:
            changed += answer != answers[-1]
            equal_tiers += tiers == prev
            floor = prev[answers[-1][-1]]
            if len(prev) == len(tiers) and all(
                    old == new or max(old, new) < floor for old, new in zip(prev, tiers)):
                certified += 1
                assert answer == answers[-1]
        answers.append(answer)
        prev = tiers
    return tuple(answers), (reads, changed, equal_tiers, certified)


def exact(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    assert len(repr(actual).encode("ascii")) <= 2**20
    for f, (got, want) in enumerate(zip(actual, expected)):
        assert type(got) is tuple and len(got) == workload.k()
        assert all(integer(i) for i in got)
        assert got == want, (f, got, want)


def check(payload):
    check_payload(payload)
    expected, counts = fresh(payload)
    result = workload.special(payload)
    exact(result, expected)
    # The order of distinct replacements cannot affect a completed frame.
    initial, frames = payload
    reversed_fields = initial[::-1], tuple((changes[::-1], items) for changes, items in frames)
    exact(workload.special(reversed_fields), expected)
    exact(result, expected)
    return result, counts


def edges():
    state = {name: low for name, (low, high) in bounds().items()}
    state.update(sizes=1, retiring=2, clearance=5000)
    state.update((f"stock_{i}", 1) for i in range(96))
    state.update(stock_3=0, price_0=10000, rate_0=2500, price_1=20000, rate_1=1000,
                 price_2=1000)
    initial = tuple(state.items())
    small = (0, 1, 8, 9, 16, 3, 8, 1, 2, 17)
    full = tuple(range(96)) * 2
    frames = (
        ((), small),
        ((("stock_9", 0), ("rate_0", 0), ("stock_3", 3), ("stock_8", 2),
          ("clearance", 2500)), small),
        ((("sizes", 2),), small),
        ((("rate_0", 5000), ("price_0", 999), ("stock_0", 2)), full),
        ((("price_0", 998),), full[::-1]),
        ((("sizes", 0),), full),
        ((("retiring", 255), ("clearance", 10000), ("price_0", 100000)), full),
        ((("sizes", 63),), full),
        ((), (0,) * 8),
        ((), (95, 8, 9, 8) * 512),
    )
    result, _ = check((initial, frames))
    assert result[:3] == ((3, 1, 7, 0, 8, 2, 6, 9),
                          (1, 7, 0, 4, 5, 8, 9, 2),
                          (2, 6, 5, 0, 1, 3, 4, 7))
    assert result[5] == result[6] == result[8] == tuple(range(8))

    # Seven fixed leaders. An earlier tie at the boundary must displace
    # the eighth winner, even when the old winners' own tiers do not move.
    fixed = (9,) * 7
    variants = ((16, 0, 8), (2, 0, 8), (2, 16, 8), (2, 16, 16), (3, 16, 8),
                (3, 2, 8), (3, 3, 3), (3, 3, 16), (3, 3, 8))
    ties = tuple(((), (a,) + fixed + (b, c) + (3,) * 118) for a, b, c in variants)
    result, counts = check((initial, ties))
    assert result == tuple(tuple(range(1, 8)) + (p,) for p in (8, 0, 0, 0, 9, 8, 0, 9, 9))
    assert counts[-1] == 1  # Only the change strictly below the cutoff qualifies.

    # Check both sides of the bulk refresh threshold, simultaneous field
    # changes, duplicate placements, ties and hidden updates becoming visible.
    limits = tuple(bounds().items())
    stress = []
    for f in range(48):
        changes = []
        for j in range((123, 23, 24, 1, 0, 7)[f % 6]):
            name, (lo, hi) = limits[(11 * f + 19 * j) % len(limits)]
            changes.append((name, lo + (997 * j + 113 * f) % (hi - lo + 1)))
        items = tuple((37 * i + f) % 96 for i in range(123 + f))
        stress.append((tuple(changes), items))
    check((initial, tuple(stress)))
    print("Hand example, cutoff ties and 48-frame replacement stress check passed")


def main():
    title = workload.label()
    assert type(title) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", title)
    assert workload.k() == 8
    edges()
    earlier = {}
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed)
        for name, payload in cases.items():
            if name in earlier:
                assert payload[0] != earlier[name][0] and payload[1] != earlier[name][1]
            result, (reads, changed, equal_tiers, certified) = check(payload)
            initial, frames = payload
            positions = sum(len(items) for _, items in frames)
            replacements = sum(len(changes) for changes, _ in frames)
            max_delta = max(max(len(old), len(new)) - sum(a == b for a, b in zip(old, new))
                            for (_, old), (_, new) in zip(frames, frames[1:]))
            assert max_delta <= (4 if name == "ordinary" else 28)
            assert changed > 0
            assert workload.label() == title and workload.k() == 8
            print(f"seed={seed} {name} frames={len(result)} items={positions} "
                  f"changes={replacements} max_position_edits={max_delta} "
                  f"direct_reads={reads} rank_changes={changed} "
                  f"unchanged_tiers={equal_tiers} cutoff_reuse={certified}")
            earlier[name] = payload
    print("All checks passed")


if __name__ == "__main__":
    main()
