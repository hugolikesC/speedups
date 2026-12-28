"""Cross-check complete garden plans and cuts inside manifest tags."""

import example
from speedups.accelerator import Accelerator


def check_reports(reports, frames):
    assert type(reports) is tuple and len(reports) == frames
    assert len(repr(reports)) < 1024 * 1024
    for plan in reports:
        assert type(plan) is tuple and len(plan) == 16
        for row in plan:
            assert type(row) is tuple and len(row) == 4
            assert all(type(value) is int and value >= 0 for value in row)


def compare(payload, hand=None):
    saved = repr(payload)
    expected = example.direct(payload)
    check_reports(expected, len(payload))
    if hand is not None:
        assert expected == hand
    for engine in (Accelerator(), Accelerator(verify=True),
                   Accelerator(strategy="direct"),
                   Accelerator(strategy="reuse", capacity=3, verify=True)):
        result = example.integrated(engine, payload)
        check_reports(result, len(payload))
        assert result == expected
    assert repr(payload) == saved


def small():
    # A has seven trays and can borrow B's bench until B books a tray.
    a = (b"0001 At\n0002 At\n0003 At\n0004 At\n0005 At\n0006 At\n"
         b"0007 At\n0008 Ab\n0009 Bb\n0010 As\n0011 -t\n")
    b = a.replace(b"-t", b"Bt")
    c = b.replace(b"As", b"Bs")
    d = c.replace(b"0007 At", b"0007 -t")
    e = d.replace(b"Ab", b"Bb")
    empty = (0, 0, 0, 0)
    unused = (empty,) * 14
    first = ((1, 1, 0, 1), empty) + unused
    second = ((1, 0, 1, 0), (1, 0, 0, 1)) + unused
    third = ((1, 0, 1, 1), (1, 0, 0, 0)) + unused
    fourth = ((1, 0, 0, 1), (1, 0, 0, 0)) + unused
    fifth = ((0, 1, 0, 1), (1, 0, 0, 0)) + unused
    blank = (empty,) * 16
    compare((b"", a, b, c, d, e, e[8:] + e[:8], b"", a),
            (blank, first, second, third, fourth, fifth, fifth, blank, first))
    # Check both associations, including empty fragments and one-byte tags.
    row_pair = b"0001 Pt\n0002 Ab\n0003 Hs\n0004 -b\n"
    scan, merge = example._scan, example._merge
    whole = scan(row_pair)
    for left in range(len(row_pair) + 1):
        for right in range(left, len(row_pair) + 1):
            x = scan(row_pair[:left])
            y = scan(row_pair[left:right])
            z = scan(row_pair[right:])
            assert merge(merge(x, y), z) == whole == merge(x, merge(y, z))


def main():
    title = example.label()
    assert type(title) is str and 1 <= len(title) <= 70 and title.isascii()
    assert all(c.isalnum() or c in " -" for c in title)
    small()
    previous = None
    for seed in (1, 2):
        streams = example.inputs(seed)
        assert type(streams) is dict and tuple(streams) == ("local", "turnover")
        assert streams == example.inputs(seed)
        assert streams["local"] != streams["turnover"]
        for name, payload in streams.items():
            if previous is not None:
                assert payload != previous[name]
            assert type(payload) is tuple and 8 <= len(payload) <= 32
            assert all(type(frame) is bytes for frame in payload)
            assert 40 * 1024 <= sum(map(len, payload)) <= 300 * 1024
            assert len(repr(payload)) < 250 * 1024
            compare(payload)
        previous = streams


if __name__ == "__main__":
    main()
