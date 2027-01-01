"""Measure merged pulses, collisions and the longest quiet span of two strobes."""


def solve(seed, n):
    left = seed % 97
    right = seed // 97 % 131
    pulses = 0
    collisions = 0
    silence = 0
    longest = 0
    for i in range(n):
        if left == 0 or right == 0:
            pulses += 1
            if left == 0 and right == 0:
                collisions += 1
            silence = 0
        else:
            silence += 1
            if silence > longest:
                longest = silence
        left = 96 if left == 0 else left - 1
        right = 130 if right == 0 else right - 1
    return pulses, collisions, longest


def control(seed, n):
    a, b = seed % 97, seed // 97 % 131
    period = 97 * 131
    first = a + 97 * ((b - a) * pow(97, -1, 131) % 131)
    shared = len(range(first, n, period))
    events = len(range(a, n, 97)) + len(range(b, n, 131)) - shared
    # Two cycles also include any silence across the cycle boundary.
    end = min(n, period * 2)
    times = sorted(set(range(a, end, 97)).union(range(b, end, 131)))
    cursor = longest = 0
    for t in times:
        if t - cursor > longest:
            longest = t - cursor
        cursor = t + 1
    return events, shared, max(longest, end - cursor)
