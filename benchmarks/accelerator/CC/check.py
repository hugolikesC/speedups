"""Check the full ranked pipeline from scratch on every frame."""

import re

import workload


def plain_integer(value):
    return type(value) is int and abs(value) < 2**63


def fields(pairs):
    assert type(pairs) is tuple
    names = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        key, value = pair
        assert type(key) is str and re.fullmatch("[a-zA-Z0-9_]{1,32}", key)
        assert key not in names and plain_integer(value) and -1 <= value < 1440
        names.add(key)
    return names


def constraints(item, state):
    # Decode using place values, and count the five achievable buffer levels
    # independently of the first-failure convention in the raw score.
    upper, line = divmod(item, 32)
    upper, platform = divmod(upper, 16)
    tick, incoming = divmod(upper, 32)
    assert 0 <= tick < 288 and incoming < 32 and platform < 16 and line < 32
    arrival = state[f"eta_{incoming}"]
    free = state[f"free_{platform}"]
    close = state[f"cut_{line}"]
    if -1 in (arrival, free, close):
        return 0
    start = 5 * tick
    return sum(arrival + 5 + margin <= start and free + margin <= start
               and start + 15 + margin <= close for margin in range(0, 21, 5))


def direct(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    names = fields(initial)
    assert 1 <= len(names) <= 128
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    limit = workload.k()
    assert type(limit) is int and 1 <= limit <= 256
    state = dict(initial)
    answers = []
    prior = {}
    same = below = 0
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        updates, items = frame
        assert fields(updates) <= names
        state.update(updates)
        assert type(items) is tuple and max(8, limit) <= len(items) <= 2048
        total += len(items)
        tiers = []
        for item in items:
            assert plain_integer(item)
            raw = workload.score(item, state.__getitem__)
            tier = workload.post(raw)
            assert plain_integer(raw) and plain_integer(tier)
            assert tier == constraints(item, state)
            tiers.append(tier)
        ranking = sorted(range(len(items)), key=lambda p: (-tiers[p], p))
        winners = tuple(ranking[:limit])
        # Count opportunities from the fresh results, without consulting
        # the specialist. Compare with this manifest's last visit.
        if items in prior:
            old, leaders = prior[items]
            last = leaders[-1]
            boundary = (old[last], -last)
            if old == tiers:
                same += 1
                assert leaders == winners
            elif all((max(x, y), -i) < boundary
                     for i, (x, y) in enumerate(zip(old, tiers)) if x != y):
                below += 1
                assert leaders == winners
        prior[items] = (tiers, winners)
        answers.append(winners)
    assert 1024 <= total <= 24_000
    return tuple(answers), same, below


def verify(payload, name):
    before = repr(payload)
    assert len(before.encode("ascii")) <= 1_048_576
    expected, same, below = direct(payload)
    actual = workload.special(payload)
    assert repr(payload) == before
    assert type(actual) is tuple and len(actual) == len(expected)
    assert len(repr(actual).encode("ascii")) <= 1_048_576
    for n, (received, wanted) in enumerate(zip(actual, expected)):
        assert type(received) is tuple and all(plain_integer(i) for i in received)
        assert received == wanted, (name, n, received, wanted)
    frames = payload[1]
    print(name, "frames", len(frames), "items", sum(len(items) for _, items in frames),
          "orders", len({items for _, items in frames}), "lists", len(set(actual)),
          "same_tiers", same, "edits_below_cutoff", below)
    return actual, expected


def ticket(tick, incoming, platform, line):
    return ((tick * 32 + incoming) * 16 + platform) * 32 + line


def hand_case():
    # At 08:20 the first manifest has tiers 0,5,1,2,2,5,1,4,2,1.
    initial = (("eta_0", 475), ("eta_1", 490), ("eta_2", 496),
               ("free_0", 480), ("free_1", 491), ("cut_0", 540),
               ("cut_1", 519), ("cut_2", 530), ("cut_3", 515))
    options = tuple(ticket(100, i, p, o) for i, p, o in
                    ((2, 0, 0), (0, 0, 0), (0, 0, 1), (1, 0, 0), (0, 1, 0),
                     (0, 0, 0), (1, 1, 1), (0, 0, 2), (0, 1, 2), (0, 0, 3)))
    tied = (options[0],) * 1024
    frames = (
        ((), options),
        ((("free_0", -1),), tied),
        ((), options),
        ((("cut_1", 514),), options),
        ((("free_1", -1),), options),
        ((("cut_1", 519), ("free_0", 480), ("free_1", 491)), options),
        ((("eta_1", 489),), options),
        ((("eta_1", 490),), options),
    )
    base = (1, 5, 7, 3, 4, 8, 2, 6)
    first = tuple(range(8))
    expected = (base, first, (4, 8, 6, 0, 1, 2, 3, 5), (4, 8, 0, 1, 2, 3, 5, 6),
                first, base, base, base)
    actual, reference = verify((initial, frames), "hand")
    assert actual == expected == reference

    # The raw callback must stop at the first failed requirement.
    state = dict(initial)
    seen = []

    def read(field):
        seen.append(field)
        return state[field]

    assert workload.score(options[0], read) == -1 and seen == ["eta_2"]
    seen.clear()
    state["free_0"] = -1
    assert workload.score(options[1], read) == -1 and seen == ["eta_0", "free_0"]
    seen.clear()
    state["free_0"] = 480
    assert workload.score(options[1], read) == 20
    assert seen == ["eta_0", "free_0", "cut_0"]


def boundary_case():
    initial = (("eta_0", 450), ("free_0", 450), ("cut_0", 555),
               ("eta_31", 0), ("free_15", 0), ("cut_31", 1439))
    row = tuple(ticket(t, a, b, d) for t in (0, 1, 99, 100, 101, 283, 287)
                for a in (0, 31) for b in (0, 15) for d in (0, 31))
    frames = []
    for margin in (-2, -1, 0, 1, 4, 5, 6, 9, 10, 14, 15, 19, 20, 21):
        changes = (("eta_0", 495 - margin), ("free_0", 500 - margin),
                   ("cut_0", 515 + margin))
        frames.append((changes, row * 2))
        frames.append(((), row[::-1] * 2))
    frames.append(((("eta_31", -1), ("cut_31", -1)), row * 2))
    frames.append(((("eta_31", 0), ("cut_31", 1439)), row * 2))
    return verify((initial, tuple(frames)), "boundaries")


def main():
    label = workload.label()
    assert type(label) is str and re.fullmatch("[A-Za-z0-9 -]{1,60}", label)
    assert workload.k() == 8
    prior = None
    saved = []
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert workload.label() == label and workload.k() == 8
        assert cases == workload.cases(seed)
        for kind, payload in cases.items():
            if prior is not None:
                assert prior[kind][0] != payload[0] and prior[kind][1] != payload[1]
            saved.append(verify(payload, f"seed {seed} {kind}"))
            # Later revisions cannot affect replies to a shorter stream.
            prefix = (payload[0], payload[1][:16])
            assert workload.special(prefix) == saved[-1][1][:16]
        prior = cases
    hand_case()
    saved.append(boundary_case())
    assert all(actual == expected for actual, expected in saved)
    print("PASS")


if __name__ == "__main__":
    main()
