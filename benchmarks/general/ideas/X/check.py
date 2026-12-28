"""Adversarial checks beyond the operation-count examples."""

from itertools import product

from experiment import Counts, Reuse, emit


def branching(read):
    selector = read(2)
    if selector == 0:
        return read(0)  # The transient ID matters on this path.
    if selector == 1:
        index = read(3)
        return 3 * read(index) + read(index)
    return sum(read(i) for i in range(4, 9))  # Too long to retain.


def verify(lru):
    c = Counts()
    cache = Reuse(branching, c, lru=lru)
    for args in product(range(4), range(3), (4, 5, 6), range(4)):
        slot, selector, index, x = args
        row = (slot, 71, selector, index, x, 5, 11, 13, 17)
        for candidate in (row, row[:1] + (72,) + row[2:]):
            assert cache(candidate) == branching(candidate.__getitem__)
    assert c.hits and c.oversize and c.peak <= 6

    # No unchecked prefix of an overlong trace may authorize a hit.
    for x in range(64):
        assert cache((0, 0, 2, 0, 0, 0, 0, 0, x)) == x
    # A run of misses must eventually allow reuse again.
    before = c.hits
    for _ in range(80):
        assert cache((3, 0, 0, 0, 0, 0, 0, 0, 0)) == 3
    assert c.hits > before


def main():
    verify(False)
    verify(True)
    c = Counts()
    constant = Reuse(lambda read: 0, c)
    a = emit([((3, 4), (2, 0, 2)), ((9, 1), ())], constant, c)
    b = emit([((5, 6), (1,))], constant, c)
    assert a == [(3, 2, 12), (3, 0, 4), (3, 2, 12)]
    assert b == [(5, 1, 12)]
    assert (c.calls, c.reads, c.checks, c.hits) == (1, 0, 0, 1)
    print("ok")


if __name__ == "__main__":
    main()
