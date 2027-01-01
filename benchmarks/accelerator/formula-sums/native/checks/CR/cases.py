"""Pair small polynomial fragments with edits to one punctuation mark."""

from random import Random


def _pair(template, original, changed, params, grid):
    # The marker fixes the edit site even if a subexpression repeats.
    before, after = template.split("|")
    for token in (original, changed):
        yield before + token + after, params.copy(), grid


def cases(seed):
    rng = Random(seed)
    names = ("gain", "rate2", "Step_3", "margin", "offset_1", "unit", "A", "b7")
    for k in rng.sample(range(2, 1000), 5):
        a, b, d = rng.sample(names, 3)
        linear = {a: rng.choice((-17, -5, 2, 9)), b: rng.randint(-31, 31)}
        rounded = {a: linear[a], d: rng.randint(2, 30)}
        params = linear | rounded
        sign = rng.choice(("-", "+--", "- + ", "--", "- - -"))
        gap = rng.choice(("", " ", "  "))
        power = rng.choice((2, 3))
        affine = f"({k}*x{gap}+{gap}{a}*y-{b})"

        # Signs outside a power, on its exponent, or next to subtraction.
        yield from _pair(f"{sign}{affine}**(|{power}) + x*y", "", rng.choice("+-"), linear, True)
        yield from _pair(f"{sign}x|({power})-{k}*x", "**", "*", {}, False)
        yield from _pair(f"{affine}|-{k}*y**2", "-", "+", linear, True)

        # A product can exceed degree three, or vanish before it does.
        yield from _pair(f"{sign}x**2 | (y-{k})**2", rng.choice("+-"), "*", {}, True)
        yield from _pair(f"{k}*x**3*(x|x) + {b}", "-", "+", {b: linear[b]}, False)

        # Cross terms exceed the limit individually. The sign determines
        # whether their combined coefficients fit in the allowed range.
        q = 10**15 // k
        quadratic = f"({q}*x**2 + {2*q}*x*y + {q}*y**2)"
        yield from _pair(f"({k}*x | {k}*y)*{quadratic}", "-", "+", {}, True)
        yield from _pair(f"((cap|{k})+{k}-cap)*x", "-", "+", {"cap": 10**15}, False)

        # Make the numerator affine by cancellation. Compare two ways
        # of spelling the same line, then change only one offset sign.
        top = f"(x*(x+{a}) | x**2 + {k})"
        yield from _pair(f"({top}//{d})**2 + {b}*x", "-", "+", params, False)
        other = f"(({k}+x*{a})//({d}))"
        yield from _pair(f"(({a}*x | {k})//{d}) + x*{other}", "+", "-", rounded, False)

        # Distinguish a missing slash, a signed divisor and a missing close.
        line = f"({a}*x - {k})"
        yield from _pair(f"({b}-{line}|({d}))**3", "//", "/", params, False)
        yield from _pair(f"{sign}{line}//(|{d})*x", "", rng.choice("+-"), rounded, False)
        depth = rng.randint(2, 25)
        nested = "(" * depth + other + ")" * (depth - 1)
        yield from _pair(f"{nested}| + {b}", ")", "", params, False)
