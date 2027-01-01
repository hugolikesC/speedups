"""How many cubic units fill a stepped square tank as its side length increases at each tier?"""


def solve(seed, n):
    base = 22 + seed % 512
    height = 256 + seed % 1000
    volume = 0
    for i in range(n):
        side = base + i // height
        volume += side * side
    return volume


def control(seed, n):
    base = 22 + seed % 512
    height = 256 + seed % 1000
    tiers, extra = divmod(n, height)
    last = base + tiers
    # Sum the complete square cross sections by subtracting two prefixes.
    top = (last - 1) * last * (2 * last - 1)
    bottom = (base - 1) * base * (2 * base - 1)
    return height * ((top - bottom) // 6) + extra * last * last
