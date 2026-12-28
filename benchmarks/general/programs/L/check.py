"""Independent application oracle, boundary cases and deterministic counts."""

from trial import _joint, _prepare, cases, direct, label, optimized, strong


def contribution(kind, row, x):
    if kind == "load":
        _, start, end, watts = row
        return watts * (int(x >= start) - int(x >= end))
    if kind == "cards":
        _, advance, inset, cap, pitch, frame = row
        for lines in range(1, cap):
            if (x - inset) * lines >= advance:
                return frame + pitch * lines
        return frame + pitch * cap
    if kind == "kits":
        _, count, price, low, bulk, high, volume = row
        for minimum, rate in ((low, bulk), (high, volume)):
            if count * x >= minimum:
                price = rate
        return price * count
    if kind == "restock":
        _, stock, limit, pack, cost = row
        full, part = divmod(max(0, min(x, limit) - stock), pack)
        return cost * (full + int(part != 0))
    raise ValueError(kind)


def oracle(payload):
    kind, groups, rows, points = payload
    columns = [[] for _ in range(groups)]
    for row in rows:
        columns[row[0]].append(row)
    return tuple(tuple(sum(contribution(kind, row, x) for row in group)
                       for group in columns) for x in points)


def check_shape(value, depth=0):
    assert depth <= 12
    if type(value) is tuple:
        for item in value:
            check_shape(item, depth + 1)
    elif type(value) is str:
        assert value.isascii()
    else:
        assert type(value) is int and value.bit_length() <= 256


def compare(payload):
    check_shape(payload)
    original = repr(payload)
    expected = oracle(payload)
    assert max(len(original), len(repr(expected))) < 2 ** 20
    saved = []
    for run in (optimized, direct, strong, optimized):
        answer = run(payload)
        check_shape(answer)
        assert answer == expected, (payload[0], run.__name__)
        saved.append(answer)
    assert all(a == expected for a in saved)
    assert repr(payload) == original
    return expected


def generated():
    labels = label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    previous = None
    print("seed job rows groups positions direct_rows steps cuts column_searches "
          "snapshot_slots chosen_searches distinct_answers")
    for seed in (1, 2):
        tasks = cases(seed)
        assert type(tasks) is dict and tuple(tasks) == ("first", "second", "third", "adverse")
        assert tasks == cases(seed)
        for name, payload in tasks.items():
            if previous is not None:
                assert previous[name] != payload
            answer = compare(payload)
            kind, groups, rows, points = payload
            base, steps = _prepare(payload)
            cuts = {x for x, _, _ in steps}
            assert len(base) == groups
            columns = groups * len(set(points))
            joint = _joint(groups, len(steps), len(points))
            slots = groups * (len(cuts) + 1) if joint else 0
            searches = len(points) if joint else columns
            print(seed, name, len(rows), groups, len(points), len(rows) * len(points),
                  len(steps), len(cuts), columns, slots, searches, len(set(answer)))

            # The answer to a prefix cannot change with later queries or a
            # switch between direct and compiled execution.
            for size in (0, 1, 3, 11):
                partial = (kind, groups, rows, points[:size])
                assert compare(partial) == answer[:size]
            assert optimized((kind, groups, rows[::-1], points[::-1])) == answer[::-1]
            # Hit both sides of every cut on a smaller independent subreport.
            sample = rows[::7]
            _, changes = _prepare((kind, groups, sample, tuple(range(96))))
            probes = tuple(p for cut, _, _ in changes for p in (cut, cut - 1, cut + 1))
            compare((kind, groups, sample, probes))
        previous = tasks


def edges():
    # Ties include canceling events, multiple reductions at a single width
    # and a single order crossing both quantity discounts at once.
    examples = (
        ("load", ((0, -6, 2, 7), (0, 2, 5, 7), (1, 2, 2, 3), (1, -1, 1, -4))),
        ("cards", ((1, 1, 2, 5, 2, 0), (0, 5, 1, 1, 2, 3), (1, 12, 5, 4, 3, 2))),
        ("kits", ((0, 4, 9, 5, 8, 7, 6), (1, 3, 10, 6, 8, 9, 1))),
        ("restock", ((0, 3, 3, 1, 5), (1, 2, 11, 4, 9), (0, 3, 7, 2, 8))),
    )
    points = tuple(range(-8, 22)) + (5, 4, 3, 2, 1, 2, 3, -(2 ** 90), 2 ** 90)
    for kind, rows in examples:
        answer = compare((kind, 3, rows, points))
        assert all(vector[2] == 0 for vector in answer)
        assert compare((kind, 0, (), points)) == ((),) * len(points)
        assert compare((kind, 4, (), points)) == ((0, 0, 0, 0),) * len(points)

    # A large stock limit must never enumerate every possible lot.
    huge = ("restock", 1, ((0, 1, 2 ** 120, 2, 13),), points)
    assert _prepare(huge) is None
    compare(huge)

    # Wide reports exceed the snapshot allowance and keep per-group tables.
    wide = ("load", 192, tuple((i, 2*i, 2*i + 1, i + 1) for i in range(96)),
            (0, 1, 3, 20, -1, 190, 191, 0, 8, 147, 128, 6))
    base, events = _prepare(wide)
    assert len(base) * (len(events) + 1) > 32768
    assert not _joint(len(base), len(events), len(wide[3]))
    compare(wide)

    # Increasing only the number of positions can change the chosen index.
    many = tuple((0, i, i + 100, 3) for i in range(10))
    narrow = ("load", 1, many, tuple(range(12)))
    longer = (*narrow[:3], tuple(range(40)))
    assert not _joint(1, len(_prepare(narrow)[1]), len(narrow[3]))
    assert _joint(1, len(_prepare(longer)[1]), len(longer[3]))
    assert compare(narrow) == compare(longer)[:12]

    report = ("load", 2, ((0, 2, 5, 30), (1, 4, 6, 8)), (4, 5, 1, 4, 6, 2, 0, 3))
    assert compare(report) == ((30, 8), (0, 8), (0, 0), (30, 8), (0, 0),
                               (30, 0), (0, 0), (30, 0))

    # Two exact positions favor the column cache despite a long request list.
    alternating = (*report[:3], (4, 5) * 40)
    assert _joint(2, len(_prepare(alternating)[1]), len(alternating[3]))
    assert compare(alternating) == ((30, 8), (0, 8)) * 40


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions to run the checks")
    generated()
    edges()
    print("All independent reports, tied cuts, alternating requests, prefixes and fallbacks matched.")
