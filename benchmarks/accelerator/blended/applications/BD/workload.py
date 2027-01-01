"""Quote time-coded captions for a training series in cents.

Each episode adds a demonstration of fixed frame length. The studio bills
each started half-minute, with a minimum on some contracts. A consecutive
run of preview episodes also gets a translated track. Both tracks share
time codes, so a synchronization check beyond the included duration is
charged once per extra block of footage, regardless of the minimum.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    """Return the episode count, frame conversion and per-episode charges."""
    rng = Random(seed)
    fps = rng.choice((24, 25, 30))
    block = 30 * fps
    segment = rng.randint(3 * fps, 9 * fps)
    opening_blocks = rng.randint(2, 5)
    trim = rng.choice((0, 1, rng.randint(2, block - 1)))
    opening_frames = opening_blocks * block - trim

    # The preview contract covers both endpoints of the episode interval.
    start = rng.randint(2, 9)
    end = start + rng.randint(2, 7)
    basic = rng.randint(100, 220)
    translated = basic + rng.randint(90, 185)
    rate = ("if", "x", "<=", 1, -start - end, start * end, translated, basic)

    billed = "y"
    if rng.randrange(2):
        minimum = opening_blocks + rng.randint(1, 2)
        billed = ("if", "y", "<", 0, 1, -minimum, minimum, "y")

    included = opening_blocks + rng.randint(3, 7)
    check = rng.randint(10, 35)
    extra = ("*", check, ("-", "y", included))
    review = ("if", "y", ">", 0, 1, -included, extra, 0)
    invoice = ("+", ("*", rate, billed), review)
    return n, segment, opening_frames + block - 1, block, invoice


def direct(n, a, b, d, expr):
    """Bill each episode from its frame count and the two track rates."""
    if n == 0:
        return 0
    _, captions, review = expr
    _, rate, billed = captions
    _, _, _, _, linear, product, translated, basic = rate
    span = isqrt(linear * linear - 4 * product)
    start = (-linear - span) // 2
    end = start + span
    minimum = billed[6] if isinstance(billed, tuple) else 0
    included = -review[5]
    check = review[6][1]

    frames = b - d + 1
    total = 0
    for episode in range(n):
        blocks, partial = divmod(frames, d)
        if partial:
            blocks += 1
        price = translated if start <= episode <= end else basic
        total += price * max(minimum, blocks)
        if blocks > included:
            total += check * (blocks - included)
        frames += a
    return total
