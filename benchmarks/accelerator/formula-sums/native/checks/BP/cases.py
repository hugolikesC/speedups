"""Long decimal tokens and nearly identical parameter names in integer sums."""

from random import Random


def cases(seed):
    rng = Random(seed)
    limit = 10**15
    offset = rng.randint(-100, 100)

    # Check the coefficient limit and decimal numbers that would look small
    # if only the low 64 bits survived conversion. Cancellation comes later.
    numbers = (
        limit - 1, limit, limit + 1, 2**63 - 1, 2**63, 2**64 - 1,
        2**64, 2**64 + 1, 10**32 + 7, 10**33 + 9,
        2**64 * limit + 3, 10**35 - 1,
    )
    for number in numbers:
        yield f"-{number}*x", {}, False
        yield f"({number}-base)*y", {"base": limit}, True
        yield f"(x+shift)//({number})", {"shift": offset}, False

    # A long zero prefix can hide a short exponent or a positive divisor.
    for width in (16, 19, 31, 32, 33, 34, 35):
        zeros = "0" * (width - 1)
        yield f"(x-y)**({zeros}2)", {}, True
        yield f"((x+1)//{zeros}3) + x", {}, False

    # Two names differ only at the last digit. Compare the resulting floors
    # with equal and unequal divisors, then use both names in a grid.
    for width in (15, 16, 17, 31, 32, 33, 63, 64, 65, 127, 128, 129,
                  255, 256, 257, 495):
        stem = "rate_" + "a9_" * (width // 3)
        first = stem[:width - 1] + "1"
        second = stem[:width - 1] + "2"
        d = rng.randint(2, 100)
        expr = f"((3*x+1)//{first})-((1+3*x)//{second})"
        yield expr, {first: d, second: d}, False
        yield expr, {first: d, second: d + 1}, False
        yield f"({first}-{second})*x*y", {first: d, second: d + 1}, True

    # At the line limit the last byte can complete a very long identifier.
    # The last sums use 318, 319 and 320 tokens respectively.
    for length, sign, repeats in ((1022, "-", 157), (1023, "", 158), (1024, "-", 158)):
        name = "step_" + "b" * (length - 6) + "7"
        yield name, {name: offset}, False
        for digits in (str(limit), str(10**35 - 1)):
            tail = "+x" * repeats + "+" + digits
            key = name[:length - len(sign) - len(tail)]
            yield sign + key + tail, {key: 1}, False
