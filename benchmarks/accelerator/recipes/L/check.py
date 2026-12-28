"""Run with the speedups package on the import path."""

import re
from collections import Counter

import example
from speedups.accelerator import Accelerator


def _immutable(value):
    if type(value) is tuple:
        for part in value:
            _immutable(part)
    else:
        assert type(value) in (bytes, str, int, type(None), bool)


def _equal(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            _equal(a, b)
    else:
        assert actual == expected, (actual, expected)


def _reference(frame):
    """Choose the quickest pickup by enumerating possible allocations."""
    data, times, requests = frame
    counts = Counter(data)
    units = (2, 2, 2, 2, 4, 4, 6, 6)
    packs = tuple(max(0, counts[65 + i] - counts[97 + i]) // width
                  for i, width in enumerate(units))
    materials = ("rail", "panel", "block", "dowel")
    tools = ("saw", "sander", "drill", "bench")
    choices = []
    for index, (ticket, (material, need, tool, duration)) in enumerate(requests):
        west, east = packs[2 * material:2 * material + 2]
        west_tool = tool in (0, 2)
        ways = []
        for w in range(need + 1):
            e = need - w
            if w > west or e > east:
                continue
            nearby = w if west_tool else e
            travel = 2 if nearby == need else 6 if not nearby else 9
            ways.append((travel + need, -nearby))
        if not ways:
            continue
        prep, neg = min(ways)
        minute = max(prep, times[tool])
        if minute + duration > 120:
            continue
        sides = ("W", "E") if west_tool else ("E", "W")
        bins = tuple((side + "-" + materials[material], n)
                     for side, n in zip(sides, (-neg, need + neg)) if n)
        row = (ticket, tools[tool], minute, bins)
        choices.append((minute // 5, index, row))
    return packs, tuple(row for _, _, row in sorted(choices)[:5])


def _check(frames, expected=None):
    _immutable(frames)
    assert type(frames) is tuple and 8 <= len(frames) <= 32
    before = repr(frames)
    assert len(before.encode()) < 2**21
    for data, times, requests in frames:
        assert type(data) is bytes and set(data) <= set(b"ABCDEFGHabcdefgh")
        assert len(times) == 4 and all(type(t) is int and t >= 0 for t in times)
        assert len(requests) >= 5 and len(set(t[0] for t in requests)) == len(requests)
        for ticket, spec in requests:
            assert type(ticket) is int and all(type(x) is int for x in spec)
            material, need, tool, duration = spec
            assert 0 <= material < 4 and 0 <= tool < 4 and need > 0 and duration >= 5

    reference = tuple(map(_reference, frames))
    if expected is not None:
        _equal(reference, expected)
    direct = example.direct(frames)
    _immutable(direct)
    _equal(direct, reference)
    assert len(repr(direct).encode()) < 2**20
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse"), Accelerator(strategy="reuse", capacity=3, verify=True)):
        _equal(example.integrated(engine, frames), direct)
        assert repr(frames) == before
    return direct


def _hand():
    tickets = (
        (17, (0, 3, 0, 30)), (9, (0, 2, 0, 30)), (42, (0, 1, 1, 15)),
        (38, (1, 1, 2, 20)), (22, (1, 1, 3, 15)), (51, (2, 1, 0, 30)),
        (11, (0, 1, 0, 10)), (12, (0, 2, 0, 30)),
    )
    log = b"AAAABBBBCCa"
    swapped = tickets[:1] + tickets[7:] + tickets[2:7] + tickets[1:2]
    open_times = (0, 0, 25, 110)
    booked = (110, 0, 25, 110)
    changed = (110, 0, 0, 110)
    frames = (
        (log, open_times, tickets), (log + b"A", open_times, tickets),
        (log + b"A", open_times, swapped), (log + b"AA", open_times, tickets),
        (log + b"AA", booked, tickets),
        (log + b"AAcc", booked, tickets), (log + b"AAcc", changed, tickets),
        (log + b"AAccCC", changed, tickets), (b"", changed, tickets),
    )
    first = (1, 2, 1, 0, 0, 0, 0, 0)
    second = (2, 2, 1, 0, 0, 0, 0, 0)
    no_panel = (2, 2, 0, 0, 0, 0, 0, 0)
    east = (42, "sander", 3, (("E-rail", 1),))
    west = (11, "saw", 3, (("W-rail", 1),))
    late = (11, "saw", 110, (("W-rail", 1),))
    drill = (38, "drill", 25, (("W-panel", 1),))
    early = (38, "drill", 3, (("W-panel", 1),))
    before = (east, west, (9, "saw", 8, (("E-rail", 2),)),
              (12, "saw", 8, (("E-rail", 2),)),
              (17, "saw", 12, (("W-rail", 1), ("E-rail", 2))))
    after = ((9, "saw", 4, (("W-rail", 2),)), east, west,
             (12, "saw", 4, (("W-rail", 2),)),
             (17, "saw", 12, (("W-rail", 2), ("E-rail", 1))))
    reordered = (after[3], east, west, after[0], after[4])
    expected = (
        (first, before), (second, after), (second, reordered), (second, after),
        (second, (east, drill, late)),
        (no_panel, (east, late)), (no_panel, (east, late)),
        (second, (east, early, late)), ((0,) * 8, ()),
    )
    _check(frames, expected)
    for data, _, _ in frames:
        for i in range(len(data) + 1):
            pieces = example._scan(data[:i]), example._scan(data[i:])
            assert example._merge(*pieces) == example._scan(data)


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,70}", name)
    _hand()
    previous = {}
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        assert streams["local"] != streams["turnover"]
        for name, frames in streams.items():
            assert previous.get(name) != frames
            replies = _check(frames)
            log_bytes = sum(len(log) for log, _, _ in frames)
            total = sum(len(jobs) for _, _, jobs in frames)
            assert 40 * 1024 <= log_bytes <= 300 * 1024 and 500 <= total <= 5000
            assert len({packs for packs, _ in replies}) > 1
            assert len({lines for _, lines in replies}) > 1
            print(seed, name, len(replies), "boards,", log_bytes, "log bytes,",
                  total, "tickets,", len(repr(frames)), "input characters")
        previous = streams


if __name__ == "__main__":
    main()
