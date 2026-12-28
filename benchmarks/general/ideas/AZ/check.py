"""Differential checks and independent accounting for requested byte ranges."""

from array import array
from itertools import product

from experiment import fanout, samples


def verify(src, table, spans):
    pieces = [table[x] for x in src]
    expected = [b"".join(pieces[a:b]) for a, b in spans]
    keys = set(spans)
    large = [(a, b) for a, b in keys if b - a > 1]
    covered = {i for a, b in large for i in range(a, b)}
    arena = sum(len(pieces[i]) for i in covered)
    lengths = [sum(map(len, pieces[a:b])) for a, b in large]
    memo = sum(lengths)
    assert arena <= memo

    for flat in (False, True):
        for mode in ("direct", "memo", "primed", "whole", "packed", "auto"):
            out, w = fanout(src, table, spans, method=mode, flat=flat)
            assert out == expected
            if flat:
                assert all(type(x) is bytes for x in out)
            else:
                assert all(x.readonly and x.c_contiguous for x in out)
                if out:
                    out[0].release()
                    assert out[1:] == expected[1:]
            if w.path in ("dense", "union"):
                assert w.built == arena and w.refs == len(covered)
                assert w.sliced == (sum(k for k in lengths if k < arena) if flat else 0)
                assert w.built + w.sliced <= (2 if flat else 1) * memo
                requests = keys if flat else spans
                assert w.lookups == len(covered) + sum(b - a == 1 for a, b in requests)
                width = max(covered) - min(covered) + 1 if covered else 0
                marks = len(large) if w.path == "union" else 0
                assert w.swept == width and w.marked == marks
                projected = sum(b - a > 1 for a, b in requests)
                extra = width if w.path == "union" else 0
                assert w.reads == 2 * (marks + projected) + extra
                assert w.writes == 2 * (width + 1 + marks)
            elif w.path in ("memo", "primed"):
                assert w.built == memo and w.sliced == 0
            elif w.path == "direct":
                assert w.built == sum(len(x) for (a, b), x in zip(spans, expected)
                                      if b - a > 1)


def main():
    table = (b"", b"x", b"abc", b"\x00\xff") * 64
    src = bytes(range(4))
    spans = [(a, b) for a in range(5) for b in range(a, 5)]
    for batch in product(spans, repeat=3):
        verify(src, table, batch)
    verify(b"", table, [])
    verify(b"", table, [(0, 0)] * 3)
    verify(src, table, [(0, 4)])
    verify(src * 3, table, [(7, 10), (0, 2), (1, 9), (12, 12), (10, 11)])
    for _, data, codebook, batch in samples():
        verify(data, codebook, batch)
    print("All 3375 ordered triples, edge cases and examples passed.",
          "Index bytes per cell", array("i").itemsize)


if __name__ == "__main__":
    main()
