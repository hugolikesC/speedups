"""Fresh per-ticket evaluation, a separate time calculation and ordering checks."""

import workload


def integer(value):
    assert type(value) is int and abs(value) < 2**63


def field(name):
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 32
    assert all(c.isalnum() or c == "_" for c in name)


def bounded(value):
    text = repr(value)
    assert text.isascii() and len(text) <= 1048576


def inspect_pairs(pairs, state):
    assert type(pairs) is tuple
    seen = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        name, value = pair
        field(name)
        integer(value)
        assert name not in seen and (state is None or name in state)
        seen.add(name)
        assert value >= 0
        if name.endswith("_stock"):
            assert value <= 3
        if name.endswith(("_single", "_duplex")):
            assert value > 0


def independent(code, state):
    # Work from bundle units, charging a final partial second if necessary.
    mode, size = divmod(code, 4)
    destination, duplex = divmod(mode, 2)
    press, paper = divmod(destination, 4)
    prefix = "ABCDEF"[press] + "_"
    rate = prefix + ("duplex" if duplex else "single")
    duration, remainder = divmod((1500, 3000, 6000, 15000)[size], state[rate])
    if remainder:
        duration += 1
    duration += state[prefix + "ready"]
    needed = [prefix + "ready", prefix + "stock", rate]
    if state[prefix + "stock"] != paper:
        duration += state[prefix + "swap"]
        needed.append(prefix + "swap")
    return duration, max(-121, -duration // 60), set(needed)


def validate_reply(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for frame, want in zip(actual, expected):
        assert type(frame) is tuple and len(frame) == workload.k()
        assert all(type(position) is int for position in frame)
        assert frame == want, (frame, want)
    bounded(actual)


def contenders(values, floor):
    return tuple((i, value) for i, value in enumerate(values) if value >= floor)


def verify(payload):
    bounded(payload)
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    inspect_pairs(initial, None)
    assert 1 <= len(initial) <= 128
    state = dict(initial)
    assert set(state) == {press + "_" + suffix for press in "ABCDEF"
                          for suffix in ("ready", "stock", "swap", "single", "duplex")}
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    k = workload.k()
    integer(k)
    assert 1 <= k <= 256
    expected = []
    total = unchanged = certified = groups = 0
    previous = None
    reads = []

    def read(name):
        reads.append(name)
        return state[name]

    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        inspect_pairs(changes, state)
        groups += 6 if previous is None else len({name[0] for name, value in changes
                                                 if state[name] != value})
        state.update(changes)
        assert type(items) is tuple and 8 <= len(items) <= 2048 and k <= len(items)
        total += len(items)
        values = []
        for item in items:
            integer(item)
            assert 0 <= item < 192
            reads.clear()
            raw = workload.score(item, read)
            value = workload.post(raw)
            integer(raw)
            integer(value)
            seconds, priority, needed = independent(item, state)
            assert raw == seconds and value == priority and set(reads) == needed
            values.append(value)

        winner = tuple(sorted(range(len(items)), key=lambda j: (-values[j], j))[:k])
        if previous is not None:
            prior = expected[-1]
            unchanged += winner == prior
            floor = previous[prior[-1]]
            if contenders(values, floor) == contenders(previous, floor):
                assert winner == prior
                certified += 1
        expected.append(winner)
        previous = values
    assert 1024 <= total <= 24000
    expected = tuple(expected)
    actual = workload.special(payload)
    validate_reply(actual, expected)
    return actual, expected, (total, groups, certified, unchanged)


def setup():
    pairs = []
    for press in "ABCDEF":
        pairs.extend(((press + "_ready", 300), (press + "_stock", 0),
                      (press + "_swap", 120), (press + "_single", 50),
                      (press + "_duplex", 25)))
    return tuple(reversed(pairs))


def hand_case():
    # Later press B tickets pad the queue without displacing the leading eight.
    front = (3, 0, 8, 1, 2, 0, 4, 5, 9, 32, 12)
    queue = front + (32,) * 117
    frames = (
        ((("A_ready", 0),), queue),
        ((("A_stock", 1),), queue),
        ((("A_swap", 0),), queue),
        ((), queue),
        ((("B_ready", 301),), queue + (35,) * 7),
        ((), queue[:-7]),
        ((), (32,) + queue),
        ((), queue[::-1]),
    )
    result, _, _ = verify((setup(), frames))
    assert result[0] == (1, 3, 5, 6, 4, 7, 2, 8)
    assert result[1] == (2, 8, 10, 1, 3, 5, 6, 4)
    assert result[2] == result[3] == result[4] == result[5] == (1, 2, 3, 5, 6, 8, 10, 4)


def edges():
    cards = tuple(range(192))
    late = tuple((p + "_ready", 9000) for p in "ABCDEF")
    frames = (
        ((), cards),
        ((("F_single", 37), ("A_ready", 1), ("F_stock", 3)), cards[::-1]),
        ((("D_ready", 0), ("D_swap", 0), ("D_duplex", 17)), cards[92:] + cards[:92]),
        (late, cards),
        ((("F_ready", 0), ("F_duplex", 200)), (191,) * 8),
        ((("F_ready", 0),), cards),
        ((("A_stock", 3), ("F_stock", 0)), cards),
        ((), cards + cards[:40]),
    )
    result, _, _ = verify((setup(), frames))
    assert result[3] == result[4] == tuple(range(8))
    assert tuple(map(workload.post, (1, 59, 60, 61, 7200, 7201, 9000))) == (
        -1, -1, -1, -2, -120, -121, -121)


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
        for kind, payload in jobs.items():
            if previous is not None:
                assert payload != previous[kind]
            actual, expected, diagnostics = verify(payload)
            saved.append((actual, expected))
            tickets, groups, certified, unchanged = diagnostics
            print(seed, kind, len(actual), "frames", tickets, "tickets",
                  groups, "press rebuilds", certified, "certified", unchanged, "unchanged")
        assert workload.cases(seed) == jobs
        previous = jobs
    hand_case()
    edges()
    for actual, expected in saved:
        validate_reply(actual, expected)
    print("PASS direct framing, independent score formula, hand case, edges and saved replies")


if __name__ == "__main__":
    main()
