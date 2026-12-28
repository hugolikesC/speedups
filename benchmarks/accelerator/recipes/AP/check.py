"""Check printed cards, actual exports and arbitrary document cuts."""

import re

import example
from speedups.accelerator import Accelerator


def _hand():
    a = (b"3|3\nMill|1\nPier|2\nDale|3\n"
         b"08:00|0|1|\n08:20|0|2|3\n08:45|1|0|")
    b = a.replace(b"08:00|0|1|", b"08:00|0|1|1")
    c = b.replace(b"Mill|1", b"Mill|2")
    d = c.replace(b"Pier|2", b"Old Port|4")
    e = d.replace(b"08:00|0|1|1", b"08:00|0|1|")
    f = e.replace(b"08:00|0|1|", b"08:00|2|1|")
    g = f.replace(b"Dale|3", b"Dale|1").replace(b"08:00", b"08:05")
    frames = ((a, (0, 1, 0)), (b, (0, 2)), (c, (1, 0)), (d, ()),
              (d, (2, 0)), (e, (0, 2)), (f, (0, 1)), (g, (1, 0, 2)))
    first = b"08:00 MILL P1 -> PIER"
    fixed = b"08:20 MILL P3 -> DALE"
    reverse = b"08:45 OLD PORT P4 -> MILL"
    answers = (
        (first, fixed, first),
        (first, b"08:45 PIER P2 -> MILL"),
        (fixed, first),
        (),
        (reverse, b"08:00 MILL P1 -> OLD PORT"),
        (b"08:00 MILL P2 -> OLD PORT", reverse),
        (b"08:00 DALE P3 -> OLD PORT", fixed),
        (fixed, b"08:05 DALE P1 -> OLD PORT", reverse),
    )
    return frames, answers


def _by_line(payload):
    # Parse rows separately to check the field indices on both paths.
    expected = []
    schema = None
    for frame in payload:
        assert type(frame) is tuple and len(frame) == 2
        data, requests = frame
        assert type(data) is bytes and type(requests) is tuple
        head, *rows = data.decode("ascii").split("\n")
        stations, trips = map(int, head.split("|"))
        if schema is None:
            schema = (stations, trips)
        assert (stations, trips) == schema and len(rows) == stations + trips
        stops = [row.split("|") for row in rows[:stations]]
        assert all(len(stop) == 2 and all(stop) for stop in stops)
        cards = []
        for index in requests:
            assert type(index) is int and 0 <= index < trips
            time, origin, destination, override = rows[stations + index].split("|")
            assert 0 <= int(origin) < stations and 0 <= int(destination) < stations
            name, default = stops[int(origin)]
            target = stops[int(destination)][0]
            text = f"{time} {name.upper()} P{override or default} -> {target.upper()}"
            cards.append(text.encode("ascii"))
        expected.append(tuple(cards))
    return tuple(expected)


def _reply(result, expected):
    assert type(result) is tuple and result == expected
    assert all(type(frame) is tuple and all(type(x) is bytes for x in frame)
               for frame in result)
    assert len(repr(result).encode("ascii")) < 1 << 20


def _check(payload, hand=None):
    assert type(payload) is tuple and 8 <= len(payload) <= 32
    before = repr(payload)
    assert len(before.encode("ascii")) < 2 << 20
    expected = _by_line(payload)
    if hand is not None:
        assert expected == hand
    else:
        assert 40 * 1024 <= sum(len(data) for data, _ in payload) <= 300 * 1024
    _reply(example.direct(payload), expected)
    for engine in (Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True), Accelerator()):
        _reply(example.integrated(engine, payload), expected)
    assert repr(payload) == before


def main():
    title = example.label()
    assert type(title) is str and re.fullmatch("[A-Za-z0-9 -]{1,70}", title)
    hand, expected = _hand()
    _check(hand, expected)
    for data in (b"", b"|\n||", hand[0][0], hand[-1][0]):
        whole = example._scan(data)
        for cut in range(len(data) + 1):
            assert example._merge(example._scan(data[:cut]), example._scan(data[cut:])) == whole

    earlier = {}
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        assert streams["local"] != streams["turnover"]
        for name, payload in streams.items():
            assert type(name) is str and earlier.get(name) != payload
            earlier[name] = payload
            _check(payload)


if __name__ == "__main__":
    main()
