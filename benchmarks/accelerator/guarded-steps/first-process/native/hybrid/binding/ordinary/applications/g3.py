"""How many frame reads does a centered video filter require when it clips each window at the ends?"""


def solve(seed, n):
    radius = 2 + seed % 151
    reads = 0
    for i in range(n):
        left = i - radius
        if left < 0:
            left = 0
        right = i + radius
        if right >= n:
            right = n - 1
        reads += right - left + 1
    return reads


def control(seed, n):
    # Frames d positions apart contribute n-d pairs in each direction.
    distance = min(2 + seed % 151, max(n - 1, 0))
    return n + distance * (2 * n - distance - 1)
