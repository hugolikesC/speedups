"""Check the two public seeds and every valid trip against direct evaluation."""

import re
import workload as w


def integer(x):
    assert type(x) is int and -(1 << 63) < x < (1 << 63)
    return x


def validate(payload):
    assert type(payload) is tuple and len(payload) == 2
    initial, frames = payload
    assert type(initial) is tuple and initial == ()
    assert type(frames) is tuple and 8 <= len(frames) <= 48
    assert len(repr(payload).encode("ascii")) <= 1 << 20
    total = 0
    for frame in frames:
        assert type(frame) is tuple and len(frame) == 2
        changes, items = frame
        assert type(changes) is tuple and changes == ()
        assert type(items) is tuple and 8 <= len(items) <= 2048
        total += len(items)
        for item in items:
            assert 0 <= integer(item) < 16384
            assert ((item >> 5) & 31) <= (item & 31)
    assert 1024 <= total <= 24000
    return total


def direct(payload):
    rows = []
    for _, items in payload[1]:
        rows.append(tuple(integer(w.post(integer(w.score(x)))) for x in items))
    return tuple(rows)


def check(payload, name):
    total = validate(payload)
    snapshot = repr(payload)
    expected = direct(payload)
    got = w.special(payload)
    assert type(got) is tuple and len(got) == len(expected)
    assert len(repr(got).encode("ascii")) <= 1 << 20
    for frame, (actual, wanted) in enumerate(zip(got, expected)):
        assert type(actual) is tuple and len(actual) == len(wanted)
        for pos, (a, b) in enumerate(zip(actual, wanted)):
            assert integer(a) == b, (name, frame, pos, a, b)
    assert w.special(payload) == expected
    assert repr(payload) == snapshot
    distinct = len({item for _, items in payload[1] for item in items})
    print(f"{name}: {len(got)} frames, {total} requests, {distinct} distinct")
    return got, expected


def hand_check():
    # The first two legs total 2500 m. Rounding their individual times
    # separately would give 901 seconds and move the quote to the next slot.
    items = (0, 1, 2, 66, 1026, 2050, 3074, 2)
    seconds = (351, 900, 1800, 600, 1440, 1170, 900, 1800)
    minutes = (10, 15, 30, 10, 25, 20, 15, 30)
    assert tuple(map(w.score, items)) == seconds
    assert tuple(map(w.post, seconds)) == minutes
    assert tuple(map(w.post, (299, 300, 301))) == (5, 5, 10)
    payload = (), (((), items * 16),) * 8
    validate(payload)
    assert w.special(payload) == (minutes * 16,) * 8


def all_trips():
    assert len(w._ROUTES) == len(w._PACE) == 4
    frames = []
    for r, (lengths, climbs, stops) in enumerate(w._ROUTES):
        assert len(lengths) == len(climbs) == len(stops) == 32
        for p, (ride, climb, pause) in enumerate(w._PACE):
            items = []
            for start in range(32):
                millis = 0
                for last in range(start, 32):
                    if last > start:
                        millis += stops[last - 1] * pause * 1000
                    millis += lengths[last] * ride + climbs[last] * climb * 1000
                    x = (r * 4 + p) * 1024 + start * 32 + last
                    seconds = w.score(x)
                    assert seconds == 1 + (millis - 1) // 1000, x
                    assert w.post(seconds) == 5 * (1 + (millis - 1) // 300000), x
                    items.append(x)
            frames.append(((), tuple(reversed(items))))
    return (), tuple(frames)


def main():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    name = w.label()
    assert type(name) is str and re.fullmatch(r"[A-Za-z0-9 -]{1,60}", name)
    hand_check()
    saved = []
    previous = None
    for seed in (1, 2):
        cases = w.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("ordinary", "adverse")
        assert repr(cases) == repr(w.cases(seed))
        for kind, payload in cases.items():
            if previous is not None:
                assert payload != previous[kind]
            saved.append(check(payload, f"{seed} {kind}"))
            if kind == "ordinary":
                assert all(len(set(row)) < len(row) for _, row in payload[1])
            else:
                codes = [x for _, row in payload[1] for x in row]
                assert len(set(codes)) == len(codes)
        previous = cases
    saved.append(check(all_trips(), "all trips"))
    assert all(got == expected for got, expected in saved)
    print("PASS")


if __name__ == "__main__":
    main()
