"""Check complete pagination rankings against fresh scores and stable sorting."""

import re

import workload


def number(x):
    assert type(x) is int and abs(x) < 2**63


def validate_fields(pairs):
    assert type(pairs) is tuple
    names = set()
    for pair in pairs:
        assert type(pair) is tuple and len(pair) == 2
        name, value = pair
        assert type(name) is str and re.fullmatch(r"[A-Za-z0-9_]{1,32}", name)
        assert name not in names
        names.add(name)
        number(value)
        if name == "visible" or name.startswith("side_"):
            assert value in (0, 1)
        elif name in ("leading", "below", "beside"):
            assert value > 0
        else:
            assert value >= 0
    return names


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    names = validate_fields(initial)
    assert 1 <= len(names) <= 128
    required = {"visible", "leading", "below", "beside", "gap"}
    required.update("%s_%d" % (field, i) for i in range(32)
                    for field in ("art", "text", "side"))
    assert names == required
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    k = workload.k()
    assert type(k) is int and 1 <= k <= 256
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert validate_fields(changes) <= names
        assert type(items) is tuple and max(8, k) <= len(items) <= 2048
        total += len(items)
        for item in items:
            number(item)
            assert 0 <= item < 8192
    assert 1024 <= total <= 24000
    assert len(repr(payload).encode("ascii")) <= 1048576
    return total


def expected_points(item, fields):
    free, slot = divmod(item, 32)
    required = fields["art_%d" % slot]
    chars = fields["text_%d" % slot]
    if chars and fields["visible"]:
        in_margin = fields["side_%d" % slot]
        capacity = fields["beside"] if in_margin else fields["below"]
        whole, partial = divmod(chars, capacity)
        extra = (whole + int(partial != 0)) * fields["leading"]
        if in_margin:
            if extra > required:
                required = extra
        else:
            required += extra + fields["gap"]
    return required - 12 * free


def direct(payload):
    initial, frames = payload
    current = dict(initial)
    outputs = []
    ties = 0
    for changes, items in frames:
        current.update(changes)
        bands = []
        for item in items:
            points = workload.score(item, current.__getitem__)
            number(points)
            assert points == expected_points(item, current)
            band = workload.post(points)
            number(band)
            assert band == -((-points) // 12)
            bands.append(band)
        order = sorted(range(len(items)), key=bands.__getitem__, reverse=True)
        size = workload.k()
        outputs.append(tuple(order[:size]))
        if len(order) > size and bands[order[size - 1]] == bands[order[size]]:
            ties += 1
    return tuple(outputs), ties


def verify(payload, result, expected):
    assert type(result) is tuple and len(result) == len(payload[1])
    assert len(repr(result).encode("ascii")) <= 1048576
    for (_, items), answer, want in zip(payload[1], result, expected):
        assert type(answer) is tuple and len(answer) == workload.k()
        assert all(type(pos) is int and 0 <= pos < len(items) for pos in answer)
        assert len(set(answer)) == len(answer)
        assert answer == want, (answer, want)
    assert result == expected


def hand():
    settings = [("visible", 1), ("below", 10), ("beside", 5), ("leading", 12), ("gap", 3)]
    for i in range(32):
        art = 36 if i == 1 else 13 if i == 3 else 24
        settings.extend((("art_%d" % i, art), ("text_%d" % i, 10 if i < 2 else 0),
                         ("side_%d" % i, int(i == 1))))
    # Ten contenders. Distant placements with fifty free lines fill the
    # remaining slots. Positions 1 and 5 refer to the same figure and gap.
    items = (0, 33, 32, 2, 96, 33, 65, 35, 1, 34) + (50 * 32 + 31,) * 118
    all_equal = (0,) * 128
    frames = (
        ((), items),
        ((("visible", 0),), items),
        ((("text_1", 25), ("text_0", 11), ("gap", 7)), items),
        ((("visible", 1),), items),
        ((("text_1", 0),), items),
        ((), all_equal),
        ((("art_0", 77),), all_equal),
        ((("art_0", 24),), tuple(list(items))),
    )
    payload = tuple(reversed(settings)), frames
    validate(payload)
    answer, ties = direct(payload)
    assert ties
    assert answer[:5] == (
        (0, 2, 8, 1, 3, 5, 4, 6),
        (8, 0, 1, 3, 5, 2, 6, 7),
        (8, 0, 1, 3, 5, 2, 6, 7),
        (0, 8, 1, 2, 5, 6, 3, 4),
        (0, 2, 8, 1, 3, 4, 5, 6),
    )
    assert answer[5] == answer[6] == tuple(range(8))
    assert answer[7] == answer[4]
    verify(payload, workload.special(payload), answer)

    # Move figures across the cutoff in both directions. Include the
    # smallest and largest frame lengths, repeated values and negative scores.
    wide = tuple(32 * (i % 256) + ((i // 3) % 32) for i in range(2048))
    short = tuple(reversed(items[:8]))
    jobs = []
    for i in range(8):
        changes = (("art_31", (i % 2) * 200), ("art_2", i * 13), ("side_0", i % 2))
        jobs.append((changes, short if i in (1, 2) else wide))
    alternate = tuple(settings), tuple(jobs)
    validate(alternate)
    verify(alternate, workload.special(alternate), direct(alternate)[0])

    # A tie with the eighth score enters at position 0 but loses at 9.
    fringe = (2,) + (4,) * 8 + (3,) + (8191,) * 118
    updates = ((0, 12), (0, 13), (12, 24), (13, 24),
               (24, 24), (0, 25), (0, 24), (13, 25))
    steps = tuple(((("art_2", left), ("art_3", right)), fringe)
                  for left, right in updates)
    boundary = tuple(settings), steps
    validate(boundary)
    middle, early = tuple(range(1, 9)), tuple(range(8))
    exact = (middle, middle, middle, early, early,
             (9,) + middle[:7], middle, (9,) + early[:7])
    assert direct(boundary)[0] == exact
    verify(boundary, workload.special(boundary), exact)


def main():
    name = workload.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    assert workload.k() == 8
    hand()
    saved = []
    prior = None
    for seed in (1, 2):
        streams = workload.cases(seed)
        assert workload.label() == name and workload.k() == 8
        assert type(streams) is dict and tuple(streams) == ("ordinary", "adverse")
        assert streams == workload.cases(seed)
        for kind, payload in streams.items():
            if prior is not None:
                assert prior[kind] != payload
            count = validate(payload)
            expected, ties = direct(payload)
            result = workload.special(payload)
            verify(payload, result, expected)
            prefix = payload[0], payload[1][:12]
            validate(prefix)
            verify(prefix, workload.special(prefix), expected[:12])
            saved.append((payload, result, expected))
            print(seed, kind, "frames", len(result), "items", count,
                  "distinct layouts", len({items for _, items in payload[1]}),
                  "distinct replies", len(set(result)), "cutoff ties", ties)
        assert streams == workload.cases(seed)
        prior = streams
    for payload, result, expected in reversed(saved):
        verify(payload, result, expected)
        verify(payload, workload.special(payload), expected)
    print("All complete rankings and retained answers agree.")


if __name__ == "__main__":
    main()
