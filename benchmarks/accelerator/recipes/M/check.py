"""Differential checks for complete workshop boards."""

import re

import example
from speedups.accelerator import Accelerator


def _span(board, line, start=0):
    return board, start, start + len(line), line


def _hand():
    # Latest starts in minutes after opening are 20, 17, 18, 1, -1, 1.
    a = "PICK T0001 2 card A01 -> printer 09:25"
    b = "PICK T0002 6 cloth D12 -> cutter 09:30"
    c = "PICK T0003 10 yarn D06 -> loom 09:25"
    d = "PICK T0004 41 paper C06 -> press 09:10"
    e = "PICK T0005 1 card B02 -> cutter 09:03"
    f = "PICK T0006 41 paper C06 -> press 09:10"
    left = "Studio α\n" + a + "\n" + b + "\nHOLD " + e
    right = "\n".join((c, d, e, f))
    moved = "More notes\n" + left
    frames = ((left, right), (right, left), (e, "", e, "HOLD " + b),
              ("HOLD " + a, a.replace("A01", "A17"), "note " + d),
              ("\n".join((b, b, b)),), (f + "\n",), (), (moved, right))
    # b and c tie in the same five-minute window. Board order decides.
    first = tuple(_span(1, line, right.index(line)) for line in (e, d, f))
    swapped = tuple(_span(0, line, right.index(line)) for line in (e, d, f, c))
    expected = (first + (_span(0, b, left.index(b)),), swapped,
                (_span(0, e), _span(2, e)), (),
                tuple(_span(0, b, i * (len(b) + 1)) for i in range(3)),
                (_span(0, f),), (), first + (_span(0, b, moved.index(b)),))
    return frames, expected


def _reference(payload):
    """Generated PICK lines are well formed. Parse them without the regex."""
    limits = {"card": 20, "cloth": 5, "paper": 40, "yarn": 10}
    stations = {"printer": (0, 3), "cutter": (1, 2), "press": (2, 4), "loom": (3, 5)}
    answers = []
    for documents in payload:
        rows = []
        for board, text in enumerate(documents):
            start = 0
            for line in text.split("\n"):
                if line.startswith("PICK "):
                    _, _, amount, stock, loc, _, tool, booked = line.split()
                    trips = -(-int(amount) // limits[stock])
                    column, setup = stations[tool]
                    steps = int(loc[1:]) + abs(column - "ABCD".index(loc[0]))
                    walk = -(-steps // 6)
                    needed = setup + 1 + walk + (trips - 1) * (1 + 2 * walk)
                    hour, minute = map(int, booked.split(":"))
                    window = ((hour - 9) * 60 + minute - needed) // 5
                    rows.append((window, _span(board, line, start)))
                start += len(line) + 1
        answers.append(tuple(record for _, record in sorted(rows)[:4]))
    return tuple(answers)


def _validate(payload, reply, expected):
    assert type(reply) is tuple and len(reply) == len(payload)
    assert len(repr(reply).encode()) < 2**20
    for i, (boards, row) in enumerate(zip(payload, reply)):
        assert type(row) is tuple and len(row) <= 4 and row == expected[i], i
        for record in row:
            assert type(record) is tuple and len(record) == 4
            board, lo, hi, line = record
            assert all(type(index) is int for index in (board, lo, hi))
            assert type(line) is str and boards[board][lo:hi] == line


def _compare(payload, expected):
    assert type(payload) is tuple and 8 <= len(payload) <= 32
    for documents in payload:
        assert type(documents) is tuple and all(type(d) is str for d in documents)
    assert len(repr(payload).encode()) < 2 * 2**20
    _validate(payload, example.direct(payload), expected)
    for engine in (Accelerator(), Accelerator(verify=True), Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        _validate(payload, example.integrated(engine, payload), expected)


def main():
    name = example.label()
    assert type(name) is str and re.fullmatch("[a-zA-Z0-9 -]{1,70}", name)
    manual, expected = _hand()
    _compare(manual, expected)
    _validate(manual, example.integrated(Accelerator(capacity=0), manual), expected)
    first, second = example.inputs(1), example.inputs(2)
    for seed, streams in ((1, first), (2, second)):
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams["local"] != streams["turnover"]
        for kind, payload in streams.items():
            _compare(payload, _reference(payload))
            documents = [text for frame in payload for text in frame]
            print(seed, kind, len(documents), "documents,", len(set(documents)),
                  "distinct,", len(repr(payload).encode()), "payload bytes")
        assert streams == example.inputs(seed)
    assert all(first[kind] != second[kind] for kind in first)


if __name__ == "__main__":
    main()
