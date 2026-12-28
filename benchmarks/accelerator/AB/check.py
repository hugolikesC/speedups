"""Exact checks of all preview cells, including duplicate calls."""

import re

import workload


def integer(x):
    return type(x) is int and abs(x) < 2**63


def small_repr(data):
    rendered = repr(data)
    assert rendered.isascii() and len(rendered) <= 1024 * 1024


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and not initial
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    count = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and not changes
        assert type(items) is tuple and 8 <= len(items) <= 2048
        assert all(integer(x) and 0 <= x < 2**22 for x in items)
        count += len(items)
    assert 1024 <= count <= 24000
    small_repr(payload)


def reference(item):
    # Decode by successive division. Lay out the activities on a minute scale.
    q, free = divmod(item, 64)
    q, work = divmod(q, 32)
    q, flats = divmod(q, 16)
    q, banks = divmod(q, 8)
    q, standing = divmod(q, 2)
    kind, separate = divmod(q, 2)
    elapsed = 0
    if kind == 0:
        elapsed = 5
        restore = 5
    else:
        elapsed = 5 if standing else 10 + 3 * flats
        restore = 5 if standing else 5 + 2 * flats
        if kind in (2, 3):
            booth_end = (0 if separate else elapsed) + 6 + 4 * banks
            if booth_end > elapsed:
                elapsed = booth_end
            if kind == 3:
                elapsed += 20
                restore += 10
    # 'work' is the number of quarters after the first.
    elapsed += 15
    for j in range(1, work + 1):
        if j % 6 == 0:
            elapsed += 15
        elapsed += 15
    excess = elapsed + restore - free * 15
    whole, remainder = divmod(max(0, excess), 15)
    return excess, whole + int(remainder != 0)


def direct(payload):
    replies = []
    for _, items in payload[1]:
        values = []
        for item in items:
            raw = workload.score(item)
            edited = workload.post(raw)
            assert integer(raw) and integer(edited)
            expected = reference(item)
            assert (raw, edited) == expected, (item, raw, edited, expected)
            values.append(edited)
        replies.append(tuple(values))
    return tuple(replies)


def verify(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for index, (answer, wanted) in enumerate(zip(actual, expected)):
        assert type(answer) is tuple and all(integer(v) for v in answer)
        assert answer == wanted, index
    small_repr(actual)


def exercise(payload):
    validate(payload)
    expected = direct(payload)
    actual = workload.special(payload)
    verify(actual, expected)
    reverse = ((), tuple(((), items[::-1]) for _, items in reversed(payload[1])))
    verify(workload.special(reverse), tuple(row[::-1] for row in reversed(expected)))
    verify(actual, expected)
    return actual


def hand_example():
    # Seven working quarters, nine available, five flats, three banks.
    base = 9 + 6 * 64 + 5 * 2048 + 3 * 32768
    tech = base + 2**21
    items = (base, base + 2**20, tech, tech + 2**19, tech + 2**19 + 2**20,
             tech + 2**18, tech + 2**18 + 2**19, 0)
    assert tuple(map(workload.score, items)) == (-5, 25, 43, 25, 55, 13, 8, 25)
    expected = (0, 2, 3, 2, 4, 1, 1, 2)
    # Repeat the small example to meet the minimum complete input size.
    payload = ((), (((), items * 16),) * 8)
    assert exercise(payload) == (expected * 16,) * 8


def boundaries():
    # Exercise every profile with no free space and with ample space.
    # The last frame also visits all pairs of work length and availability.
    frames = []
    for work, free in ((1, 0), (32, 63), (6, 7), (7, 9),
                       (12, 16), (13, 21), (32, 0)):
        lower = (work - 1) * 64 + free
        frames.append(((), tuple(p * 2048 + lower for p in range(2048))))
    frames.append(((), tuple(p * 2048 + p for p in range(2048))))
    exercise(((), tuple(frames)))
    for minutes, wanted in ((-15, 0), (-1, 0), (0, 0), (1, 1), (15, 1),
                            (16, 2), (30, 2), (31, 3)):
        got = workload.post(minutes)
        assert integer(got) and got == wanted
    # One quarter of work and no opening isolate turnaround after subtracting 15.
    # Check every integer shift between the shortest and longest net duration.
    turnarounds = {workload.score(p << 11) - 15 for p in range(2048)}
    for minutes in turnarounds:
        units = workload.post(minutes)
        for shift in range(-62, 38):
            assert workload.post(minutes + 15 * shift) == max(0, units + shift)


def turnaround_count(items):
    # The specialist constructs 16 blocking allowances, then one for each
    # distinct combination of the technical inputs that can affect a call.
    conditions = set()
    for item in items:
        if item >> 20 >= 2:
            separate = (item >> 19) & 1
            banks = (item >> 15) & 7
            flats = None if (item >> 18) & 1 else (item >> 11) & 15
            conditions.add((separate, banks, flats))
    return 16 + len(conditions)


def main():
    name = workload.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    previous = {}
    for seed in (1, 2):
        jobs = workload.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == workload.cases(seed)
        assert jobs["ordinary"] != jobs["adverse"]
        for kind, payload in jobs.items():
            replies = exercise(payload)
            if kind in previous:
                before, saved = previous[kind]
                assert payload != before and saved != replies
            previous[kind] = payload, replies
            items = tuple(x for _, frame in payload[1] for x in frame)
            assert {x >> 20 for x in items} == {0, 1, 2, 3}
            assert len(set(replies)) > 1
            warm = payload[1][0][1] + payload[1][1][1]
            print(seed, kind, "frames", len(replies), "items", len(items),
                  "distinct", len(set(items)), "profiles", len({x >> 11 for x in items}),
                  "derived turnaround evaluations", turnaround_count(items),
                  "first two repeats", len(warm) - len(set(warm)), "of", len(warm))
        assert jobs == workload.cases(seed)
    hand_example()
    boundaries()
    print("Passed hand example, complete profiles and rounding boundaries")


if __name__ == "__main__":
    main()
