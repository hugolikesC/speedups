"""Boundary, cost-envelope and independence checks for experiment.py."""

from itertools import product

from experiment import Online, compare, direct


def check(data, batches, prices):
    q, u, scans, builds = compare(data, batches, prices)
    premium, extra, fixed, rate = prices
    n = len(data)
    gap, rent, build = n - premium, n + extra, fixed + rate * n
    if gap <= 0:
        assert scans == q and builds == 0
    elif rent > 2 * gap:
        assert builds == (q * gap > build)
        spent = gap * scans + build * builds
        assert spent <= 2 * min(q * gap, build)
        if builds:
            prefix = 0
            for batch in batches:
                if (prefix + len(batch)) * gap > build:
                    break
                prefix += len(batch)
            assert scans == prefix
        else:
            assert scans == q
    else:
        assert builds == (u * gap > build)
        k = build // gap
        first = next((b for b in batches if b), b"")
        ahead = len(set(first[:2 * (k + 1)])) > k
        assert scans == (0 if ahead else min(k, u))
        spent = rent * scans + build * builds
        assert gap * spent <= (gap + rent) * min(q * gap, u * rent, build)


def main():
    tests = 0
    for keys in product((0, 1, 255), repeat=4):
        batch = bytes(keys)
        for cut in range(5):
            for extra in (0, 4, 5):
                for k in (0, 1, 2, 3, 4):
                    check(b"\x00\x01\x01\x02", [b"", batch[:cut], b"", batch[cut:]],
                          (0, extra, 0, k))
                    tests += 1

    query = bytes(range(256))
    prices = (32, 256, 2048, 32)
    for n in (0, 16, 31, 32, 33, 128, 319, 320, 321, 4096):
        data = (query * 16)[:n]
        for batches in ([], [b""], [query], [query[:1], query[1:]],
                        [b"z"] * 257, [b"x" * 512 + query, query]):
            check(data, batches, prices)
            check(data, batches, (-32, 32, 256, 8))
            tests += 2
    for k in (1, 255, 256, 257):
        check(query, [query, query], (0, 0, 0, k))
        check(query, [query[:1], query, query], (0, 0, 0, k))
        tests += 2

    data = [b"a" * 16, b"b" * 128, b"a" * 320, query * 16]
    engines = [Online(d, prices) for d in data]
    saved = []
    for batch in (b"", b"a", b"ab", query, b"ba", b""):
        for i in range(len(data)):
            saved.append((engines[i].apply(batch), direct(data[i], batch)))
    del engines
    assert all(answer == expected for answer, expected in saved)
    print(tests, "differential streams and", len(saved), "interleaved replies passed")


if __name__ == "__main__":
    main()
