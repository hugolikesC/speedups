"""Verify the generated requests and decode each answer independently."""
from itertools import accumulate

from cases import cases, display, meter_year, reporter


def reference_row(key, row):
    # Difference of cumulative readings over each eligible interval.
    totals = list(accumulate(row, initial=0))
    hours = [b - a for a, b in zip(totals, totals[2:])]
    largest = max(hours)
    h, m = divmod(30 * hours.index(largest), 60)
    evening = totals[42] - totals[32]
    return f"{key},{totals[-1]},{evening},{largest},{h:02d}:{m:02d}"


def check_reports(seed, evaluate, batches):
    days = meter_year(seed)
    assert type(days) is tuple and len(days) == 364
    assert all(type(row) is tuple and len(row) == 48 for row in days)
    assert all(type(v) is int and v >= 0 for row in days for v in row)
    assert len(batches) == 49
    for i, page in enumerate(batches):
        assert len(page) == 28
        if i:
            assert page[:21] == batches[i-1][7:]
        for d, key in enumerate(page, 7*i):
            assert key == f"W{1 + d//7:02d}-{1 + d%7}"
            result = evaluate(key)
            assert type(result) is str and result == reference_row(key, days[d])


def decode(frame):
    # Read back the lit bars and look up their shapes, independently of the
    # numeric encoding table used by the panel.
    shapes = ("abcdef", "bc", "abdeg", "abcdg", "bcfg",
              "acdfg", "acdefg", "abc", "abcdefg", "abcdfg")
    assert type(frame) is bytes and len(frame) == 8
    digits = []
    for position, mask in enumerate(frame):
        assert bool(mask & 128) == (position == 3)
        bars = "".join(ch for bit, ch in enumerate("abcdefg") if mask & (1 << bit))
        digits.append(str(shapes.index(bars)))
    return "".join(digits)


def check_water(evaluate, batches):
    assert len(batches) == 20
    previous = None
    for minute, packet in enumerate(batches):
        assert len(packet) == 60
        if minute % 5 == 0:
            assert packet[:7] == [packet[0]] * 7
        assert int(packet[-1]) > int(packet[0])
        for key in packet:
            assert decode(evaluate(key)) == key
            if previous is not None:
                assert 0 <= int(key) - previous <= 2
            previous = int(key)


def edges():
    # Tied peak hours, the 21:00 cutoff, no consumption and the last hour.
    days = [(0,) * 48] * 364
    days[0] = (0,) * 3 + (5, 7) + (0,) * 31 + (6, 6) + (0,) * 10
    days[1] = (0,) * 41 + (10, 20) + (0,) * 5
    days[-1] = (0,) * 46 + (4, 9)
    report = reporter(tuple(days))
    assert report("W01-1") == "W01-1,24,12,12,01:30"
    assert report("W01-2") == "W01-2,30,10,30,20:30"
    assert report("W01-3") == "W01-3,0,0,0,00:00"
    assert report("W52-7") == "W52-7,13,0,13,23:00"
    assert report("W00-1") is None and report("W53-1") is None
    assert display("") is None and display("1234567x") is None
    for digit in "0123456789":
        assert decode(display(digit * 8)) == digit * 8


def check():
    edges()
    seeds = (325741, 918353)
    runs = [list(cases(seed)) for seed in seeds]
    for seed, pair in zip(seeds, runs):
        assert [s[0] for s in pair] == ["l-electricity-reports", "l-water-display"]
        for stream, replay in zip(pair, cases(seed), strict=True):
            assert type(stream) is tuple and len(stream) == 3
            name, evaluate, batches = stream
            assert type(name) is str and type(batches) is list
            assert all(type(b) is list and all(type(k) is str for k in b) for b in batches)
            assert replay[0] == name and replay[2] == batches
            for b in reversed(batches):
                assert [evaluate(k) for k in b] == [replay[1](k) for k in b]
        check_reports(seed, *pair[0][1:])
        check_water(*pair[1][1:])
    assert runs[0][1][2] != runs[1][1][2]
    print("Both streams passed for both seeds.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    check()
