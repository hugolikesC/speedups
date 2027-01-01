"""Exercise signed affine numerators and repeated uses of a rounded value."""

from random import Random


def cases(seed):
    rng = Random(seed)
    limit = 10**15
    slope = rng.randint(2, 97)
    offset = rng.randint(98, 499)

    # Include flat lines, zero crossings and both signs at the exact limit.
    pairs = [(a, b) for a in (-slope, 0, slope) for b in (-offset, 0, offset)]
    pairs.extend((a, b) for a in (-limit, limit) for b in (-limit, limit))
    for a, b in pairs:
        d = rng.choice((1, rng.randint(2, 137), limit))
        numerator = f"({a}*x{b:+d})"
        rounded = f"({numerator}//{d})"
        named = "((origin + x*step) // (unit))"
        reflected = "((-reverse_step*x - reverse_origin) // unit)"
        params = {
            "step": a, "origin": b, "unit": d,
            "reverse_step": -a, "reverse_origin": -b,
        }

        # Distinguish a sign on the power from a sign on the numerator.
        yield rounded, {}, False
        yield f"-{rounded}**2 + x", {}, False
        yield f"(-{numerator} // ({d})) * x**2", {}, False

        # Identical evaluated triples can share a single symbolic variable.
        yield f"{rounded} * ({named} - 2*x)**2", params.copy(), False
        yield f"({reflected} - {rounded})**3 + {named}", params.copy(), False

        # A one-unit change can invalidate reuse even if its weight is zero.
        neighbor = b - 1 if b == limit else b + 1
        changed = f"(({a}*x{neighbor:+d})//{d})"
        yield f"{rounded} + 0*{changed}", {}, False

        # Cancellation leaves a nested floor. Grid mode forbids floors.
        yield f"({rounded} - {named} + x)//unit", params.copy(), False
        yield f"y + {rounded}", {}, True

    # Intermediate signs, degree cancellation and coefficient boundaries.
    yield "((-x**2 + (-x)**2 - x + 1)//3)**(2)", {}, False
    yield "((x-5)*-3)//7 + ((15-3*x)//7)", {}, False
    yield "(-x // 7) - (-(x // 7))", {}, False
    yield "(-2*x - 4)//6 + (-x - 2)//3", {}, False
    yield f"(({limit}*x - 1) + x - x)//2", {}, False
    yield f"(-{limit} - 1 + x)//3", {}, False
    yield "(-x+4)//den", {"den": -slope}, False
    yield "(-x-4)//den", {"den": 0}, False
    yield "(-x - 4)//(den+0)", {"den": slope}, False
    yield "(-x + 4)//((den))", {"den": slope}, False
    yield "(-x - 4)//03", {}, False
    yield "(-x + y - 2)**3", {}, True
    yield "x*y**2 - x**2*y + 7", {}, True
    yield "(-x + y - 2)**3", {}, False
