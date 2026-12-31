"""Allocate media transfers and temporary storage for one review reel."""

from random import Random


def generate(seed, n):
    bits = Random(seed).getrandbits
    divisor = 3 + bits(2)
    clips = n * (n + 1) // 2
    cutoff = (clips + divisor - 1) // divisor
    batches = 8 + bits(3)
    urgent = (n + batches - 1) // batches

    # Segment x belongs to (x + 1) * (n - x) contiguous clips.
    media = ("if", ">=", -1, n - 1, n - cutoff, 128 + bits(7), 8 + bits(4))
    # The first and last segments each carry a copy of the full index.
    index = ("if", "==", 1, 1 - n, 0, 3 + bits(2), 1)
    adjustment = ("if", "<", 0, 1, -urgent, 8 + bits(4), -(2 + bits(3)))
    transfer = ("+", 30 + bits(5), adjustment)
    holding = ("*", 1 + bits(2), "x")
    return n, ("*", ("+", media, index), ("+", transfer, holding))


def direct(n, expr):
    _, sizes, prices = expr
    _, media, index = sizes
    _, transfer, holding = prices
    _, base, adjustment = transfer
    cutoff = n - media[4]
    original, proxy = media[5:]
    full, compact = index[5:]
    urgent = -adjustment[4]
    express = base + adjustment[5]
    bulk = base + adjustment[6]
    rent = holding[1]
    last = n - 1

    total = 0
    for x in range(n):
        size = original if (x + 1) * (n - x) >= cutoff else proxy
        size += full if x == 0 or x == last else compact
        rate = express if x < urgent else bulk
        total += size * (rate + rent * x)
    return total
