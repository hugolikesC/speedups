"""Validate label job data and compare literal runs with a job ledger."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import direct, generate


def schema(sample, n, m, horizon):
    assert type(sample) is tuple and len(sample) == 3
    links, stock, requests = sample
    assert all(type(t) is tuple for t in sample)
    assert len(links) == len(stock) == n and len(requests) == m
    assert all(type(x) is int and 0 <= x < n for x in links)
    assert all(type(x) is int and 0 < x <= 1000000 for x in stock)
    for request in requests:
        assert type(request) is tuple and len(request) == 2
        job, length = request
        assert type(job) is type(length) is int and 0 <= job < n
        assert horizon // 2 <= length <= horizon
    assert not requests or requests[0][1] == horizon


def ledger(links, stock, requests):
    replies = []
    for first, length in requests:
        assert length <= 70
        path = [first]
        while len(path) <= length:
            path.append(links[path[-1]])
        replies.append((path[-1], sum(stock[i] for i in path[:-1])))
    return tuple(replies)


def verify(seed, n, m, horizon):
    sample = generate(seed, n, m, horizon)
    schema(sample, n, m, horizon)
    assert generate(seed, n, m, horizon) == sample
    shifted = generate(seed, n, m, horizon + 17)
    schema(shifted, n, m, horizon + 17)
    assert shifted[:2] == sample[:2]
    assert all(x[0] == y[0] for x, y in zip(sample[2], shifted[2]))
    got = direct(*sample)
    assert type(got) is tuple and got == ledger(*sample)
    for pair in got:
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int


def main():
    # The first carton takes two 62 mm labels. Its replacement takes one.
    # Either instruction continues with the 55 mm and 102 mm jobs.
    hand = ((1, 2, 1, 1), (124000, 55000, 102000, 62000),
            ((0, 3), (3, 3), (2, 0), (1, 4), (0, 3)))
    assert direct(*hand) == ledger(*hand) == (
        (1, 281000), (1, 219000), (2, 0), (1, 314000), (1, 281000))

    sizes = tuple(range(1, 31)) + (47, 48, 49, 71, 72, 73, 144, 257, 436, 865)
    for j, seed in enumerate((-91, 0, 1, 5, 79, 2**60 + 11)):
        for i, n in enumerate(sizes):
            verify(seed, n, (i + 2*j) % 13, (3*i + 5*j) % 67)
    verify(2, 17, 4, 0)
    verify(25, 1, 1, 70)

    # Keep the large horizon strictly on the input side of the interface.
    big = generate(4, 1024, 257, 10**15)
    schema(big, 1024, 257, 10**15)
    short = generate(4, 1024, 257, 0)
    assert big[:2] == short[:2]
    assert [r[0] for r in big[2]] == [r[0] for r in short[2]]
    assert len(set(big[0])) < len(big[0])
    assert all(i != x for i, x in enumerate(big[0]))
    assert len(set(big[1])) > 4
    assert len({k for _, k in big[2]}) > 1
    other = generate(7, 1024, 257, 0)
    assert all(a != b for a, b in zip(short, other))


if __name__ == "__main__":
    main()
