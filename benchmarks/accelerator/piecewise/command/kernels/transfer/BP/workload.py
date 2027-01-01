"""Paint invoice for a graduated display followed by matching stock signs.

Dimensions are centimetres. Each coat is priced in cents per square metre,
so multiplying by face area in square centimetres gives microdollars.
The supplier credits one coat on each of two inspection samples.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    w, h = rng.randint(35, 80), rng.randint(18, 45)
    dw, dh = rng.randint(1, 4), rng.randint(1, 3)
    cap = rng.randint(4, min(40, n - 2))
    width = ("+", w, ("*", dw, "x"))
    height = ("+", h, ("*", dh, "x"))
    largest = (w + cap * dw) * (h + cap * dh)
    face = ("if", "<", 0, 1, -cap, ("*", width, height), largest)

    # Large faces get a third coat. The cutoff is reached by the cap,
    # so testing the growing area remains correct for all stock signs.
    cutoff = rng.randint(w*h + 1, largest)
    coats = ("if", ">=", dw*dh, w*dh + h*dw, w*h - cutoff, 3, 2)
    price = rng.randint(120, 420)

    # The zeros of (x-proof)*(x-audit) identify just those two signs.
    proof = rng.randrange(cap)
    audit = rng.randrange(cap + 1, n)
    credit = ("if", "==", 1, -proof-audit, proof*audit, -price, 0)
    rate = ("+", ("*", coats, price), credit)
    return n, ("*", face, rate)


def direct(n, expr):
    _, face, rate = expr
    cap = -face[4]
    _, width, height = face[5]
    w, dw = width[1], width[2][1]
    h, dh = height[1], height[2][1]
    _, coats, price = rate[1]
    cutoff = w*h - coats[4]
    _, _, _, b, c, refund, ordinary = rate[2]
    gap = isqrt(b*b - 4*c)
    proof, audit = (-b - gap) // 2, (-b + gap) // 2

    total = 0
    for x in range(n):
        size = min(x, cap)
        area = (w + dw*size) * (h + dh*size)
        layers = coats[5] if area >= cutoff else coats[6]
        adjustment = refund if x == proof or x == audit else ordinary
        total += area * (layers * price + adjustment)
    return total
