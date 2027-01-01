"""Drive energy in microjoules for a bench test of numbered cogs.

The rig sets each number from zero through n - 1 on independent cogs.
Each cog starts at zero and advances one tooth per digit step. The tooth
count sets the base. Drag costs a fixed amount per step. The spring
parameter gives the energy stored after one step. Stored energy grows
with the square of the angle. The cogs reset passively between tests.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = rng.choice((8, 10, 12, 16, 20, 24, 32, 36))
    drag = rng.randint(2, 15)
    spring = rng.randint(1, 6)
    return n, base, drag, spring


def total(n, base, drag, spring):
    result = 0
    for value in range(n):
        while value:
            digit = value % base
            value //= base
            result += drag * digit + spring * digit**2
    return result


def check(n, base, drag, spring):
    # The spring work added by successive teeth grows in odd multiples.
    energy = [0]
    for tooth in range(1, base):
        energy.append(energy[-1] + drag + (2 * tooth - 1) * spring)

    # Each digit holds for a block of consecutive settings on this cog.
    work = 0
    block = 1
    while block < n:
        cycles, tail = divmod(n, block * base)
        for digit in range(1, base):
            extra = min(block, max(0, tail - digit * block))
            work += (cycles * block + extra) * energy[digit]
        block *= base
    return work
