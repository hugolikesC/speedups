"""Standings keys from packed results in an 18-game hockey league."""

from functools import cache


def label():
    return "Hockey standings from eighteen game results"


def unique(seed, n):
    # An odd stride visits every 36-bit word before returning to the start.
    start = seed * 3_000_000_019
    stride = (2 * seed + 1) * 7_000_000_001
    return tuple((start + i * stride) & 0xFFFFFFFFF for i in range(n))


def convert(item):
    """Order first by points, then regulation wins, then all wins."""
    points = regulation = wins = 0
    for _ in range(18):
        result = item & 3
        item >>= 2
        points += result
        if result >= 2:
            wins += 1
            if result == 3:
                regulation += 1
    return points * 10_000 + regulation * 100 + wins


def fast(items):
    def standings(word):
        # Align each game's two bits at that game's even bit position.
        low = word & 0x555555555
        won = (word >> 1) & 0x555555555
        # Each win contributes two points and one win to the ordering key.
        return low.bit_count() * 10_000 + won.bit_count() * 20_001 + (won & low).bit_count() * 100

    size = len(items)
    if size >= 32:
        probe = items[size // 2]
        repeats = items.count(probe)
        if repeats == size:
            return (standings(probe),) * size
        if repeats > 1:
            standings = cache(standings)
    return tuple(map(standings, items))
