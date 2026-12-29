"""Check both paths against independent size parsing and decimal rounding."""

from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction

import application


def text(value, limit=120):
    assert type(value) is str and 1 <= len(value) <= limit
    assert value.isascii() and value.isprintable()


def reference(item):
    spec, name = item.split(" ", 1)
    dimensions, turns = spec.split("@")
    assert name and turns in ("0", "1", "2", "3")
    a, b = dimensions.split("x")
    assert len(a) == len(b) == 4 and a.isdigit() and b.isdigit()
    w, h = int(a), int(b)
    assert 1 <= w <= 9999 and 1 <= h <= 9999
    if int(turns) % 2:
        w, h = h, w
    ratio = Fraction(w, h)
    shape = "square"
    if ratio > 1:
        shape = "landscape"
    elif ratio < 1:
        shape = "portrait"
    area = (Decimal(w * h) / 1000000).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    badge = (f"{w:,} x {h:,} px, {shape}, "
             f"{ratio.numerator}:{ratio.denominator}, {area} MP")
    return 10000 * w + h, badge


def compare(items):
    direct = tuple(map(application.finish, map(application.prepare, items)))
    result = application.fast(items)
    assert type(result) is tuple and len(result) == len(items)
    assert result == direct
    for want, got in zip(direct, result):
        text(want)
        text(got)


def manual():
    examples = (
        ("1920x1080@1 panel.jpg", 10801920, "1,080 x 1,920 px, portrait, 9:16, 2.07 MP"),
        ("1080x1920@0 frame.jpg", 10801920, "1,080 x 1,920 px, portrait, 9:16, 2.07 MP"),
        ("1920x1080@2 rail.jpg", 19201080, "1,920 x 1,080 px, landscape, 16:9, 2.07 MP"),
        ("1024x1024@3 tile.jpg", 10241024, "1,024 x 1,024 px, square, 1:1, 1.05 MP"),
        ("0100x0050@0 icon.jpg", 1000050, "100 x 50 px, landscape, 2:1, 0.01 MP"),
        ("9999x0001@3 strip.jpg", 19999, "1 x 9,999 px, portrait, 1:9999, 0.01 MP"),
    )
    for item, key, badge in examples:
        assert application.prepare(item) == key
        assert application.finish(key) == badge
        assert reference(item) == (key, badge)
    items = tuple(entry[0] for entry in examples)
    assert application.fast(items) == tuple(entry[2] for entry in examples)
    compare(items[::-1] + items * 3)
    sides = (1, 7, 50, 99, 100, 999, 1000, 1067, 9999)
    edges = tuple(f"{w:04d}x{h:04d}@{r} edge.jpg"
                  for w in sides for h in sides for r in range(4))
    for item in edges:
        key, badge = reference(item)
        assert application.prepare(item) == key
        assert application.finish(key) == badge
    compare(edges)


def batches(seed):
    full = application.make(seed, 8192, 8192)
    canonical = tuple(map(application.prepare, full))
    assert len(set(canonical)) == 8192
    for n, k in ((0, 0), (1, 1), (2, 1), (32, 1), (33, 4), (129, 17),
                 (631, 630), (8192, 127), (8192, 8192)):
        items = application.make(seed, n, k)
        assert type(items) is tuple and items == application.make(seed, n, k)
        assert len(items) == len(set(items)) == n
        codes = tuple(map(application.prepare, items))
        assert len(set(codes)) == k
        for i, (item, code) in enumerate(zip(items, codes)):
            text(item)
            assert type(code) is int and 0 <= code <= 10**15
            assert code == canonical[i % k]
            expected, badge = reference(item)
            assert code == expected and application.finish(code) == badge
        compare(items)
        compare(items[1::2] + items[::2])
    return full


def main():
    name = application.label()
    text(name, 60)
    assert "|" not in name
    manual()
    first, second = batches(1), batches(2)
    assert first != second
    mixed = first[::13] + second[::-7] + first[8:13] * 30
    compare(mixed)
    compare(mixed[::-1])
    compare((second[0],) * 8192)
    compare(())


if __name__ == "__main__":
    main()
