"""Estimate reads and evictions for an LRU cache holding two of eight map tiles."""


def solve(seed, n):
    stream = seed
    recent = -1
    older = -1
    reads = 0
    evictions = 0
    for i in range(n):
        stream = (stream * 1664525 + 1013904223) % 4294967296
        tile = stream // 536870912
        if tile != recent:
            if tile != older:
                reads += 1
                if older != -1:
                    evictions += 1
            older = recent
            recent = tile
    return reads, evictions


def control(seed, n):
    current = previous = -1
    misses = 0
    state = seed
    for _ in range(n):
        state = (1664525 * state + 1013904223) & 4294967295
        page = state >> 29
        if page == current:
            continue
        misses += page != previous
        previous, current = current, page
    return misses, max(0, misses - 2)
