"""Compare complete frame replies with direct and independent scheduling."""

import re

from workload import cases, label, post, score, special


_LIMIT = 2**63


def integer(value):
    return type(value) is int and -_LIMIT < value < _LIMIT


def reference(item):
    # Build two completion times explicitly when jobs can overlap.
    start = item >> 8
    order = item % 256
    grade = order % 4
    big = order // 4 % 2
    electric = order // 8 % 2
    gauge = order // 16 % 8
    local = order // 128
    intake_end = start + (6, 9)[big]
    minutes = ((0, 10, 22, 50), (0, 14, 32, 65))[big][grade]
    finish = intake_end + minutes
    if electric and gauge < 6:
        plug_in = intake_end if local else finish + 14
        charged = plug_in + 4 + (6 - gauge) * (7, 9)[big]
        if charged > finish:
            finish = charged
    if not electric and gauge < 7:
        finish += 5 + (7 - gauge) * (1, 2)[big]
    return finish, -((-finish) // 15)


def bounded(value):
    assert len(repr(value).encode("ascii")) <= 1024 * 1024


def compare(got, expected):
    assert type(got) is tuple and len(got) == len(expected)
    for i, (row, want) in enumerate(zip(got, expected)):
        assert type(row) is tuple and all(integer(x) for x in row)
        assert row == want, (i, row[:10], want[:10])
    bounded(got)


def check(payload):
    bounded(payload)
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and initial == ()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    expected = []
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and changes == ()
        assert type(items) is tuple and 8 <= len(items) <= 2048
        row = []
        for item in items:
            assert integer(item)
            ready = score(item)
            assert integer(ready)
            slot = post(ready)
            assert integer(slot)
            assert (ready, slot) == reference(item), (item, ready, slot)
            row.append(slot)
        expected.append(tuple(row))
    expected = tuple(expected)
    assert 1024 <= sum(map(len, expected)) <= 24000
    bounded(expected)
    actual = special(payload)
    compare(actual, expected)
    compare(special((initial, frames[::-1])), expected[::-1])
    compare(actual, expected)
    return actual, expected


def edges():
    # Off-site, powered, already charged, fuel, a slot boundary, a repeated
    # request and a return six minutes before the scheduling origin.
    items = (153674, 153802, 153706, 153666, 154314, 154570, 153674, -1424)
    assert tuple(map(score, items)) == (660, 628, 628, 636, 630, 631, 660, 0)
    frames = [((), items)]
    for minute in range(-15, 15):
        frames.append(((), tuple(256 * minute + order for order in range(256))))
    frames.append(((), (-_LIMIT + 1, _LIMIT - 1, -256, -1, 0, 255, 256, 257)))
    got, _ = check(((), tuple(frames)))
    assert got[0] == (44, 42, 42, 43, 42, 43, 44, 0)
    for i in range(1, 16):
        assert got[i + 15] == tuple(slot + 1 for slot in got[i])


def main():
    name = label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    previous = {}
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed) and jobs["ordinary"] != jobs["adverse"]
        for case, payload in jobs.items():
            assert previous.get(case) != payload
            previous[case] = payload
            saved.append(check(payload))
            values = [item for _, items in payload[1] for item in items]
            print(seed, case, len(payload[1]), "frames,", len(values), "items,",
                  len(set(values)), "distinct inputs,", len({v % 256 for v in values}),
                  "distinct work orders")
    edges()
    for actual, expected in saved:
        compare(actual, expected)
    print("PASS including every order and minute remainder, limits and retained replies")


if __name__ == "__main__":
    main()
