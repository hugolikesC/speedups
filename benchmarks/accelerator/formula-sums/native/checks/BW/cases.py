"""Affine products and squared lengths on both sides of coefficient limits."""

from random import Random


def cases(seed):
    rng = Random(seed)
    limit = 10**15

    # Compare quadratic and cubic expressions with one extra degree.
    base = rng.randint(1, 50)
    for k in range(8):
        a, b, c = (rng.randint(1, 900) for _ in range(3))
        first = f"({a}*x - {b}*y + {base + k})"
        second = f"(y*{c} + x*{b} - {a})"
        yield f"{first} * {second}", {}, True
        yield f"{second}**(2) + {first}**2", {}, True
        yield f"-{second}*{first}*(x+y-1)", {}, True
        yield f"({first} * {second})**2", {}, True

    for delta in (-1, 0, 1):
        # One cross product exceeds the limit on its own. Its partner
        # cancels enough to put the combined coefficient on the boundary.
        tail = 35_000_000 + delta
        left = "(40000000*x + 20000000*y)"
        right = f"(20000000*x - {tail}*y)"
        yield f"{left}*{right}", {}, True
        yield f"{right}*(-{left})", {}, True
        yield f"{left}*{right}*y", {}, True
        yield "(40000000*x+20000000)*(20000000*x-k)", {"k": tail}, False

        # A rotated pair removes the mixed term. Both diagonal coefficients
        # are 30 million squared plus the square of the smaller parameter.
        small = 10_000_000 + delta
        a = "(30000000*x + side*y)"
        b = "(side*x - 30000000*y)"
        yield f"{a}**2 + {b}**2", {"side": small}, True
        yield f"-{a}**2 - {b}**2", {"side": small}, True
        yield "(30000000*x+s)**2 + (s*x-30000000)**2", {"s": small}, False

        # Change a single resulting coefficient by exactly one unit.
        yield "(10000000*x+1)*(100000000*x-1) + t*x**2", {"t": delta}, False
        yield "(30000000*x)**2+(10000000*x)**2+u*x*x", {"u": delta}, False
        yield "(x+30000000)**2+(x-10000000)**2+v", {"v": delta}, False

    # Repeat a symbolic floor in different spellings. Even a proportional
    # rescaling of the operands changes the required triple.
    for k in range(6):
        slope = rng.choice((-7, -3, 2, 5))
        offset = base + k
        divisor = rng.randint(2, 19)
        one = f"(({slope}*x + {offset}) // d)"
        same = f"(({offset} + x*{slope}) // ({divisor}))"
        other = f"(({2*slope}*x + {2*offset}) // {2*divisor})"
        yield f"(x+{one})*(x-{same})", {"d": divisor}, False
        yield f"(x-{one})**2 + ({same}+x)**2", {"d": divisor}, False
        yield f"(x+{one})*(x-{other})", {"d": divisor}, False
        yield f"(({one}-{same}+x)//d)**2", {"d": divisor}, False

    # Later cancellation cannot repair an excessive intermediate result.
    for factor in (2**32, 2**48, limit):
        yield f"({factor}*x+1)*({factor}*x-1)", {}, False
        yield f"0*(({factor}*x)**2 + y**2)", {}, True
        yield f"(0*{factor}*x)**2 + y**2", {}, True
        yield f"({factor}*x-{factor}*x+y)**2", {}, True
    yield "(cap*x+x-x)*y", {"cap": limit}, True
    yield "(cap*x-x+x)*y", {"cap": limit}, True
    yield "(x+y)**2+(x-y)**2", {}, False
    yield "(x+y)**2+(x-y)**2", {}, True
