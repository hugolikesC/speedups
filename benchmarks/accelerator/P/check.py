"""Validate the board against fresh evaluation and an independent seat count."""

import workload


def _item(ahead, first, blocks, later):
    return ahead + 4096 * (first + 256 * (blocks + 16 * later))


def _oracle(item):
    profile, ahead = divmod(item, 4096)
    change, first = divmod(profile, 256)
    later, blocks = divmod(change, 16)
    switch = 300 * blocks

    def seated(t):
        before = min(t, switch)
        return before * first // 300 + (t - before) * later // 300

    # Even a single seat per block would suffice by this deadline.
    lo, hi = 0, switch + 300 * (ahead + 1)
    if seated(hi) <= ahead:
        return -1, -1
    while lo < hi:
        mid = (lo + hi) // 2
        if seated(mid) <= ahead:
            lo = mid + 1
        else:
            hi = mid
    for minutes in range(5, 120, 5):
        if minutes * 60 >= lo:
            return lo, minutes
    return lo, 120


def _plain_int(value):
    assert type(value) is int and abs(value) < 2**63


def _check(payload):
    original = repr(payload).encode("ascii")
    assert len(original) <= 2**20
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and not initial
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    expected = []
    count = 0
    distinct = set()
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and not changes
        assert type(items) is tuple and 8 <= len(items) <= 2048
        row = []
        for item in items:
            _plain_int(item)
            assert 0 <= item < 2**32
            raw = workload.score(item)
            _plain_int(raw)
            displayed = workload.post(raw)
            _plain_int(displayed)
            assert (raw, displayed) == _oracle(item), (item, raw, displayed)
            row.append(displayed)
            distinct.add(item)
        count += len(items)
        expected.append(tuple(row))
    assert 1024 <= count <= 24000
    actual = workload.special(payload)
    assert type(actual) is tuple and len(actual) == len(frames)
    assert len(repr(actual).encode("ascii")) <= 2**20
    for i, row in enumerate(actual):
        assert type(row) is tuple and len(row) == len(expected[i])
        for value in row:
            _plain_int(value)
        assert row == expected[i], i
    assert repr(payload).encode("ascii") == original
    return actual, count, len(distinct)


def hand_check():
    row = (_item(0, 20, 2, 10), _item(19, 20, 2, 10),
           _item(39, 20, 2, 10), _item(40, 20, 2, 10),
           _item(4, 0, 2, 8), _item(20, 10, 2, 0),
           _item(120, 0, 0, 5), _item(203, 255, 1, 0))
    seconds = (15, 300, 600, 630, 788, -1, 7260, 240)
    minutes = (5, 5, 10, 15, 15, -1, 120, 5)
    assert tuple(map(workload.score, row)) == seconds
    assert tuple(map(workload.post, seconds)) == minutes
    rows = (row, row, row[::-1], row[::-1]) * 2
    frames = tuple(((), items * 16) for items in rows)
    got, _, _ = _check(((), frames))
    assert got == (minutes * 16, minutes * 16, minutes[::-1] * 16, minutes[::-1] * 16) * 2


def edges():
    data = []
    for first in (0, 1, 7, 127, 255):
        for later in (0, 1, 13, 129, 255):
            for blocks in (0, 1, 5, 11, 15):
                before = first * blocks
                for boundary in (0, first, before, before + later, 4095,
                                 before + (23 - blocks) * later,
                                 before + (24 - blocks) * later):
                    for q in (boundary - 1, boundary, boundary + 1):
                        if 0 <= q <= 4095:
                            data.append(_item(q, first, blocks, later))
    payload = (), tuple(((), tuple(data[i::16])) for i in range(16))
    _, count, distinct = _check(payload)
    print("boundaries", count, "items", distinct, "distinct")


def main():
    title = workload.label()
    assert type(title) is str and title.isascii() and 1 <= len(title) <= 60
    assert all(ch.isalnum() or ch in " -" for ch in title)
    hand_check()
    edges()
    previous = None
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert cases == workload.cases(seed)
        for name, payload in cases.items():
            if previous is not None:
                assert payload != previous[name]
            answer, count, distinct = _check(payload)
            assert workload.special(payload) == answer
            print(seed, name, len(answer), "frames", count, "items", distinct, "distinct")
        previous = cases
    print("All checks passed")


if __name__ == "__main__":
    main()
