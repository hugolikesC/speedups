"""Total the final-block padding across n candidate record sizes starting at 16 bytes."""


def solve(seed, n):
    padding = 0
    for i in range(n):
        width = 16 + 8 * i
        padding += (-seed) % width
    return padding


def control(seed, n):
    # Ceil the block count once, then batch sizes with equal quotients.
    blocks = (seed - 1) // 8
    last = n + 1
    total = 4 * n * (n + 3) - n * seed
    start = 2
    stop = min(last, blocks)
    while start <= stop:
        full = blocks // start
        end = min(last, blocks // full)
        total += 4 * full * (start + end) * (end - start + 1)
        start = end + 1
    return total
