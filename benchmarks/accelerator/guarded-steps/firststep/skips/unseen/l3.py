"""Count positive integer image dimensions with width at most n under a pixel budget."""


def solve(seed, n):
    pixels = seed
    shapes = 0
    for i in range(n):
        shapes += pixels // (i + 1)
    return shapes


def control(seed, n):
    from math import isqrt
    root = isqrt(seed)
    narrow = sum(seed // width for width in range(1, min(root, n) + 1))
    if n <= root:
        return narrow
    if n >= seed:
        return 2 * narrow - root * root
    # Wider images have height at most root. Count them by height.
    full = seed // n
    wide = full * (n - root)
    for height in range(full + 1, root + 1):
        wide += seed // height - root
    return narrow + wide
