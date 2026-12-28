"""Differential checks for ordered replay and invalidation."""

from itertools import product
from random import Random

from experiment import Direct, Reuse, changes, compare, fixtures, quotes, rewards


def affine(modulus, state, pair):
    a, b = pair
    end = (a * state + b) % modulus
    return end, (state, end)


def other(modulus, state, pair):
    return affine(modulus, state, pair[::-1])


def exhaustive():
    # These maps double, increment, and reset. The first two do not commute.
    a, b, reset = (2, 0), (1, 1), (0, 5)
    alphabet = (a, b, reset)
    pages = [p for n in range(4) for p in product(alphabet, repeat=n)]
    jobs = [(affine, 17, s, p) for p in pages for s in (0, 1)]
    for first in jobs:
        for second in jobs:
            compare((first, second))
    return len(jobs)**2


def targeted():
    a, b, reset = (2, 0), (1, 1), (0, 5)
    old = (a, reset, b, a)
    new = (b,) + old
    r = Reuse()
    first = r.run(affine, 17, 1, old)
    second = r.run(affine, 17, 1, new)
    assert first == (12, ((1, 2), (2, 5), (5, 6), (6, 12)))
    assert second == (12, ((1, 2), (2, 4), (4, 5), (5, 6), (6, 12)))
    assert r.work.hits == 2
    assert all(second[1][i + 1] is first[1][i] for i in (2, 3))
    assert r.run(affine, 17, 1, new) is second
    assert r.work.roots == 1
    # Same root, but change the option, start, then the operation itself.
    for job in ((affine, 7, 1, new), (affine, 7, 0, new), (other, 7, 0, new)):
        assert r.run(*job) == Direct().run(*job)
    assert r.work.roots == 1
    assert r.run(affine, 17, 1, (a, b))[0] == 3
    assert r.run(affine, 17, 1, (b, a))[0] == 4
    assert r.run(affine, 17, 1, ()) == (1, ())
    assert r.run(affine, 17, 1, old) == first
    for name, stream in fixtures():
        d, r = compare(stream)
        assert d.calls == d.rows and r.calls + r.hits == r.rows
        assert r.marks == r.rows + len(stream) - r.roots
        if name in ("diverge", "options", "rebuilt"):
            assert r.calls == d.calls
        if name in ("options", "rebuilt"):
            assert not r.probes


def random_edits(seed):
    rng = Random(seed)
    pool = (b'', b'"', b'\0') + tuple(
        bytes(rng.randrange(7) for _ in range(rng.randrange(1, 15)))
        for _ in range(9))
    for step, options in ((changes, (1, 3)), (quotes, (34, 3)), (rewards, (3, 5))):
        pages = pool
        jobs = []
        for i in range(200):
            lo = rng.randrange(len(pages) + 1)
            hi = min(len(pages), lo + rng.randrange(5))
            insert = tuple(rng.choice(pool) for _ in range(rng.randrange(4)))
            pages = pages[:lo] + insert + pages[hi:]
            if i % 13 == 0:
                pages = pages[::-1]
            if i % 23 == 0:
                pages = tuple(memoryview(p).tobytes() for p in pages)
            jobs.append((step, options[(i // 19) % 2], rng.randrange(2), pages))
        compare(jobs)


def main():
    targeted()
    count = exhaustive()
    for seed in (1, 2):
        random_edits(seed)
    print(count, "ordered job pairs and 1200 edited jobs passed")


if __name__ == "__main__":
    main()
