"""Exact selection between two packed Boolean outputs, in page order."""

from functools import partial, reduce
from operator import and_, or_


def direct(pages, decide):
    return [b ^ ((a ^ b) & g & decide(p)) for a, b, g, p in pages]


def obvious(pages, decide):
    return [b if not g or a == b else b ^ ((a ^ b) & g & decide(p))
            for a, b, g, p in pages]


def guarded(pages, decide):
    # Test an intermediate of the blend without computing it twice.
    return [b ^ (need & decide(p)) if (need := (a ^ b) & g) else b
            for a, b, g, p in pages]


def choose(pages):
    """Conservative option for cheap producers. No producer calls in planning."""
    n = len(pages)
    if n < 64:
        return direct
    hits = 0
    for i in range(1, 16, 2):
        a, b, g, _ = pages[i * n // 16]
        if not ((a ^ b) & g):
            hits += 1
    return guarded if hits >= 4 else direct


def _pages(dead, width, parts, sparse=False):
    """Controlled fixtures. Every gate is nonempty and every pair differs."""
    pages = []
    full = (1 << width) - 1
    half = width // 2
    for i in range(256):
        g = ((1 << half) - 1) << (i % (half + 1))
        b = (full // 3) << (i % 2)
        difference = full ^ g
        if not dead(i):
            difference |= g & (full // 3)
        if sparse:
            # Distinct row flags, so sum has exactly the bits of the union.
            p = tuple(1 << ((7*i + j) % width) for j in range(parts))
        else:
            p = tuple(full ^ (1 << ((i + j) % width)) for j in range(parts))
        pages.append((b ^ difference, b, g, p))
    return pages


def _run(pages, decide, method):
    sizes = []

    def counted(p):
        sizes.append(len(p))
        return decide(p)

    result = method(pages, counted)
    assert all(type(x) is int for x in result)
    # Each sample producer consumes the entire tuple. The instrumentation
    # records input counts without adding a Python loop over selector elements.
    calls, visits = len(sizes), sum(sizes)
    n = len(pages)
    if method is direct:
        ops, tests = 4*n, 0
    elif method is obvious:
        ops, tests = 4*calls, n + sum(bool(row[2]) for row in pages)
    else:
        ops, tests = 2*n + 2*calls, n
    return result, (calls, visits, ops, tests)


def _compare(name, pages, decide):
    expected, eager = _run(pages, decide, direct)
    plain = _run(pages, decide, obvious)
    lazy = _run(pages, decide, guarded)
    selected = choose(pages)
    assert expected == plain[0] == lazy[0] == selected(pages, decide)
    assert all(a != b and g for a, b, g, _ in pages)
    assert plain[1][:3] == eager[:3]
    assert lazy[1][0] == sum(bool((a ^ b) & g) for a, b, g, _ in pages)
    changed = sum(val != row[1] for val, row in zip(expected, pages))
    print(name, eager, plain[1], lazy[1], selected.__name__, changed)


def main():
    print("case direct obvious guarded choice changed-pages")
    print("Counts = (calls, elements, blend operations, tests). "
          "Choice adds 8 page probes, 16 mask operations and 8 mask tests.")
    _compare("printing", _pages(lambda i: i < 192, 256, 16, True), partial(reduce, or_))
    _compare("calendar", _pages(lambda i: i < 128, 96, 6), partial(reduce, and_))
    for dead in (0, 32, 64, 96, 128, 224, 256):
        _compare(f"flags-{dead}", _pages(lambda i: i < dead, 24, 2, True), sum)
    for k in (1, 3, 8):
        _compare(f"flags-64-k{k}", _pages(lambda i: i < 64, 24, k, True), sum)
    thin = [(1 << i, 0, (1 << 256) - 1, (1 << i, 1 << ((i+1) % 256)))
            for i in range(256)]
    _compare("one-live-lane", thin, sum)
    _compare("only-probes-dead", _pages(lambda i: i % 32 == 16, 24, 2, True), sum)
    _compare("only-probes-live", _pages(lambda i: i % 32 != 16, 24, 2, True), sum)


if __name__ == "__main__":
    main()
