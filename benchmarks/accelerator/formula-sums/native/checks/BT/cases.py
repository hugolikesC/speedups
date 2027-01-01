"""Decimal spelling, integer boundaries and cancellation in polynomial fragments."""

from random import Random


def cases(seed):
    rng = Random(seed)
    limit = 10**15
    gap = rng.randrange(2, 100000)
    near = limit - gap
    offset = rng.randrange(10**12, 10**14)
    shift = rng.randrange(1, 50)

    # A standalone decimal, a signed coefficient and a floor numerator.
    for value in (0, 1, 9, 10, 10**14 - 1, 10**14, near, limit - 1,
                  limit, limit + 1, limit + gap):
        yield str(value), {}, False
        yield f"-{value} * x + (+{value}) * y", {}, True
        yield f"({value}*x - {offset}) // ((scale2))", {"scale2": near}, False

    # Include decimals whose low machine word alone would look quite small.
    wide = (2**63 - 1, 2**63, 2**64 - 1, 2**64, 2**64 + 1, 2**64 + near,
            rng.randrange(10**34, 10**35 - 1), 10**35 - 1)
    for value in wide:
        yield f"0 * ({value} - {value}) + x*y", {}, True
        yield f"(x + {shift}) // ({value})", {}, False

    # Leading zeros on magnitudes, on divisors and on all-zero strings.
    padded = ("00", "01", "09", "010", "000001", "0" + str(near),
              "0" + str(limit), str(offset).zfill(32), "0"*34 + "1", "0"*35)
    for digits in padded:
        yield f"(-(-{digits}))*x + y", {}, True
        yield f"((x-{shift}) // (({digits}))) * 0", {}, False

    # A power must use the literal spelling, even inside parentheses.
    for digits in ("2", "3", "02", "03", "00", "2".zfill(35), "3".zfill(35)):
        yield f"-(x + {shift}) ** (({digits}))", {}, False
    for value, power in ((31622776, 2), (31622777, 2), (100000, 3), (100001, 3)):
        yield f"-{value}**{power} + x", {}, False
        yield f"(- {value} * y) ** ({power})", {}, True

    # Check intermediate sums independently of the final magnitude.
    for delta in (gap - 1, gap, gap + 1):
        yield f"{near} + {delta} - {gap}", {}, False
        yield f"-{near} - {delta} + {gap}", {}, False
        yield f"({near}*x + {delta}*x) - {near}*x", {}, True
        yield f"({delta} - {gap}) * x*y + {near} * x*y", {}, True

    # Signed zero at the limit and products whose operands fit individually.
    for zero in ("0", "00"):
        yield f"{limit} + (-{zero})", {}, False
        yield f"({zero} * x) // {limit}", {}, False
    yield f"({limit} * x) // 0", {}, False
    yield "-9223372036854775808 + 1", {}, False
    yield "(4294967296*x) * (4294967296*y)", {}, True
    yield "(40000000*x+30000000*y) * (25000000*x-30000000*y)", {}, True

    # Compare large decimal operands with equivalent parameter names.
    # One change in the divisor gives a different floor even at zero weight.
    for divisor in (1, 10, offset, near, limit):
        params = {"span09": near, "bias0": -offset, "unit2": divisor}
        left = f"(({near}*x - {offset}) // {divisor})"
        right = "((span09*x + bias0) // (unit2))"
        yield f"{left} - {right}", params.copy(), False
        yield f"{left} * {right} + x**3", params.copy(), False
        params["unit2"] = divisor + 1 if divisor < limit else divisor - 1
        yield f"{left} + 0 * {right}", params, False
