"""Independent lane-by-lane checks and corner cases for packed selection."""

from itertools import product

from experiment import _pages, _run, choose, direct, guarded, obvious


def reference(page):
    a, b, g, p = page
    value = 0
    for i in range(max(a, b).bit_length()):
        bit = 1 << i
        source = a if bit & g and bit & p else b
        value += source & bit
    return value


def check(pages):
    expected = [reference(page) for page in pages]
    saved = []
    for method in (direct, obvious, guarded, choose(pages)):
        seen = []

        def evaluate(p):
            seen.append(p)
            return p

        result = method(pages, evaluate)
        assert type(result) is list and result == expected
        assert all(type(v) is int for v in result)
        want = []
        for a, b, g, p in pages:
            if method is direct or (method is obvious and g and a != b):
                want.append(p)
            elif method is guarded and reference((a, b, g, g)) != b:
                want.append(p)
        assert seen == want
        saved.append(result)
    pages.clear()
    assert all(result == expected for result in saved)


def main():
    check([])
    check(list(product(range(8), repeat=4)))
    top = 1 << 2048
    check([(top, 2, top, top), (2, 3, top, 1), (top, top, top, top),
           (0, top, top, top+1), (top+1, top, 1, top), (1, 0, 0, top)])
    for n in (1, 63, 64, 65, 257):
        rows = [(1, 1, 1, j) for j in range(n)]
        assert choose(rows) is (direct if n < 64 else guarded)
        check(rows)
    for offset in (True, False):
        rows = _pages(lambda i: (i % 32 == 16) == offset, 24, 2, True)
        assert choose(rows) is (guarded if offset else direct)
        assert direct(rows, sum) == guarded(rows, sum)
    rows = [(1, 2, 0, (1, 2))] * 256
    assert _run(rows, sum, obvious) == ([2] * 256, (0, 0, 0, 256))
    assert _run(rows, sum, guarded) == ([2] * 256, (0, 0, 512, 256))
    print("Passed all 4096 three-bit cases, large masks, order and planning checks.")


if __name__ == "__main__":
    main()
