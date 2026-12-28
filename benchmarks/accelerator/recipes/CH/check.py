"""Verify boundary reconstruction, branch changes and complete fixture boards."""

import example
from speedups.accelerator import Accelerator


def _check_answer(reply, payload):
    assert type(reply) is tuple and len(reply) == len(payload)
    assert len(repr(reply).encode()) < 1024**2
    for board, data in zip(reply, payload):
        assert type(board) is tuple
        assert len(board) == data.count(b"\n") - 1 - int(data.partition(b"\n")[0])
        assert all(type(line) is bytes for line in board)


def _compare(payload, hand=None):
    expected = example.direct(payload)
    _check_answer(expected, payload)
    if hand is not None:
        assert expected == hand
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        got = example.integrated(engine, payload)
        _check_answer(got, payload)
        assert got == expected


def _hand():
    original = (b"2\npending|West\npending|East\n"
                b"A v B|-|0|Sat 12\nC v D|-|1|Sat 13\nE v F|1-0|1|Sat 14\n")
    switched = (b"2\npending|West\npending|East\n"
                b"A v B|-|1|Sun 12\nC v D|-|0|Sun 13\nE v F|2-0|0|Sat 14\n")
    west = switched.replace(b"pending|West", b"open|West")
    both = west.replace(b"pending|East", b"open|East").replace(b"D|-", b"D|3-3")
    east = both.replace(b"open|West", b"pending|West")
    final = (b"A v B Sun 12 at East", b"C v D final 3-3", b"E v F final 2-0")
    _compare((original, switched, west, both, east, east), (
        (b"A v B venue pending", b"C v D venue pending", b"E v F final 1-0"),
        (b"A v B venue pending", b"C v D venue pending", b"E v F final 2-0"),
        (b"A v B venue pending", b"C v D Sun 13 at West", b"E v F final 2-0"),
        final, final, final,
    ))

    # Exercise both associations of every three-piece split, including empty cuts.
    scan, merge = example._scan, example._merge
    expected = scan(original)
    for i in range(len(original) + 1):
        left = scan(original[:i])
        for j in range(i, len(original) + 1):
            middle, right = scan(original[i:j]), scan(original[j:])
            assert merge(merge(left, middle), right) == expected
            assert merge(left, merge(middle, right)) == expected


def _check_payload(payload):
    assert type(payload) is tuple and 8 <= len(payload) <= 32
    assert all(type(data) is bytes for data in payload)
    assert len(repr(payload).encode()) < 2 * 1024**2
    assert 40 * 1024 <= sum(map(len, payload)) <= 300 * 1024
    header = payload[0].partition(b"\n")[0]
    courts = int(header)
    for data in payload:
        assert data.endswith(b"\n")
        rows = data.splitlines()
        assert rows[0] == header and len(rows) == payload[0].count(b"\n")
        slots = set()
        for row in rows[1:1 + courts]:
            state, name = row.split(b"|")
            assert state in (b"open", b"pending") and name
        for row in rows[1 + courts:]:
            teams, result, court, when = row.split(b"|")
            assert teams and result and when and 0 <= int(court) < courts
            assert (court, when) not in slots
            slots.add((court, when))


def main():
    name = example.label()
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 70
    assert all(ch.isalnum() or ch in " -" for ch in name)
    _hand()
    seen = set()
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        for payload in streams.values():
            _check_payload(payload)
            assert payload not in seen
            seen.add(payload)
            _compare(payload)


if __name__ == "__main__":
    main()
