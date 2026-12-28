"""Independent byte-wise oracle, exhaustive tiny layouts and split rows."""

from itertools import product

from experiment import examples, prepare


def reference(data, spans):
    return bytes(data[i] for a, b in spans for i in range(a, b))


def check(spans, size, mode=None):
    a = bytes((17 * i + i // 41) % 256 for i in range(size))
    b = bytes((103 * i + 29) % 256 for i in range(size + 3))
    p = prepare(spans)
    q = prepare(spans[::-1])
    if mode is not None:
        assert p.mode == mode
    saved = p(a)
    reverse = q(b)
    expected_reverse = reference(b, spans[::-1])
    assert p(b) == reference(b, spans)
    assert q(a) == reference(a, spans[::-1])
    del p, q, b
    assert type(saved) is bytes and saved == reference(a, spans)
    assert type(reverse) is bytes and reverse == expected_reverse
    return 1


def main():
    bounds = tuple((i, j) for i in range(4) for j in range(i, 4))
    tiny = sum(check(spans, 3) for k in range(5) for spans in product(bounds, repeat=k))
    check((), 0, "direct")
    check(((0, 0),) * 8, 0, "slice")
    rows = 0
    for width, stride, offset in product((1, 2, 3, 7, 31), (-4, -2, -1, 0, 1, 2, 5), (0, 3)):
        starts = [offset + i * abs(stride) * width for i in range(9)]
        if stride < 0:
            starts.reverse()
        spans = []
        for row, left in enumerate(starts):
            cut = left + (row * 3) % (width + 1)
            spans.extend(((left, cut), (0, 0), (cut, left + width)))
        mode = {0: "repeat", 1: "slice"}.get(stride, "rows")
        rows += check(tuple(spans), max(starts) + width, mode)
    cases = 0
    for name, size, spans in examples():
        mode = {"sensor": "rows", "raster": "rows", "editor": "slice",
                "labels": "repeat"}.get(name, "direct")
        cases += check(spans, size, mode)
    print("OK", tiny, "tiny layouts + 2 empty sources,", rows, "split layouts,", cases, "examples")


if __name__ == "__main__":
    main()
