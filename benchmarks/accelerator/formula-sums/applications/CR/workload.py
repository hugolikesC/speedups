"""Measure rounding error when a store awards whole sales credits.

Each block of eligible cents earns one credit. The store rounds each
order to the nearest whole credit, giving the higher award on a tie.
The block size is even, so adding half a block before integer division
implements this rule exactly.

Test a starting basket with x identical extras for x from zero to n-1.
Each extra costs step cents. Convert the award back to the amount of
eligible spending it represents, then subtract that from the subtotal.
Square each difference before adding it to the total so that rounding
errors in opposite directions cannot cancel. The unit is cents squared.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    block = rng.choice((200, 250, 300, 400, 500))
    # An extra always costs less than a block. In the squared error the
    # largest possible cross coefficient is 2 * 700 * 500.
    params = dict(n=n, basket=rng.randint(100, 700), step=rng.randint(10, 195),
                  block=block, half=block // 2)
    source = ("sum((basket + step * x - block * ((basket + step * x + half) "
              "// block))**2 for x in range(n))")
    return source, params


def direct(params):
    n = params["n"]
    basket = params["basket"]
    step = params["step"]
    block = params["block"]
    half = params["half"]
    total = 0
    for x in range(n):
        subtotal = basket + step * x
        credits = (subtotal + half) // block
        error = subtotal - block * credits
        total += error * error
    return total
