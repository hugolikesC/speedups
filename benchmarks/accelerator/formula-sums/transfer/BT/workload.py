"""Count caption previews on a gallery display strip.

The strip starts at 'base' blocks wide. Each new exhibition stage adds
one artwork to the rotation and extends the strip by 'step' millimetres.
A permanent credit panel takes the first 'credit' millimetres. Only whole
text blocks of width 'block' millimetres fit in the remaining space.

A preview shows one work's caption in a nonempty run of adjacent blocks.
The designer tests left and right text alignment for each run. With t
available blocks there are t + (t-1) + ... + 1 runs, so the two alignments
give t*(t+1) previews per work. Count these across all n stages.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    block = rng.randint(95, 175)
    params = {
        "n": n,
        "works": rng.randint(3, 18),
        "base": rng.randint(5, 15),
        "block": block,
        "step": rng.randint(25, block - 10),
        "credit": rng.randint(block + 10, 2 * block - 5),
    }
    # The starting width is exactly base*block. Subtract the credit
    # before rounding down, so it takes two blocks at stage zero.
    source = (
        "sum((works + x) * (base + ((step*x - credit)//block)) "
        "* (base + 1 + ((step*x - credit)//block)) for x in range(n))"
    )
    return source, params


def direct(params):
    n, works = params["n"], params["works"]
    base, block = params["base"], params["block"]
    step, credit = params["step"], params["credit"]
    total = 0
    for x in range(n):
        slots = base + (step * x - credit) // block
        total += (works + x) * slots * (slots + 1)
    return total
