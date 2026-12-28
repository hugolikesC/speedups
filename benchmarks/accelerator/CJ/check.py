"""Compare each charge with direct framing and a quarter-hour oracle."""

import re

import workload


def rate(slot):
    minute = (slot % 96) * 15
    if slot % 672 >= 480:
        return 183 if 8 * 60 <= minute < 21 * 60 else 120
    if 7 * 60 <= minute < 10 * 60:
        return 260
    if 10 * 60 <= minute < 17 * 60 + 15:
        return 180
    if 17 * 60 + 15 <= minute < 20 * 60 + 45:
        return 390
    if 20 * 60 + 45 <= minute < 23 * 60:
        return 210
    return 120


def nearest(total, scale):
    whole, remainder = divmod(total, scale)
    return whole + int(2 * remainder >= scale)


def oracle(item):
    header, energy = divmod(item, 1048576)
    start, gap = divmod(header, 64)
    duration = gap + 1
    weight = sum(rate(start + i) for i in range(duration))
    micro = nearest(weight * energy, duration)
    return micro, nearest(micro, 10000)


def integer(value):
    return type(value) is int and abs(value) < 2**63


def exact(result, expected):
    assert type(result) is tuple and len(result) == len(expected)
    for frame, wanted in zip(result, expected):
        assert type(frame) is tuple and len(frame) == len(wanted)
        assert all(integer(x) for x in frame)
        assert frame == wanted, (frame, wanted)


def verify(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and initial == ()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    assert len(repr(payload).encode("ascii")) <= 1 << 20
    direct = []
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and changes == ()
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total += len(items)
        expected = []
        for item in items:
            assert integer(item)
            raw = workload.score(item)
            assert integer(raw)
            cents = workload.post(raw)
            assert integer(cents)
            assert (raw, cents) == oracle(item), (item, raw, cents, oracle(item))
            expected.append(cents)
        direct.append(tuple(expected))
    assert 1024 <= total <= 24000
    answer = workload.special(payload)
    exact(answer, tuple(direct))
    assert len(repr(answer).encode("ascii")) <= 1 << 20
    return answer, tuple(direct)


def reading(start, length, wh):
    return (start * 64 + length - 1) * 1048576 + wh


def boundaries():
    hand = (
        reading(0, 2, 100), reading(28, 1, 250),
        reading(68, 2, 100), reading(511, 2, 33),
        reading(671, 2, 125), reading(83, 1, 0),
        reading(91, 3, 100), reading(69, 1, 100),
    )
    # The fourth charge is exactly 4999.5 microcredits before rounding.
    expected = (12000, 65000, 28500, 5000, 15000, 0, 15000, 39000)
    assert tuple(map(workload.score, hand)) == expected
    extremes = (2**63 - 1, 1 - 2**63, 0, -1, hand[3], hand[0], hand[3], 0)
    frames = [((), hand), ((), extremes)]
    # Visit every weekly start position, both sides of the epoch and
    # every duration, including intervals that cross a weekly boundary.
    for length in (1, 2, 3, 63, 64, None):
        items = tuple(reading(slot - 336, length or (slot % 64 + 1),
                              slot * 32507 % 1048576)
                      for slot in range(672))
        frames.append(((), items))
    payload = (), tuple(frames)
    result, expected_frames = verify(payload)
    assert result[0] == (1, 7, 3, 1, 2, 0, 2, 4)
    reverse = (), tuple(((), items[::-1]) for _, items in reversed(frames))
    exact(workload.special(reverse), tuple(row[::-1] for row in reversed(expected_frames)))
    exact(result, expected_frames)


def main():
    name = workload.label()
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert re.fullmatch(r"[A-Za-z0-9 -]+", name)
    saved = []
    previous = None
    for seed in (1, 2):
        jobs = workload.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == workload.cases(seed) and name == workload.label()
        for kind, payload in jobs.items():
            if previous is not None:
                assert previous[kind] != payload
            saved.append(verify(payload))
            items = tuple(x for _, row in payload[1] for x in row)
            intervals = {((x >> 26) % 672, (x >> 20) & 63) for x in items}
            print(seed, kind, "frames", len(payload[1]), "readings", len(items),
                  "distinct", len(set(items)), "weekly interval keys", len(intervals))
        assert jobs == workload.cases(seed)
        previous = jobs
    boundaries()
    for actual, expected in saved:
        exact(actual, expected)
    print("PASS direct frames, quarter-hour pricing, rounding and retained results")


if __name__ == "__main__":
    main()
