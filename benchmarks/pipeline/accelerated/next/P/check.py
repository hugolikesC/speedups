"""Verify the build timelines and compare every reply with literal JSON."""
import json
import re
from itertools import groupby

if __package__:
    from .stream import cases
else:
    from stream import cases


def _wire(names, values):
    rows = sorted(zip(names, values))
    return (json.dumps(rows, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
            + "\n").encode("ascii")


def _copy(strings):
    return tuple((" " + s)[1:] for s in strings)


def _compare(names, frames, factory):
    expected = [_wire(names, values) for values in frames]
    forward, reverse = factory(names), factory(_copy(names))
    retained = []
    for i, values in enumerate(frames):
        original = _copy(values)
        reply = forward.encode(values)
        assert type(reply) is bytes and reply == expected[i]
        retained.append(reply)
        assert values == original
        other = reverse.encode(_copy(frames[-1 - i]))
        assert type(other) is bytes and other == expected[-1 - i]
    fresh = factory(names)
    for values, reference in zip(frames, expected):
        assert fresh.encode(_copy(values)) == reference
    assert retained == expected
    return sum(map(len, expected))


def _farm(names, frames):
    assert len(names) == 128 and len(frames) == 120
    allowed = {"C": "B", "B": "BTF", "T": "TUF", "U": "P", "P": "IC", "F": "IC", "I": "IC"}
    longest = {"C": 1, "B": 3, "T": 4, "U": 1, "P": 1, "F": 1, "I": 2}
    for trace in zip(*frames):
        assert all(code in allowed for code in trace)
        assert all(b in allowed[a] for a, b in zip(trace, trace[1:]))
        for code, run in groupby(trace):
            assert len(list(run)) <= longest[code]


def _suite(names, frames):
    pattern = re.compile(r'test_parse\[locale="([a-z]{2}-[A-Z]{2})",path="cases\\(.)\\(\d{2})\.json"\]')
    queues = {}
    for name, trace in zip(names, zip(*frames)):
        match = pattern.fullmatch(name)
        assert match
        locale, glyph, number = match.groups()
        assert 127 < ord(glyph) <= 65535
        queues.setdefault(locale, []).append((int(number), trace))
    assert len(queues) == 8
    ends = []
    for queue in queues.values():
        assert [number for number, _ in queue] == list(range(1, 25))
        clock, skipped = None, 0
        for _, trace in queue:
            runs = [(state, len(list(group))) for state, group in groupby(trace)]
            assert runs[0][0] == "WAIT"
            start = runs[0][1]
            if clock is None:
                assert 1 <= start <= 4
            else:
                assert start == clock
            if runs[-1][0] == "SKIP":
                assert len(runs) == 2
                skipped += 1
                clock = start
            else:
                assert len(runs) == 3 and runs[1][0] == "BUSY"
                assert 3 <= runs[1][1] <= 6 and runs[2][0] in ("PASS", "FAIL")
                clock = start + runs[1][1]
        assert skipped == 1
        ends.append(clock)
    assert len(frames) == max(ends) + 1


def _check(sample, validate, width):
    assert type(sample) is tuple and len(sample) == 3
    names, frames, factory = sample
    assert type(names) is tuple and 4 <= len(names) <= 800
    assert len(set(names)) == len(names) and callable(factory)
    assert all(type(key) is str and len(key) <= 2048 for key in names)
    assert type(frames) is list and 40 <= len(frames) <= 200
    assert 1_000 <= len(names) * len(frames) <= 30_000
    for row in frames:
        assert type(row) is tuple and len(row) == len(names)
        assert all(type(v) is str and len(v) == width and all("A" <= x <= "Z" for x in v)
                   for v in row)
    validate(names, frames)
    total = _compare(names, frames, factory)
    assert total < 4 * 1024**2
    deltas = [sum(x != y for x, y in zip(a, b)) for a, b in zip(frames, frames[1:])]
    return total, sum(deltas), len(names) * len(deltas), deltas.count(0)


def _edges(factory, codes):
    # Equal widths, unequal escaped widths, and labels that collide after escaping.
    groups = [
        ("B", "A", "F", "C"),
        ("α", "e", "Z", "\n", "%", '"', "\\"),
        ("00é", "00abcdef", "01ß", "02______"),
        ("", "%s", "%%", "\x00", "\ud800", "\udfff", "\U0001f600", "\ud83d\ude00", "界" * 2048),
        tuple(f"%{i:03d}" for i in reversed(range(800))),
    ]
    for names in groups:
        original = tuple(codes[i % len(codes)] for i in range(len(names)))
        frames = [original, _copy(original), tuple(reversed(original)), original]
        for index in (0, len(names) // 2, len(names) - 1):
            for code in codes:
                edited = list(original)
                edited[index] = code
                frames.append(tuple(edited))
        frames.append(original)
        _compare(names, frames, factory)


def check():
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    schemas = {"runner-phases": (_farm, tuple("CBTUPFI")),
               "localized-tests": (_suite, ("WAIT", "BUSY", "PASS", "FAIL", "SKIP"))}
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and data.keys() == schemas.keys()
        assert data == cases(seed)
        for name, (validate, codes) in schemas.items():
            sample = data[name]
            total, changed, slots, repeats = _check(sample, validate, len(codes[0]))
            print(f"seed {seed}  {name}  {total} bytes  {changed}/{slots} changes  {repeats} repeats")
            if seed == 1:
                _edges(sample[2], codes)


if __name__ == "__main__":
    check()
