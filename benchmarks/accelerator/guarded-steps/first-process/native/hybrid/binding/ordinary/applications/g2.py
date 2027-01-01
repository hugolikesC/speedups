"""How many minutes and distinct stretches of time do overlapping meeting requests occupy?"""


def solve(seed, n):
    stream = seed
    edge = 0
    busy = 0
    stretches = 0
    for i in range(n):
        stream = 48271 * stream % 2147483647
        start = i * 11 + stream % 7
        finish = start + 1 + stream // 7 % 23
        if i == 0 or start > edge:
            stretches += 1
            busy += finish - start
        elif finish > edge:
            busy += finish - edge
        if finish > edge:
            edge = finish
    return busy, stretches


def control(seed, n):
    stream = seed
    left = right = -1
    covered = runs = 0
    for base in range(0, n * 11, 11):
        stream = stream * 48271 % 2147483647
        start = base + stream % 7
        if start > right:
            covered += right - left
            left = start
            runs += 1
        stop = start + 1 + stream // 7 % 23
        if stop > right:
            right = stop
    return covered + right - left, runs
