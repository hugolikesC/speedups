"""Predict line and page counts for repeated catalog labels set in a fixed-width column."""


def solve(seed, n):
    width = 30 + seed % 39
    height = 22 + seed // 39 % 37
    offset = seed // 1443 % 13
    lines = 0
    used = 0
    for i in range(n):
        word = 1 + (offset + 5 * i) % 13
        if used == 0 or used + 1 + word > width:
            lines += 1
            used = word
        else:
            used += word + 1
    return lines, (lines + height - 1) // height, used


def control(seed, n):
    from bisect import bisect_right
    from itertools import accumulate

    width = 30 + seed % 39
    height = 22 + seed // 39 % 37
    offset = seed // 1443 % 13
    packed = [2 + (offset + 5 * j) % 13 for j in range(13)]
    prefix = list(accumulate(packed * 2, initial=0))
    seen = {}
    pos = rows = last = 0
    while pos < n:
        phase = pos % 13
        if phase in seen:
            old, line = seen[phase]
            repeats = (n - pos - 1) // (pos - old)
            pos += repeats * (pos - old)
            rows += repeats * (rows - line)
        else:
            seen[phase] = pos, rows
        # Include one virtual leading space per line for the prefix search.
        end = bisect_right(prefix, prefix[phase] + width + 1) - 1
        take = min(n - pos, end - phase)
        last = prefix[phase + take] - prefix[phase] - 1
        pos += take
        rows += 1
    return rows, (rows + height - 1) // height, last
