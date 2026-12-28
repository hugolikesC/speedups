"""Check complete print queues, including exact source locations."""

import re

import example
from speedups.accelerator import Accelerator


def immutable(value):
    if type(value) is tuple:
        for part in value:
            immutable(part)
    else:
        assert type(value) in (str, bytes, int, bool, type(None))


def same(got, expected):
    assert type(got) is type(expected)
    if type(got) is tuple:
        assert len(got) == len(expected)
        for left, right in zip(got, expected):
            same(left, right)
    else:
        assert got == expected, (got, expected)


def compare(payload, expected):
    immutable(expected)
    assert len(repr(expected).encode()) < 1024 * 1024
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        same(example.integrated(engine, payload), expected)


def hand():
    hold = "HOLD 240mm near=900 far=0 | LILY\n"
    a = "PRINT 200mm near=40 far=60 | BLUE IRIS"
    b = "PRINT 200mm near=100 far=90 | YELLOW SNAPDRAGONS"
    wider = "PRINT 220mm near=100 far=90 | YELLOW SNAPDRAGONS"
    c = "PRINT 200mm near=60 far=40 | SILVER SAGE"
    first = (hold + a + "\n" + b, c + "\n" + c)
    second = (hold + wider + "\n", first[1])
    payload = (2, (first, second, first))

    # Four tied requests, then the 11-cell word fits the wider rail at 20 mm.
    start_a = len(hold)
    start_b = start_a + len(a) + 1
    initial = ((0, (start_a, start_a + len(a)), 20, ("BLUE IRIS",), 100),
               (0, (start_b, start_b + len(b)), 12, ("YELLOW", "SNAPDRAGONS"), 100))
    changed = ((0, (start_a, start_a + len(wider)), 20, ("YELLOW", "SNAPDRAGONS"), 190),
               (1, (0, len(c)), 20, ("SILVER", "SAGE"), 100))
    expected = (initial, changed, initial)
    same(example.direct(payload), expected)
    compare(payload, expected)


def check_tickets(payload, replies):
    limit, frames = payload
    assert len(replies) == len(frames)
    for sheets, tickets in zip(frames, replies):
        assert len(tickets) == limit
        assert len({(s, span) for s, span, *_ in tickets}) == limit
        for section, (start, end), pitch, lines, score in tickets:
            notice = sheets[section][start:end]
            head, title = notice.split(" | ")
            action, width, near, far = head.split()
            assert action == "PRINT" and " ".join(lines) == title
            assert 1 <= len(lines) <= 2 and pitch in (12, 20)
            assert max(map(len, lines)) * pitch <= int(width[:-2])
            assert score == int(near[5:]) + (int(far[4:]) if pitch == 20 else 0)


def main():
    assert re.fullmatch("[A-Za-z0-9 -]{1,70}", example.label())
    hand()
    seen = set()
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        for payload in streams.values():
            immutable(payload)
            assert payload not in seen
            seen.add(payload)
            assert 8 <= len(payload[1]) <= 32
            assert len(repr(payload).encode()) < 250 * 1024
            expected = example.direct(payload)
            check_tickets(payload, expected)
            compare(payload, expected)


if __name__ == "__main__":
    main()
