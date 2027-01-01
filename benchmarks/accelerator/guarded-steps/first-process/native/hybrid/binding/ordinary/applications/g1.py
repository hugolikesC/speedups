"""How much disk space does sector padding waste on an ascending series of test files?"""


def solve(seed, n):
    first = 17 + seed % 2048
    wasted = 0
    for i in range(n):
        length = first + i
        wasted += (0 - length) % 512
    return wasted


def control(seed, n):
    start = -(17 + seed % 2048) % 512
    cycles, tail = divmod(n, 512)
    # Each tail is a descending progression with at most one wrap.
    wrapped = max(0, tail - start - 1)
    return cycles * (511 * 256) + tail * start - tail * (tail - 1) // 2 + wrapped * 512
